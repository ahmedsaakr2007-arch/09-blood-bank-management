"""JSON routes of the RedDrop web app. The donor is passed as ?donor=ID, the staff member as ?staff=ID."""

from __future__ import annotations

from typing import Any, Callable

from logic.hub import RedDropHub


def _int(value: Any, default: int = 0) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _f(value: Any, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def build_routes(hub: RedDropHub) -> dict[str, Callable[[dict, dict], Any]]:
    def donor(q: dict, b: dict) -> int:
        return _int(q.get("donor", b.get("donor")), 1) or 1

    def staff(q: dict, b: dict) -> int:
        return _int(q.get("staff", b.get("staff")), 1) or 1

    def need_staff(q: dict, b: dict) -> None:
        hub.need(bool(hub.db.value("SELECT 1 FROM staff WHERE id = ? AND active = 1", [staff(q, b)], 0)), "Only blood bank staff can do this.")

    def guarded(fn: Callable[[dict, dict], Any]) -> Callable[[dict, dict], Any]:
        def inner(q: dict, b: dict) -> Any:
            need_staff(q, b)
            return fn(q, b)
        return inner

    def drive_or_center(b: dict) -> tuple[int, int]:
        return _int(b.get("center_id")), _int(b.get("drive_id"))

    def book(q: dict, b: dict) -> Any:
        c, d = drive_or_center(b)
        return hub.book(donor(q, b), b.get("day", ""), b.get("slot", ""), b.get("kind", "whole"), c, d)

    def rapid(q: dict, b: dict) -> Any:
        a = hub.db.row("SELECT donor_id FROM appointments WHERE id = ?", [_int(b.get("id"))])
        hub.need(a is not None and a["donor_id"] == donor(q, b), "That is not your appointment.")
        return hub.rapid_pass(_int(b.get("id")), b.get("answers", {}))

    def cancel_mine(q: dict, b: dict) -> Any:
        a = hub.db.row("SELECT donor_id FROM appointments WHERE id = ?", [_int(b.get("id"))])
        hub.need(a is not None and a["donor_id"] == donor(q, b), "That is not your appointment.")
        return hub.cancel_appointment(_int(b.get("id")))

    def slots(q: dict, b: dict) -> Any:
        return hub.slots(q.get("day", hub.today()), _int(q.get("center_id")), _int(q.get("drive_id")))

    def report_range(q: dict, b: dict) -> Any:
        today = hub.today()
        return hub.reports(q.get("start") or today[:8] + "01", q.get("end") or today)

    def screen(q: dict, b: dict) -> Any:
        return hub.screen(_int(b.get("id")), _f(b.get("hemoglobin")), _int(b.get("systolic")), _int(b.get("diastolic")), _int(b.get("pulse")), _f(b.get("temp_c")), _f(b.get("weight_kg")), staff(q, b))

    def new_request(q: dict, b: dict) -> Any:
        return hub.new_request(_int(b.get("hospital_id")), b.get("patient_ref", ""), b.get("patient_type", ""), b.get("component", ""), _int(b.get("units_needed")), b.get("urgency", "routine"), b.get("needed_by", ""), b.get("note", ""))

    def signin(q: dict, b: dict) -> Any:

        """The demo account the listing hands out. Nothing changes here."""

        hub.need(str(b.get("user", "")).strip().lower() == "demo" and str(b.get("pass", "")) == "demo1234",

                 "Wrong username or password.")

        return {"ok": True}


    routes: dict[str, Callable[[dict, dict], Any]] = {
        "/api/who": lambda q, b: hub.who(q.get("q", "")),
        "/api/signin": signin,
        "/api/lookups": lambda q, b: hub.lookups(),
        "/api/search": lambda q, b: hub.search(q.get("q", "")),
        "/api/settings": lambda q, b: hub.get_settings(),
        "/api/stock": lambda q, b: hub.stock(),
        "/api/drives": lambda q, b: hub.drives(q.get("when", "")),
        "/api/campaigns": lambda q, b: hub.campaigns(),
        # donor side
        "/api/home": lambda q, b: hub.donor_home(donor(q, b)),
        "/api/me": lambda q, b: hub.donor_profile(donor(q, b)),
        "/api/notifications": lambda q, b: hub.notifications(donor(q, b)),
        "/api/notifications/seen": lambda q, b: hub.mark_seen(donor(q, b)),
        "/api/slots": slots,
        "/api/book": book,
        "/api/appointment/cancel": cancel_mine,
        "/api/questions": lambda q, b: hub.questions(),
        "/api/rules": lambda q, b: hub.public_rules(),
        "/api/rapidpass": rapid,
        "/api/journey": lambda q, b: hub.journey(_int(q.get("id"))),
        "/api/me/save": lambda q, b: hub.save_donor({**hub.donor(donor(q, b)), **b}, donor(q, b)),
        "/api/centers": lambda q, b: hub.center_list(),
        "/api/register": lambda q, b: hub.save_donor(b),
        # staff side
        "/api/dashboard": guarded(lambda q, b: hub.dashboard()),
        "/api/donors": guarded(lambda q, b: hub.donors(q.get("q", ""), q.get("blood_type", ""), q.get("status", ""), q.get("city", ""))),
        "/api/donor": guarded(lambda q, b: hub.donor_profile(_int(q.get("id")))),
        "/api/donor/save": guarded(lambda q, b: hub.save_donor(b, _int(b.get("id")) or None)),
        "/api/donor/defer": guarded(lambda q, b: hub.defer(_int(b.get("id")), b.get("reason", "Medical reason"), b.get("until") or None, bool(b.get("permanent")))),
        "/api/donor/lift": guarded(lambda q, b: hub.lift_deferral(_int(b.get("id")))),
        "/api/appointments": guarded(lambda q, b: hub.appointments(q.get("day", ""), _int(q.get("center_id")), q.get("status", ""), _int(q.get("donor_id")))),
        "/api/appointment/book": guarded(lambda q, b: hub.book(_int(b.get("donor_id")), b.get("day", ""), b.get("slot", ""), b.get("kind", "whole"), *drive_or_center(b))),
        "/api/appointment/staffcancel": guarded(lambda q, b: hub.cancel_appointment(_int(b.get("id")))),
        "/api/screen": guarded(screen),
        "/api/collect": guarded(lambda q, b: hub.collect(_int(b.get("id")), _int(b.get("volume_ml"), 450), staff(q, b), b.get("reaction", ""))),
        "/api/donations": guarded(lambda q, b: hub.donations(q.get("status", ""), _int(q.get("donor_id")))),
        "/api/tests/pending": guarded(lambda q, b: hub.tests_pending()),
        "/api/tests/record": guarded(lambda q, b: hub.record_tests(_int(b.get("id")), b.get("results", {}), staff(q, b))),
        "/api/units": guarded(lambda q, b: hub.units(q.get("component", ""), q.get("blood_type", ""), q.get("status", ""), _int(q.get("center_id")), q.get("q", ""))),
        "/api/unit/discard": guarded(lambda q, b: hub.discard_unit(_int(b.get("id")), b.get("reason", ""), hub.staff_name(staff(q, b)))),
        "/api/unit/transfer": guarded(lambda q, b: hub.transfer_unit(_int(b.get("id")), _int(b.get("to_center")), hub.staff_name(staff(q, b)))),
        "/api/unit/receive": guarded(lambda q, b: hub.receive_unit(_int(b.get("id")), b.get("reason", ""), hub.staff_name(staff(q, b)))),
        "/api/fridges": guarded(lambda q, b: hub.fridges()),
        "/api/fridge/temp": guarded(lambda q, b: hub.log_temperature(_int(b.get("id")), _f(b.get("temp_c")), b.get("note", ""))),
        "/api/fridge/reset": guarded(lambda q, b: hub.reset_fridge(_int(b.get("id")))),
        "/api/requests": guarded(lambda q, b: hub.requests(q.get("status", ""), _int(q.get("hospital_id")))),
        "/api/request": guarded(lambda q, b: {"request": hub.request_row(_int(q.get("id"))), "candidates": hub.candidates(_int(q.get("id"))), "units": hub.db.rows("SELECT u.*, (SELECT result FROM crossmatches x WHERE x.unit_id = u.id AND x.request_id = u.request_id) AS crossmatch FROM units u WHERE u.request_id = ?", [_int(q.get("id"))])}),
        "/api/request/new": guarded(new_request),
        "/api/request/approve": guarded(lambda q, b: hub.approve(_int(b.get("id")), staff(q, b), bool(b.get("partial")))),
        "/api/request/crossmatch": guarded(lambda q, b: hub.crossmatch(_int(b.get("id")), staff(q, b))),
        "/api/request/issue": guarded(lambda q, b: hub.issue(_int(b.get("id")), staff(q, b), b.get("reason", ""))),
        "/api/request/deliver": guarded(lambda q, b: hub.deliver(_int(b.get("id")))),
        "/api/request/cancel": guarded(lambda q, b: hub.cancel_request(_int(b.get("id")), bool(b.get("reject")))),
        "/api/hospitals": guarded(lambda q, b: hub.hospitals()),
        "/api/drive/save": guarded(lambda q, b: hub.save_drive(b, _int(b.get("id")) or None)),
        "/api/drive/cancel": guarded(lambda q, b: hub.cancel_drive(_int(b.get("id")))),
        "/api/campaign/post": guarded(lambda q, b: hub.post_campaign(b.get("title", ""), b.get("body", ""), b.get("blood_type", ""))),
        "/api/level/save": guarded(lambda q, b: hub.set_level(b.get("blood_type", ""), _int(b.get("target")), _int(b.get("critical")))),
        "/api/staff": guarded(lambda q, b: hub.staff()),
        "/api/activity": guarded(lambda q, b: hub.activity()),
        "/api/reports": guarded(report_range),
    }
    return routes
