"""Tests for the booking slots, the seven day expiry window, receiving a unit back and the city filter."""

from __future__ import annotations

import os
import sys
import tempfile
import unittest
from datetime import datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from data.database import Database          # noqa: E402
from data.seed import seed                  # noqa: E402
from logic.exceptions import ValidationError  # noqa: E402
from logic.hub import RedDropHub            # noqa: E402


def make_hub() -> RedDropHub:
    path = os.path.join(tempfile.mkdtemp(), "t.db")
    seed(path)
    db = Database(path)
    db.connect()
    hub = RedDropHub(db)
    hub.fixed_now = datetime(2026, 12, 2, 8, 0)
    return hub


class SlotTests(unittest.TestCase):
    def test_a_slot_reports_how_many_places_are_booked(self):
        hub = make_hub()
        day = "2026-12-03"
        before = {s["slot"]: s for s in hub.slots(day, 1)}["10:00"]
        self.assertEqual(before["booked"], 0)
        self.assertEqual(before["free"], before["beds"])
        donor = hub.save_donor({"name": "Slot Tester", "email": "slot@x.example", "phone": "+20 100 000 0001",
                                "birth_date": "1995-05-05", "sex": "M", "weight_kg": 75.0, "blood_type": "O+",
                                "city": "Cairo", "consent": 1})
        hub.book(donor, day, "10:00", "whole", 1)
        after = {s["slot"]: s for s in hub.slots(day, 1)}["10:00"]
        self.assertEqual(after["booked"], 1)
        self.assertEqual(after["free"], before["free"] - 1)


class ExpiryWindowTests(unittest.TestCase):
    def test_a_unit_expiring_in_six_days_is_counted_and_one_in_twelve_is_not(self):
        hub = make_hub()
        centre = hub.db.value("SELECT id FROM centers LIMIT 1")
        def add(code: str, days: int) -> None:
            hub.db.insert("units", {"code": code, "donation_id": 1, "blood_type": "O+", "component": "RBC",
                                    "volume_ml": 450, "made_at": "2026-12-01T09:00",
                                    "expires_at": (datetime(2026, 12, 2, 8, 0) + timedelta(days=days)).strftime("%Y-%m-%dT%H:%M"),
                                    "status": "available", "center_id": centre, "updated_at": "2026-12-01T09:00"})
        base = [t for t in hub.stock()["types"] if t["blood_type"] == "O+"][0]["expiring"]
        add("SOON-1", 6)
        self.assertEqual([t for t in hub.stock()["types"] if t["blood_type"] == "O+"][0]["expiring"], base + 1)
        add("LATER-1", 12)
        self.assertEqual([t for t in hub.stock()["types"] if t["blood_type"] == "O+"][0]["expiring"], base + 1)


class ReceiveTests(unittest.TestCase):
    def test_a_unit_comes_back_to_stock_with_its_reason(self):
        hub = make_hub()
        unit = hub.db.row("SELECT * FROM units WHERE status = 'available' LIMIT 1")
        assert unit is not None
        hub.db.update("units", unit["id"], {"status": "issued"})
        with self.assertRaises(ValidationError):
            hub.receive_unit(unit["id"], "")
        hub.receive_unit(unit["id"], "Returned from the ward", "Tester")
        self.assertEqual(hub.db.value("SELECT status FROM units WHERE id = ?", [unit["id"]]), "available")
        events = [e["event"] for e in hub.db.rows("SELECT event FROM unit_events WHERE unit_id = ? ORDER BY id", [unit["id"]])]
        self.assertIn("Received back", events)
        detail = hub.db.value("SELECT detail FROM unit_events WHERE unit_id = ? AND event = 'Received back'", [unit["id"]])
        self.assertEqual(detail, "Returned from the ward")


class CityFilterTests(unittest.TestCase):
    def test_donors_can_be_found_by_city(self):
        hub = make_hub()
        hub.save_donor({"name": "Alex Person", "email": "alex@x.example", "phone": "+20 100 000 0002",
                        "birth_date": "1994-04-04", "sex": "M", "weight_kg": 80.0, "blood_type": "A+",
                        "city": "Alexandria", "consent": 1})
        found = hub.donors("", "", "", "Alexandria")
        self.assertTrue(found)
        self.assertTrue(all(d["city"] == "Alexandria" for d in found))
        self.assertEqual(hub.donors("", "", "", "Nowhereville"), [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
