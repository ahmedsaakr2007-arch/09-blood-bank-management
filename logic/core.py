"""Shared base of the logic tier: clock, ids, validation and the blood rules.

Business rules (R1-R20) live next to the code that enforces them:
  R1  a donor must be 17 to 65 years old            R2  weight at least 50 kg
  R3  whole blood every 56 days, platelets every 7 days, plasma every 28 days
  R4  hemoglobin at least 12.5 g/dL (female) or 13.0 g/dL (male)
  R5  blood pressure 90-180 / 50-100, pulse 50-100, temperature up to 37.5 C
  R6  a failed screening defers the donor (temporary with an end date, or permanent)
  R7  one appointment per donor per day, none while deferred or before the interval has passed
  R8  every time slot has limited beds (centre or drive capacity)
  R9  a donation becomes red cells (42 days), plasma (365 days, frozen) and platelets (5 days); units start in quarantine
  R10 a reactive infectious disease test discards every unit of the donation and defers the donor for life
  R11 expired, quarantined or discarded units can never be issued
  R12 compatibility: red cells follow ABO/Rh donor-to-patient rules, plasma the reverse, platelets any type
  R13 first-expiring-first-out: the unit that expires soonest is offered first
  R14 an Rh negative patient only receives Rh negative red cells
  R15 only released (available) units are reserved for a request
  R16 stock below the critical level of a blood type raises an alert
  R17 red cells need a compatible crossmatch record before they are issued
  R18 requests go pending, approved, issued, delivered (or cancelled / rejected)
  R19 a cold chain break (fridge out of range for 30 minutes or more) discards the units inside
  R20 the next eligible date is shown to every donor after each donation
"""

from __future__ import annotations

import re
import secrets
from datetime import date, datetime, timedelta
from typing import Any

from data.database import Database
from logic.exceptions import ValidationError

FMT = "%Y-%m-%dT%H:%M"
DAY = "%Y-%m-%d"
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[A-Za-z]{2,}$")
TYPES = ["O-", "O+", "A-", "A+", "B-", "B+", "AB-", "AB+"]
COMPONENTS = ["RBC", "PLASMA", "PLATELETS"]
SHELF_DAYS = {"RBC": 42, "PLASMA": 365, "PLATELETS": 5}
VOLUME = {"RBC": 280, "PLASMA": 220, "PLATELETS": 60}
INTERVAL_DAYS = {"whole": 56, "platelets": 7, "plasma": 28}
MIN_AGE, MAX_AGE, MIN_WEIGHT = 17, 65, 50.0
HB_MIN = {"F": 12.5, "M": 13.0}
TESTS = ["HIV", "HBV", "HCV", "Syphilis", "Malaria"]
FRIDGE_RANGE = {"RBC": (1.0, 6.0), "PLASMA": (-40.0, -18.0), "PLATELETS": (20.0, 24.0)}
COLD_CHAIN_MIN = 30
# who can give to whom (red cells): donor type -> patient types
_RBC_TO = {"O-": TYPES, "O+": ["O+", "A+", "B+", "AB+"], "A-": ["A-", "A+", "AB-", "AB+"], "A+": ["A+", "AB+"], "B-": ["B-", "B+", "AB-", "AB+"], "B+": ["B+", "AB+"], "AB-": ["AB-", "AB+"], "AB+": ["AB+"]}


def rbc_ok(donor: str, patient: str) -> bool:
    """R12 / R14: may red cells of this donor type go to this patient type?"""
    return patient in _RBC_TO[donor]


def unit_ok(component: str, unit_type: str, patient: str) -> bool:
    if component == "RBC":
        return rbc_ok(unit_type, patient)
    if component == "PLASMA":
        u, p = unit_type.rstrip("+-"), patient.rstrip("+-")
        return u == "AB" or u == p or p == "O"
    return True


class Base:
    def __init__(self, db: Database):
        self.db = db
        self.fixed_now: datetime | None = None

    # ------------------------------------------------------------ clock and ids
    def now(self) -> datetime:
        return self.fixed_now or datetime.now().replace(second=0, microsecond=0)

    def now_s(self) -> str:
        return self.now().strftime(FMT)

    def today(self) -> str:
        return self.now().strftime(DAY)

    def stamp(self) -> str:
        return (self.fixed_now or datetime.now()).strftime("%Y-%m-%dT%H:%M:%S")

    @staticmethod
    def parse(s: str) -> datetime:
        try:
            return datetime.strptime(s[:16], FMT)
        except (ValueError, TypeError):
            raise ValidationError("Use a date and time like 2026-11-30T09:00.") from None

    @staticmethod
    def parse_day(s: str) -> date:
        try:
            return datetime.strptime(str(s)[:10], DAY).date()
        except (ValueError, TypeError):
            raise ValidationError("Use a date like 2026-11-30.") from None

    def new_code(self, prefix: str, table: str, n: int = 6) -> str:
        alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
        while True:
            code = prefix + "".join(secrets.choice(alphabet) for _ in range(n))
            if not self.db.value(f"SELECT 1 FROM {table} WHERE code = ?", [code], 0):
                return code

    def log(self, actor: str, action: str, detail: str = "") -> None:
        self.db.insert("activity_log", {"at": self.stamp(), "actor": actor, "action": action, "detail": detail})

    def notify(self, donor_id: int | None, text: str, link: str = "") -> None:
        self.db.insert("notifications", {"donor_id": donor_id, "at": self.stamp(), "text": text, "link": link, "seen": 0})

    def event(self, unit_id: int | None, donation_id: int | None, event: str, detail: str = "", actor: str = "system") -> None:
        self.db.insert("unit_events", {"unit_id": unit_id, "donation_id": donation_id, "at": self.stamp(), "event": event, "detail": detail, "actor": actor})

    # ------------------------------------------------------------ validation and lookups
    def need(self, cond: bool, message: str, rule: str | None = None) -> None:
        if not cond:
            raise ValidationError(message, rule)

    def check_email(self, email: str) -> str:
        email = (email or "").strip().lower()
        self.need(bool(EMAIL_RE.match(email)), "Enter a valid email address.")
        return email

    def donor(self, donor_id: int) -> dict[str, Any]:
        d = self.db.row("SELECT * FROM donors WHERE id = ?", [donor_id])
        self.need(d is not None, "That donor does not exist.")
        assert d is not None
        return d

    def age(self, birth: str, on: str | None = None) -> int:
        b, t = self.parse_day(birth), self.parse_day(on or self.today())
        return t.year - b.year - ((t.month, t.day) < (b.month, b.day))

    def staff_name(self, staff_id: int | None) -> str:
        if not staff_id:
            return "System"
        return str(self.db.value("SELECT name FROM staff WHERE id = ?", [staff_id], "Staff"))
