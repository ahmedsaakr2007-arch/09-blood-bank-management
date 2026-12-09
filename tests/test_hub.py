"""Rule tests for RedDrop (R1-R20). Every test starts from a freshly seeded demo database."""

from __future__ import annotations

import os
import sys
import tempfile
import unittest
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from data.database import Database  # noqa: E402
from data.seed import seed  # noqa: E402
from logic.core import rbc_ok, unit_ok  # noqa: E402
from logic.exceptions import ValidationError  # noqa: E402
from logic.hub import RedDropHub  # noqa: E402


def make_hub() -> RedDropHub:
    path = os.path.join(tempfile.mkdtemp(), "t.db")
    seed(path)
    db = Database(path)
    db.connect()
    hub = RedDropHub(db)
    hub.fixed_now = datetime(2026, 12, 2, 8, 0)
    return hub


COUNTER = [0]


def new_donor(hub: RedDropHub, **kw) -> int:
    COUNTER[0] += 1
    b = {"name": "Test Donor", "email": f"t{COUNTER[0]}@x.example", "phone": "+20 100 000 0000", "birth_date": "1995-05-05", "sex": "M", "weight_kg": 75.0, "blood_type": "O+", "city": "Cairo", "consent": 1}
    b.update(kw)
    return hub.save_donor(b)


def appointment(hub: RedDropHub, donor: int, slot: str = "10:00", day: str = "2026-12-03", kind: str = "whole") -> int:
    return hub.book(donor, day, slot, kind, 1)["id"]


class DonorRules(unittest.TestCase):
    def test_r1_age_limits(self):
        hub = make_hub()
        young = new_donor(hub, birth_date="2012-01-01")
        old = new_donor(hub, birth_date="1950-01-01")
        for d in (young, old):
            e = hub.eligibility(d)
            self.assertFalse(e["ok"]); self.assertIn("R1", e["rules"])

    def test_r2_weight(self):
        hub = make_hub()
        self.assertIn("R2", hub.eligibility(new_donor(hub, weight_kg=44.0))["rules"])

    def test_r3_and_r20_interval_and_next_date(self):
        hub = make_hub()
        d = new_donor(hub)
        a = appointment(hub, d)
        hub.screen(a, 14.5, 120, 80, 70, 36.6, 75)
        hub.collect(a, 450, 3)
        e = hub.eligibility(d, "whole", "2026-12-20")
        self.assertFalse(e["ok"]); self.assertIn("R3", e["rules"])
        self.assertEqual(hub.donor_profile(d)["eligibility"]["next_date"], "2027-01-27")      # R20: 56 days after the donation on 2026-12-02
        self.assertTrue(hub.eligibility(d, "whole", "2027-02-01")["ok"])

    def test_r4_low_hemoglobin_defers(self):
        hub = make_hub()
        d = new_donor(hub, sex="F")
        r = hub.screen(appointment(hub, d), 11.8, 120, 80, 70, 36.6, 65)
        self.assertFalse(r["passed"]); self.assertIn("R4", r["rules"])
        self.assertTrue(hub.donor(d)["deferred_until"])                                        # R6

    def test_r5_vitals(self):
        hub = make_hub()
        for args in ((14, 200, 80, 70, 36.6, 75), (14, 120, 80, 120, 36.6, 75), (14, 120, 80, 70, 38.2, 75)):
            d = new_donor(hub)
            self.assertIn("R5", hub.screen(appointment(hub, d), *args)["rules"])

    def test_r7_one_appointment_per_day_and_deferred(self):
        hub = make_hub()
        d = new_donor(hub)
        appointment(hub, d)
        with self.assertRaises(ValidationError) as ctx:
            appointment(hub, d, "11:00")
        self.assertEqual(ctx.exception.rule, "R7")
        hub.defer(d, "Test", permanent=True)
        with self.assertRaises(ValidationError):
            appointment(hub, d, "11:00", "2026-12-04")

    def test_r8_beds_limit(self):
        hub = make_hub()
        free = {s["slot"]: s["free"] for s in hub.slots("2026-12-05", 3)}["10:00"]
        for _ in range(free):
            hub.book(new_donor(hub), "2026-12-05", "10:00", "whole", 3)
        with self.assertRaises(ValidationError) as ctx:
            hub.book(new_donor(hub), "2026-12-05", "10:00", "whole", 3)
        self.assertEqual(ctx.exception.rule, "R8")


class BloodRules(unittest.TestCase):
    def donate(self, hub: RedDropHub, bt: str = "A+") -> int:
        d = new_donor(hub, blood_type=bt)
        a = appointment(hub, d)
        hub.screen(a, 14.5, 120, 80, 70, 36.6, 75)
        return hub.collect(a, 450, 3)["donation_id"]

    def test_r9_units_start_in_quarantine_with_shelf_life(self):
        hub = make_hub()
        did = self.donate(hub)
        units = hub.db.rows("SELECT * FROM units WHERE donation_id = ?", [did])
        self.assertEqual({u["component"] for u in units}, {"RBC", "PLASMA", "PLATELETS"})
        self.assertTrue(all(u["status"] == "quarantine" for u in units))
        days = {u["component"]: (datetime.fromisoformat(u["expires_at"]) - datetime.fromisoformat(u["made_at"])).days for u in units}
        self.assertEqual((days["RBC"], days["PLATELETS"]), (42, 5))

    def test_r10_reactive_test_discards_and_defers_for_life(self):
        hub = make_hub()
        did = self.donate(hub)
        res = {t: "negative" for t in ("HIV", "HBV", "HCV", "Syphilis", "Malaria")}
        res["HBV"] = "reactive"
        self.assertFalse(hub.record_tests(did, res, 2)["cleared"])
        self.assertTrue(all(u["status"] == "discarded" for u in hub.db.rows("SELECT status FROM units WHERE donation_id = ?", [did])))
        donor = hub.donor(hub.db.value("SELECT donor_id FROM donations WHERE id = ?", [did], 0))
        self.assertEqual(donor["permanent_deferral"], 1)

    def test_clean_tests_release_units(self):
        hub = make_hub()
        did = self.donate(hub)
        self.assertTrue(hub.record_tests(did, {t: "negative" for t in ("HIV", "HBV", "HCV", "Syphilis", "Malaria")}, 2)["cleared"])
        self.assertTrue(all(u["status"] == "available" for u in hub.db.rows("SELECT status FROM units WHERE donation_id = ?", [did])))

    def test_r12_r14_compatibility(self):
        self.assertTrue(rbc_ok("O-", "AB+")); self.assertFalse(rbc_ok("A+", "O+")); self.assertFalse(rbc_ok("O+", "O-"))       # Rh positive never to Rh negative
        self.assertTrue(unit_ok("PLASMA", "AB+", "O-")); self.assertFalse(unit_ok("PLASMA", "O+", "A+")); self.assertTrue(unit_ok("PLATELETS", "B-", "A+"))

    def test_r13_first_expiring_first_out(self):
        hub = make_hub()
        rid = hub.new_request(1, "PT-1", "O+", "RBC", 1, "routine", "", "", "Dr Test")
        cands = hub.candidates(rid)
        self.assertGreater(len(cands), 1)
        self.assertEqual([c["expires_at"] for c in cands], sorted(c["expires_at"] for c in cands))

    def test_r11_expired_unit_is_never_offered(self):
        hub = make_hub()
        rid = hub.new_request(1, "PT-1", "O+", "RBC", 1, "routine", "", "", "Dr Test")
        for c in hub.candidates(rid):
            self.assertEqual(hub.db.value("SELECT status FROM units WHERE id = ?", [c["id"]], ""), "available")
            self.assertGreater(c["expires_at"], hub.now_s())

    def test_r15_r17_r18_request_flow(self):
        hub = make_hub()
        rid = hub.new_request(1, "PT-2", "A+", "RBC", 2, "urgent", "", "", "Dr Test")
        with self.assertRaises(ValidationError) as ctx:
            hub.issue(rid)
        self.assertEqual(ctx.exception.rule, "R18")                                             # not approved yet
        hub.approve(rid, 1)
        self.assertEqual(hub.db.value("SELECT COUNT(*) FROM units WHERE request_id = ? AND status = 'reserved'", [rid], 0), 2)
        with self.assertRaises(ValidationError) as ctx:
            hub.issue(rid)
        self.assertEqual(ctx.exception.rule, "R17")                                             # crossmatch first
        hub.crossmatch(rid, 2)
        with self.assertRaises(ValidationError) as ctx:
            hub.issue(rid, 2)
        self.assertIn("reason", str(ctx.exception).lower())                                     # a reason is required
        hub.issue(rid, 2, "Emergency release, theatre 3")
        hub.deliver(rid)
        self.assertEqual(hub.request_row(rid)["status"], "delivered")

    def test_r15_not_enough_units_blocks_full_approval(self):
        hub = make_hub()
        rid = hub.new_request(1, "PT-3", "O-", "RBC", 20, "routine", "", "", "Dr Test")
        with self.assertRaises(ValidationError) as ctx:
            hub.approve(rid, 1)
        self.assertEqual(ctx.exception.rule, "R15")

    def test_r16_critical_stock_raises_alert(self):
        hub = make_hub()
        self.assertIn("O-", hub.stock()["alerts"])

    def test_r19_cold_chain_break_discards_units(self):
        hub = make_hub()
        f = hub.db.row("SELECT * FROM fridges WHERE kind = 'PLATELETS' LIMIT 1")
        assert f is not None
        before = hub.db.value("SELECT COUNT(*) FROM units WHERE fridge_id = ? AND status = 'available'", [f["id"]], 0)
        hub.log_temperature(f["id"], 30.0, "", "2026-12-02T07:00")
        hub.log_temperature(f["id"], 30.5, "", "2026-12-02T07:40")
        self.assertEqual(hub.db.value("SELECT status FROM fridges WHERE id = ?", [f["id"]], ""), "alarm")
        self.assertEqual(hub.db.value("SELECT COUNT(*) FROM units WHERE fridge_id = ? AND status = 'available'", [f["id"]], 0), 0 if before else 0)

    def test_badges_after_first_donation(self):
        hub = make_hub()
        d = new_donor(hub)
        a = appointment(hub, d)
        hub.screen(a, 14.5, 120, 80, 70, 36.6, 75)
        hub.collect(a, 450, 3)
        self.assertIn("First Drop", [b["badge"] for b in hub.donor_profile(d)["badges"]])


if __name__ == "__main__":
    unittest.main(verbosity=2)
