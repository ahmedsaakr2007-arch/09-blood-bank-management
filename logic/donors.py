"""Donors: eligibility, appointments, the RapidPass questionnaire, health screening, deferrals and badges."""

from __future__ import annotations

from datetime import timedelta
from typing import Any

from logic.core import COMPONENTS, HB_MIN, INTERVAL_DAYS, MAX_AGE, MIN_AGE, MIN_WEIGHT, TYPES, Base

# RapidPass questions: key -> (text, days of deferral when answered yes; 0 = just a flag)
QUESTIONS = {
    "feeling_well": ("Are you feeling well today?", -1),          # answered NO defers
    "fever": ("Fever, cough or infection in the last 14 days?", 14),
    "antibiotics": ("Taking antibiotics for an infection?", 14),
    "tattoo": ("Tattoo or piercing in the last 3 months?", 90),
    "malaria_travel": ("Travel to a malaria area in the last 3 months?", 90),
    "surgery": ("Surgery in the last 6 months?", 180),
    "pregnant": ("Pregnant or gave birth in the last 6 months?", 180),
    "vaccine": ("Vaccinated in the last 14 days?", 14),
    "dental": ("Dental work in the last 3 days?", 3),
}
BADGES = [(1, "First Drop"), (3, "Bronze Hero"), (5, "Silver Hero"), (10, "Gold Hero"), (25, "Platinum Hero"), (50, "Life Saver")]


KIND_WORD = {"whole": "whole blood", "platelets": "platelet", "plasma": "plasma"}


def nice_day(day: str | None) -> str:
    """A date the way the screens show it: Feb 17, 2027."""
    if not day:
        return ""
    from datetime import date as _date
    d = _date.fromisoformat(day[:10])
    return f"{d.strftime('%b')} {d.day}, {d.year}"


class Donors(Base):
    # ------------------------------------------------------------ eligibility
    def eligibility(self, donor_id: int, kind: str = "whole", day: str | None = None) -> dict[str, Any]:
        d = self.donor(donor_id)
        last = self.db.row("SELECT at, kind FROM donations WHERE donor_id = ? ORDER BY at DESC LIMIT 1", [d["id"]])
        return self.rule(d, last, kind, day)

    def rule(self, d: dict[str, Any], last: dict[str, Any] | None, kind: str = "whole", day: str | None = None) -> dict[str, Any]:
        """The eligibility rule itself, from a donor row and that donor's last donation.

        Kept separate from the lookup so a list of donors can be judged from one query for all of
        their last donations instead of two queries each."""
        day = day or self.today()
        reasons: list[str] = []
        rules: list[str] = []
        age = self.age(d["birth_date"], day)
        if age < MIN_AGE or age > MAX_AGE:
            reasons.append(f"Donors must be {MIN_AGE} to {MAX_AGE} years old."); rules.append("R1")
        if d["weight_kg"] < MIN_WEIGHT:
            reasons.append(f"Weight must be at least {int(MIN_WEIGHT)} kg."); rules.append("R2")
        if d["permanent_deferral"]:
            reasons.append("Permanently deferred: " + (d["deferral_reason"] or "medical reason") + "."); rules.append("R6")
        elif d["deferred_until"] and d["deferred_until"] > day:
            reasons.append("Temporarily deferred until " + nice_day(d["deferred_until"]) + "."); rules.append("R6")
        nxt = self.next_date(d, last, kind)
        if nxt and nxt > day:
            reasons.append("The next " + KIND_WORD.get(kind, kind) + " donation is possible from " + nice_day(nxt) + "."); rules.append("R3")
        return {"ok": not reasons, "reasons": reasons, "rules": rules, "next_date": nxt, "age": age}

    def next_eligible(self, d: dict[str, Any], kind: str = "whole") -> str | None:
        """R3 / R20: the first day the donor may give this kind of donation again."""
        last = self.db.row("SELECT at, kind FROM donations WHERE donor_id = ? ORDER BY at DESC LIMIT 1", [d["id"]])
        return self.next_date(d, last, kind)

    def next_date(self, d: dict[str, Any], last: dict[str, Any] | None, kind: str = "whole") -> str | None:
        best = None
        if last:
            if last["kind"] == "whole":
                gap = INTERVAL_DAYS.get(kind, 56)
            elif last["kind"] == "platelets":
                gap = 7
            else:
                gap = 7 if kind == "platelets" else 28
            best = (self.parse_day(last["at"]) + timedelta(days=gap)).isoformat()
        if d["deferred_until"] and (best is None or d["deferred_until"] > best):
            best = d["deferred_until"]
        return best

    def last_donations(self, ids: list[int]) -> dict[int, dict[str, Any]]:
        """One query for the newest donation of every donor in the list."""
        if not ids:
            return {}
        marks = ",".join("?" for _ in ids)
        rows = self.db.rows(f"SELECT donor_id, at, kind FROM donations WHERE donor_id IN ({marks}) ORDER BY at DESC", list(ids))
        newest: dict[int, dict[str, Any]] = {}
        for r in rows:
            newest.setdefault(r["donor_id"], r)
        return newest

    # ------------------------------------------------------------ donors
    def donors(self, q: str = "", blood_type: str = "", status: str = "", city: str = "") -> list[dict[str, Any]]:
        sql, args = "SELECT * FROM donors WHERE 1 = 1", []
        if q:
            sql += " AND (name LIKE ? OR code LIKE ? OR email LIKE ? OR phone LIKE ?)"
            args += [f"%{q}%"] * 4
        if blood_type:
            sql += " AND blood_type = ?"
            args.append(blood_type)
        if city:
            sql += " AND city LIKE ?"
            args.append(f"%{city}%")
        rows = self.db.rows(sql, args)
        # a register reads by surname; split for sorting only, the name stays one string
        rows.sort(key=lambda r: (r["name"].split()[-1], r["name"].split()[0]))
        today = self.today()
        last = self.last_donations([r["id"] for r in rows])
        out = []
        for d in rows:
            # judge every kind, not just whole blood, and show the earliest date a donor may give:
            # the list must never tell a manager a donor is later than the donor's own file says
            lastd = last.get(d["id"])
            e = self.rule(d, lastd, "whole", today)
            soonest = e["next_date"]
            ok = e["ok"]
            for k in ("platelets", "plasma"):
                ek = self.rule(d, lastd, k, today)
                ok = ok or ek["ok"]
                if ek["next_date"] and (soonest is None or ek["next_date"] < soonest):
                    soonest = ek["next_date"]
            d["eligible"] = ok
            d["eligible_whole"] = e["ok"]
            d["next_date"] = None if ok else soonest
            d["age"] = e["age"]
            d.pop("pin", None)
            if status == "eligible" and not e["ok"] or status == "deferred" and not (d["permanent_deferral"] or (d["deferred_until"] and d["deferred_until"] > today)):
                continue
            out.append(d)
        return out

    def save_donor(self, b: dict[str, Any], donor_id: int | None = None) -> int:
        name = str(b.get("name", "")).strip()
        self.need(len(name) >= 3, "Enter the donor's full name.")
        email = self.check_email(b.get("email", ""))
        self.need(b.get("blood_type") in TYPES, "Choose a blood type.")
        self.need(b.get("sex") in ("F", "M"), "Choose the sex on record.")
        self.parse_day(b.get("birth_date", ""))
        weight = float(b.get("weight_kg") or 0)
        self.need(30 <= weight <= 250, "Enter a realistic weight in kg.")
        dup = self.db.value("SELECT id FROM donors WHERE email = ? AND id != ?", [email, donor_id or 0], 0)
        self.need(not dup, "A donor with that email already exists.")
        vals = {"name": name, "email": email, "phone": str(b.get("phone", "")), "birth_date": b["birth_date"], "sex": b["sex"], "weight_kg": weight, "blood_type": b["blood_type"], "city": str(b.get("city", "")), "notes": str(b.get("notes", ""))}
        if donor_id:
            self.donor(donor_id)
            self.db.update("donors", donor_id, vals)
            self.log("Staff", "Donor updated", name)
            return donor_id
        vals.update({"code": self.new_code("D", "donors", 5), "joined": self.today()})
        new_id = self.db.insert("donors", vals)
        self.log("Staff", "Donor registered", name)
        self.notify(new_id, "Welcome to RedDrop. Book your first donation.", "#/d/book")
        return new_id

    def donor_profile(self, donor_id: int) -> dict[str, Any]:
        d = self.donor(donor_id)
        d.pop("pin", None)
        e = self.eligibility(donor_id)
        history = self.db.rows("SELECT d.*, c.name AS center FROM donations d LEFT JOIN centers c ON c.id = d.center_id WHERE d.donor_id = ? ORDER BY d.at DESC", [donor_id])
        for h in history:
            h["journey"] = self.journey_stage(h)
        vitals = self.db.rows("SELECT * FROM screenings WHERE donor_id = ? ORDER BY at DESC LIMIT 12", [donor_id])
        appts = self.db.rows("SELECT a.*, c.name AS center, c.address, dr.name AS drive FROM appointments a LEFT JOIN centers c ON c.id = a.center_id LEFT JOIN drives dr ON dr.id = a.drive_id WHERE a.donor_id = ? ORDER BY a.day DESC, a.slot DESC LIMIT 20", [donor_id])
        return {"donor": d, "eligibility": e, "history": history, "vitals": vitals, "appointments": appts,
                "badges": self.db.rows("SELECT * FROM badges WHERE donor_id = ? ORDER BY earned_at", [donor_id]),
                "deferrals": self.db.rows("SELECT * FROM deferrals WHERE donor_id = ? ORDER BY at DESC", [donor_id]),
                "liters": round(sum(h["volume_ml"] for h in history) / 1000, 2), "lives": len(history) * 3,
                "next_badge": next(({"badge": n, "at": c} for c, n in BADGES if c > d["donations_count"]), None)}

    def journey_stage(self, donation: dict[str, Any]) -> str:
        """The blood journey a donor can follow: collected, testing, processing, in stock, with a hospital."""
        st = donation["status"]
        if st == "discarded":
            return "discarded"
        if st == "collected":
            return "testing"
        units = self.db.rows("SELECT status FROM units WHERE donation_id = ?", [donation["id"]])
        if any(u["status"] in ("issued", "delivered") for u in units):
            return "hospital"
        if any(u["status"] in ("available", "reserved") for u in units):
            return "stock"
        return "processing"

    def donor_pin_ok(self, donor_id: int, pin: str) -> bool:
        return str(self.donor(donor_id)["pin"]) == str(pin)

    # ------------------------------------------------------------ slots and appointments
    def slots(self, day: str, center_id: int = 0, drive_id: int = 0) -> list[dict[str, Any]]:
        """R8: every half hour has as many places as there are beds."""
        self.parse_day(day)
        if drive_id:
            dr = self.db.row("SELECT * FROM drives WHERE id = ?", [drive_id])
            self.need(dr is not None, "That blood drive does not exist.")
            assert dr is not None
            start, end, beds = dr["start_hour"], dr["end_hour"], dr["beds"]
            self.need(dr["day"] == day, "That drive happens on " + dr["day"] + ".")
        else:
            c = self.db.row("SELECT * FROM centers WHERE id = ?", [center_id])
            self.need(c is not None, "Choose a donation centre.")
            assert c is not None
            start, end, beds = c["open_hour"], c["close_hour"], c["beds"]
        out = []
        now = self.now_s()
        for hh in range(start, end):
            for mm in (0, 30):
                slot = f"{hh:02d}:{mm:02d}"
                used = self.db.value("SELECT COUNT(*) FROM appointments WHERE day = ? AND slot = ? AND status IN ('booked','checked_in') AND " + ("drive_id = ?" if drive_id else "center_id = ? AND drive_id IS NULL"), [day, slot, drive_id or center_id])
                out.append({"slot": slot, "free": max(0, beds - used), "booked": used, "beds": beds, "past": f"{day}T{slot}" < now})
        return out

    def book(self, donor_id: int, day: str, slot: str, kind: str = "whole", center_id: int = 0, drive_id: int = 0) -> dict[str, Any]:
        self.need(kind in INTERVAL_DAYS, "Choose whole blood, platelets or plasma.")
        self.parse_day(day)
        self.need(f"{day}T{slot}" >= self.now_s(), "That time has already passed.")
        e = self.eligibility(donor_id, kind, day)
        self.need(e["ok"], e["reasons"][0] if e["reasons"] else "Not eligible.", e["rules"][0] if e["rules"] else "R7")
        same = self.db.value("SELECT 1 FROM appointments WHERE donor_id = ? AND day = ? AND status IN ('booked','checked_in')", [donor_id, day], 0)
        self.need(not same, "You already have an appointment that day.", "R7")
        free = {s["slot"]: s["free"] for s in self.slots(day, center_id, drive_id)}
        self.need(slot in free, "That time is not offered.")
        self.need(free[slot] > 0, "That time is full. Choose another.", "R8")
        cid = center_id or self.db.value("SELECT center_id FROM drives WHERE id = ?", [drive_id], None)
        aid = self.db.insert("appointments", {"code": self.new_code("A", "appointments", 5), "donor_id": donor_id, "center_id": cid, "drive_id": drive_id or None, "day": day, "slot": slot, "kind": kind, "status": "booked", "created_at": self.stamp()})
        a = self.db.row("SELECT * FROM appointments WHERE id = ?", [aid])
        assert a is not None
        self.notify(donor_id, f"Appointment booked for {day} at {slot}. Complete your RapidPass to save time.", "#/d/appointments")
        self.log(self.donor(donor_id)["name"], "Appointment booked", f"{day} {slot} {kind}")
        return a

    def cancel_appointment(self, appt_id: int) -> None:
        a = self.db.row("SELECT * FROM appointments WHERE id = ?", [appt_id])
        self.need(a is not None, "That appointment does not exist.")
        assert a is not None
        self.need(a["status"] == "booked", "Only booked appointments can be cancelled.")
        self.db.update("appointments", appt_id, {"status": "cancelled"})
        self.notify(a["donor_id"], "Your appointment on " + a["day"] + " was cancelled.", "#/d/book")

    def appointments(self, day: str = "", center_id: int = 0, status: str = "", donor_id: int = 0) -> list[dict[str, Any]]:
        sql = "SELECT a.*, d.name, d.code AS donor_code, d.blood_type, c.name AS center, dr.name AS drive FROM appointments a JOIN donors d ON d.id = a.donor_id LEFT JOIN centers c ON c.id = a.center_id LEFT JOIN drives dr ON dr.id = a.drive_id WHERE 1 = 1"
        args: list[Any] = []
        for col, v in (("a.day", day), ("a.center_id", center_id), ("a.status", status), ("a.donor_id", donor_id)):
            if v:
                sql += f" AND {col} = ?"
                args.append(v)
        return self.db.rows(sql + " ORDER BY a.day, a.slot", args)

    # ------------------------------------------------------------ RapidPass questionnaire
    def questions(self) -> list[dict[str, Any]]:
        return [{"key": k, "text": t, "good": v == -1} for k, (t, v) in QUESTIONS.items()]

    def rapid_pass(self, appt_id: int, answers: dict[str, bool]) -> dict[str, Any]:
        a = self.db.row("SELECT * FROM appointments WHERE id = ?", [appt_id])
        self.need(a is not None, "That appointment does not exist.")
        assert a is not None
        self.need(a["status"] == "booked", "The RapidPass is for booked appointments.")
        flags, days = [], 0
        for k, (text, d) in QUESTIONS.items():
            ans = bool(answers.get(k, d == -1))
            if d == -1 and not ans:
                flags.append("Not feeling well")
                days = max(days, 3)
            elif d > 0 and ans:
                flags.append(text.rstrip("?"))
                days = max(days, d)
        import json
        passed = not flags
        self.db.insert("questionnaires", {"appointment_id": appt_id, "donor_id": a["donor_id"], "at": self.stamp(), "answers": json.dumps(answers), "flags": "; ".join(flags), "passed": 1 if passed else 0})
        self.db.update("appointments", appt_id, {"rapid_pass": 1 if passed else 0})
        if not passed:
            until = (self.today_date() + timedelta(days=days)).isoformat()
            self.defer(a["donor_id"], "RapidPass: " + flags[0], until=until, source="questionnaire")
            self.db.update("appointments", appt_id, {"status": "cancelled", "note": "Deferred by RapidPass"})
        return {"passed": passed, "flags": flags, "defer_days": days}

    def today_date(self):
        return self.parse_day(self.today())

    # ------------------------------------------------------------ screening and deferral
    def screen(self, appt_id: int, hemoglobin: float, systolic: int, diastolic: int, pulse: int, temp_c: float, weight_kg: float, staff_id: int = 0) -> dict[str, Any]:
        a = self.db.row("SELECT * FROM appointments WHERE id = ?", [appt_id])
        self.need(a is not None, "That appointment does not exist.")
        assert a is not None
        self.need(a["status"] in ("booked", "checked_in"), "This appointment is already closed.")
        d = self.donor(a["donor_id"])
        problems: list[str] = []
        rules: list[str] = []
        if weight_kg < MIN_WEIGHT:
            problems.append("Weight below 50 kg"); rules.append("R2")
        if hemoglobin < HB_MIN[d["sex"]]:
            problems.append(f"Hemoglobin {hemoglobin} g/dL is below {HB_MIN[d['sex']]}"); rules.append("R4")
        if not (90 <= systolic <= 180 and 50 <= diastolic <= 100):
            problems.append(f"Blood pressure {systolic}/{diastolic} is outside 90-180 / 50-100"); rules.append("R5")
        if not 50 <= pulse <= 100:
            problems.append(f"Pulse {pulse} is outside 50-100"); rules.append("R5")
        if temp_c > 37.5:
            problems.append(f"Temperature {temp_c} C is above 37.5"); rules.append("R5")
        passed = not problems
        sid = self.db.insert("screenings", {"donor_id": d["id"], "appointment_id": appt_id, "at": self.stamp(), "hemoglobin": hemoglobin, "systolic": systolic, "diastolic": diastolic, "pulse": pulse, "temp_c": temp_c, "weight_kg": weight_kg,
                                            "passed": 1 if passed else 0, "reason": "; ".join(problems), "staff_id": staff_id or None})
        self.db.update("donors", d["id"], {"weight_kg": weight_kg})
        if passed:
            self.db.update("appointments", appt_id, {"status": "checked_in"})
        else:
            days = 90 if "R4" in rules else 14 if "R5" in rules else 30
            self.defer(d["id"], problems[0], until=(self.today_date() + timedelta(days=days)).isoformat(), source="screening")
            self.db.update("appointments", appt_id, {"status": "deferred", "note": problems[0]})
        return {"id": sid, "passed": passed, "problems": problems, "rules": rules}

    def defer(self, donor_id: int, reason: str, until: str | None = None, permanent: bool = False, source: str = "staff") -> None:
        """R6: a temporary deferral has an end date, a permanent one never ends."""
        d = self.donor(donor_id)
        self.db.insert("deferrals", {"donor_id": donor_id, "at": self.stamp(), "reason": reason, "until": until, "permanent": 1 if permanent else 0, "source": source})
        if permanent:
            self.db.update("donors", donor_id, {"permanent_deferral": 1, "deferral_reason": reason})
        elif until and (not d["deferred_until"] or until > d["deferred_until"]):
            self.db.update("donors", donor_id, {"deferred_until": until, "deferral_reason": reason})
        self.notify(donor_id, "You cannot donate for now: " + reason + (". Eligible again " + until if until and not permanent else ""), "#/d/home")
        self.log("Staff", "Donor deferred", f"{d['name']}: {reason}")

    def lift_deferral(self, donor_id: int) -> None:
        d = self.donor(donor_id)
        self.need(not d["permanent_deferral"], "A permanent deferral cannot be lifted here.", "R10")
        self.db.update("donors", donor_id, {"deferred_until": None, "deferral_reason": None})
        self.db.run("UPDATE deferrals SET lifted = 1 WHERE donor_id = ?", [donor_id])
        self.log("Staff", "Deferral lifted", d["name"])

    def award_badges(self, donor_id: int) -> list[str]:
        d = self.donor(donor_id)
        have = {b["badge"] for b in self.db.rows("SELECT badge FROM badges WHERE donor_id = ?", [donor_id])}
        new = []
        for count, name in BADGES:
            if d["donations_count"] >= count and name not in have:
                self.db.insert("badges", {"donor_id": donor_id, "badge": name, "earned_at": self.stamp()})
                self.notify(donor_id, "You earned the " + name + " badge.", "#/d/badges")
                new.append(name)
        return new

    def component_names(self) -> list[str]:
        return list(COMPONENTS)
