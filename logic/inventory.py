"""Inventory: donations, infectious disease tests, component units, stock levels, fridges and cold chain."""

from __future__ import annotations

from datetime import timedelta
from typing import Any

from logic.core import COLD_CHAIN_MIN, COMPONENTS, FRIDGE_RANGE, SHELF_DAYS, TESTS, TYPES, VOLUME
from logic.donors import Donors


class Inventory(Donors):
    # ------------------------------------------------------------ donation
    def collect(self, appt_id: int, volume_ml: int = 450, staff_id: int = 0, reaction: str = "") -> dict[str, Any]:
        a = self.db.row("SELECT * FROM appointments WHERE id = ?", [appt_id])
        self.need(a is not None, "That appointment does not exist.")
        assert a is not None
        self.need(a["status"] == "checked_in", "Screen the donor first. Only a donor who passed the screening can donate.", "R6")
        self.need(200 <= volume_ml <= 600, "Volume must be between 200 and 600 ml.")
        d = self.donor(a["donor_id"])
        e = self.eligibility(d["id"], a["kind"], a["day"])
        self.need(e["ok"], e["reasons"][0] if e["reasons"] else "Not eligible.", e["rules"][0] if e["rules"] else "R3")
        did = self.db.insert("donations", {"code": self.new_code("BAG", "donations", 6), "donor_id": d["id"], "appointment_id": appt_id, "center_id": a["center_id"], "drive_id": a["drive_id"], "at": self.stamp(),
                                           "kind": a["kind"], "volume_ml": volume_ml, "blood_type": d["blood_type"], "status": "collected", "reaction": reaction, "staff_id": staff_id or None})
        self.db.update("appointments", appt_id, {"status": "completed"})
        self.db.update("donors", d["id"], {"donations_count": d["donations_count"] + 1, "last_donation": a["day"], "last_kind": a["kind"], "points": d["points"] + 10 * (2 if a["kind"] != "whole" else 1)})
        self.event(None, did, "Collected", f"{volume_ml} ml, {a['kind']}", self.staff_name(staff_id))
        self.make_units(did)
        badges = self.award_badges(d["id"])
        self.notify(d["id"], "Thank you. Your donation is on its way to testing. Follow its journey.", "#/d/journey")
        nxt = self.next_eligible(self.donor(d["id"]), "whole")
        self.log(self.staff_name(staff_id), "Donation collected", f"{d['name']} {d['blood_type']} {a['kind']}")
        return {"donation_id": did, "code": self.db.value("SELECT code FROM donations WHERE id = ?", [did], ""), "next_eligible": nxt, "badges": badges}

    def make_units(self, donation_id: int) -> None:
        """R9: split the donation into components; every unit waits in quarantine until the tests are clear."""
        don = self.db.row("SELECT * FROM donations WHERE id = ?", [donation_id])
        assert don is not None
        comps = {"whole": [("RBC", 1), ("PLASMA", 1), ("PLATELETS", 1)], "platelets": [("PLATELETS", 1)], "plasma": [("PLASMA", 2)]}[don["kind"]]
        made = self.parse_day(don["at"])
        for comp, n in comps:
            for _ in range(n):
                fridge = self.db.row("SELECT id FROM fridges WHERE center_id = ? AND kind = ? ORDER BY id LIMIT 1", [don["center_id"], comp]) or self.db.row("SELECT id FROM fridges WHERE kind = ? ORDER BY id LIMIT 1", [comp])
                uid = self.db.insert("units", {"code": self.new_code("U", "units", 7), "donation_id": donation_id, "component": comp, "blood_type": don["blood_type"], "volume_ml": VOLUME[comp], "made_at": don["at"],
                                               "expires_at": (made + timedelta(days=SHELF_DAYS[comp])).isoformat() + "T23:59", "status": "quarantine", "fridge_id": fridge["id"] if fridge else None, "center_id": don["center_id"], "updated_at": self.stamp()})
                self.event(uid, donation_id, "Processed", comp + " unit made, in quarantine")

    def donations(self, status: str = "", donor_id: int = 0, limit: int = 200) -> list[dict[str, Any]]:
        sql = "SELECT d.*, o.name AS donor, o.code AS donor_code, c.name AS center FROM donations d JOIN donors o ON o.id = d.donor_id LEFT JOIN centers c ON c.id = d.center_id WHERE 1 = 1"
        args: list[Any] = []
        if status:
            sql += " AND d.status = ?"; args.append(status)
        if donor_id:
            sql += " AND d.donor_id = ?"; args.append(donor_id)
        rows = self.db.rows(sql + " ORDER BY d.at DESC LIMIT ?", args + [limit])
        for r in rows:
            r["units"] = self.db.value("SELECT COUNT(*) FROM units WHERE donation_id = ?", [r["id"]])
        return rows

    def journey(self, donation_id: int) -> dict[str, Any]:
        don = self.db.row("SELECT d.*, o.name AS donor FROM donations d JOIN donors o ON o.id = d.donor_id WHERE d.id = ?", [donation_id])
        self.need(don is not None, "That donation does not exist.")
        assert don is not None
        return {"donation": don, "stage": self.journey_stage(don), "events": self.db.rows("SELECT * FROM unit_events WHERE donation_id = ? ORDER BY id", [donation_id]),
                "units": self.db.rows("SELECT * FROM units WHERE donation_id = ?", [donation_id]), "tests": self.db.rows("SELECT * FROM test_results WHERE donation_id = ?", [donation_id])}

    # ------------------------------------------------------------ tests
    def record_tests(self, donation_id: int, results: dict[str, str], staff_id: int = 0) -> dict[str, Any]:
        don = self.db.row("SELECT * FROM donations WHERE id = ?", [donation_id])
        self.need(don is not None, "That donation does not exist.")
        assert don is not None
        self.need(don["status"] == "collected", "This donation has already been tested.")
        self.need(all(t in results for t in TESTS), "Enter a result for every test: " + ", ".join(TESTS) + ".")
        bad = []
        for t in TESTS:
            r = results[t]
            self.need(r in ("negative", "reactive"), "A result is negative or reactive.")
            self.db.insert("test_results", {"donation_id": donation_id, "test": t, "result": r, "at": self.stamp(), "staff_id": staff_id or None})
            if r == "reactive":
                bad.append(t)
        who = self.staff_name(staff_id)
        if bad:                                              # R10
            self.db.run("UPDATE units SET status = 'discarded', discard_reason = ?, updated_at = ? WHERE donation_id = ?", ["Reactive: " + ", ".join(bad), self.stamp(), donation_id])
            self.db.update("donations", donation_id, {"status": "discarded", "tested_at": self.stamp()})
            self.event(None, donation_id, "Discarded", "Reactive " + ", ".join(bad), who)
            self.defer(don["donor_id"], "Reactive screening test (" + ", ".join(bad) + ")", permanent=True, source="test")
            self.notify(don["donor_id"], "Please contact the blood bank about your last donation.", "#/d/home")
            return {"cleared": False, "reactive": bad}
        self.db.run("UPDATE units SET status = 'available', updated_at = ? WHERE donation_id = ? AND status = 'quarantine'", [self.stamp(), donation_id])
        self.db.update("donations", donation_id, {"status": "cleared", "tested_at": self.stamp(), "processed_at": self.stamp()})
        self.event(None, donation_id, "Tests clear", "All five tests negative; units released to stock", who)
        self.notify(don["donor_id"], "Good news: your donation passed every test and is now in stock.", "#/d/journey")
        return {"cleared": True, "reactive": []}

    # ------------------------------------------------------------ units and stock
    def expire_sweep(self) -> int:
        """R11: units past their expiry date leave the stock."""
        now = self.now_s()
        rows = self.db.rows("SELECT id, donation_id FROM units WHERE status IN ('available','quarantine','reserved') AND expires_at < ?", [now])
        for u in rows:
            self.db.update("units", u["id"], {"status": "expired", "updated_at": self.stamp()})
            self.event(u["id"], u["donation_id"], "Expired", "Past its expiry date")
        return len(rows)

    def units(self, component: str = "", blood_type: str = "", status: str = "", center_id: int = 0, q: str = "", limit: int = 400) -> list[dict[str, Any]]:
        self.expire_sweep()
        sql = "SELECT u.*, f.name AS fridge, c.name AS center FROM units u LEFT JOIN fridges f ON f.id = u.fridge_id LEFT JOIN centers c ON c.id = u.center_id WHERE 1 = 1"
        args: list[Any] = []
        for col, v in (("u.component", component), ("u.blood_type", blood_type), ("u.status", status), ("u.center_id", center_id)):
            if v:
                sql += f" AND {col} = ?"; args.append(v)
        if q:
            sql += " AND u.code LIKE ?"; args.append(f"%{q}%")
        rows = self.db.rows(sql + " ORDER BY u.expires_at LIMIT ?", args + [limit])
        now = self.now()
        for r in rows:
            r["days_left"] = (self.parse(r["expires_at"]) - now).days
        return rows

    def stock(self) -> dict[str, Any]:
        """R16: stock per blood type and component, with target and critical levels."""
        self.expire_sweep()
        matrix: dict[str, dict[str, int]] = {t: {c: 0 for c in COMPONENTS} for t in TYPES}
        for r in self.db.rows("SELECT blood_type, component, COUNT(*) AS n FROM units WHERE status IN ('available','reserved') GROUP BY blood_type, component"):
            matrix[r["blood_type"]][r["component"]] = r["n"]
        levels = {r["blood_type"]: r for r in self.db.rows("SELECT * FROM stock_levels")}
        soon = (self.now() + timedelta(days=7)).strftime("%Y-%m-%dT%H:%M")
        out = []
        for t in TYPES:
            rbc = matrix[t]["RBC"]
            lv = levels.get(t, {"target": 20, "critical": 6})
            state = "critical" if rbc < lv["critical"] else "low" if rbc < lv["target"] * 0.6 else "ok" if rbc <= lv["target"] * 1.4 else "high"
            out.append({"blood_type": t, "rbc": rbc, "plasma": matrix[t]["PLASMA"], "platelets": matrix[t]["PLATELETS"], "target": lv["target"], "critical": lv["critical"], "state": state,
                        "quarantine": self.db.value("SELECT COUNT(*) FROM units WHERE status = 'quarantine' AND blood_type = ?", [t]),
                        "expiring": self.db.value("SELECT COUNT(*) FROM units WHERE status = 'available' AND blood_type = ? AND expires_at <= ?", [t, soon])})
        return {"types": out, "totals": {"available": self.db.value("SELECT COUNT(*) FROM units WHERE status = 'available'"), "quarantine": self.db.value("SELECT COUNT(*) FROM units WHERE status = 'quarantine'"),
                                         "reserved": self.db.value("SELECT COUNT(*) FROM units WHERE status = 'reserved'"), "expiring": sum(o["expiring"] for o in out)},
                "alerts": [o["blood_type"] for o in out if o["state"] == "critical"]}

    def discard_unit(self, unit_id: int, reason: str, actor: str = "Staff") -> None:
        u = self.db.row("SELECT * FROM units WHERE id = ?", [unit_id])
        self.need(u is not None, "That unit does not exist.")
        assert u is not None
        self.need(u["status"] in ("available", "quarantine", "reserved"), "Only units still in the bank can be discarded.")
        self.need(len(reason.strip()) >= 3, "Write the reason for discarding the unit.")
        self.db.update("units", unit_id, {"status": "discarded", "discard_reason": reason.strip(), "updated_at": self.stamp()})
        self.event(unit_id, u["donation_id"], "Discarded", reason.strip(), actor)
        self.log(actor, "Unit discarded", f"{u['code']}: {reason.strip()}")

    def receive_unit(self, unit_id: int, reason: str, actor: str = "Staff") -> None:
        """A unit that left the shelf comes back: reserved or issued units return to available, with the reason kept."""
        u = self.db.row("SELECT * FROM units WHERE id = ?", [unit_id])
        self.need(u is not None, "That unit does not exist.")
        assert u is not None
        self.need(u["status"] in ("reserved", "issued"), "Only a reserved or issued unit can be received back.")
        self.need(len(reason.strip()) >= 3, "Write the reason the unit is coming back.")
        self.need(u["expires_at"] >= self.now_s(), "Unit " + u["code"] + " has expired and cannot go back into stock.", "R11")
        self.db.update("units", unit_id, {"status": "available", "request_id": None, "updated_at": self.stamp()})
        self.event(unit_id, u["donation_id"], "Received back", reason.strip(), actor)
        self.log(actor, "Unit received", f"{u['code']}: {reason.strip()}")

    def transfer_unit(self, unit_id: int, to_center: int, actor: str = "Staff") -> None:
        u = self.db.row("SELECT * FROM units WHERE id = ?", [unit_id])
        self.need(u is not None, "That unit does not exist.")
        assert u is not None
        self.need(u["status"] == "available", "Only available units can be moved.", "R15")
        self.need(u["center_id"] != to_center, "The unit is already at that centre.")
        c = self.db.row("SELECT name FROM centers WHERE id = ?", [to_center])
        self.need(c is not None, "That centre does not exist.")
        assert c is not None
        fridge = self.db.row("SELECT id FROM fridges WHERE center_id = ? AND kind = ? LIMIT 1", [to_center, u["component"]])
        self.db.insert("transfers", {"unit_id": unit_id, "from_center": u["center_id"], "to_center": to_center, "at": self.stamp(), "status": "received", "actor": actor})
        self.db.update("units", unit_id, {"center_id": to_center, "fridge_id": fridge["id"] if fridge else None, "updated_at": self.stamp()})
        self.event(unit_id, u["donation_id"], "Transferred", "Moved to " + c["name"], actor)

    # ------------------------------------------------------------ fridges and cold chain
    def fridges(self) -> list[dict[str, Any]]:
        rows = self.db.rows("SELECT f.*, c.name AS center FROM fridges f JOIN centers c ON c.id = f.center_id ORDER BY f.center_id, f.kind")
        for f in rows:
            last = self.db.row("SELECT * FROM temperature_log WHERE fridge_id = ? ORDER BY at DESC, id DESC LIMIT 1", [f["id"]])
            f["last"] = last
            f["units"] = self.db.value("SELECT COUNT(*) FROM units WHERE fridge_id = ? AND status IN ('available','quarantine','reserved')", [f["id"]])
            f["history"] = list(reversed(self.db.rows("SELECT at, temp_c, ok FROM temperature_log WHERE fridge_id = ? ORDER BY at DESC, id DESC LIMIT 24", [f["id"]])))
        return rows

    def log_temperature(self, fridge_id: int, temp_c: float, note: str = "", at: str | None = None) -> dict[str, Any]:
        """R19: a fridge out of range for 30 minutes or more loses its units."""
        f = self.db.row("SELECT * FROM fridges WHERE id = ?", [fridge_id])
        self.need(f is not None, "That fridge does not exist.")
        assert f is not None
        when = at or self.now_s()
        ok = f["min_c"] <= temp_c <= f["max_c"]
        self.db.insert("temperature_log", {"fridge_id": fridge_id, "at": when, "temp_c": temp_c, "ok": 1 if ok else 0, "note": note})
        broken = False
        if ok:
            if f["status"] == "warning":
                self.db.update("fridges", fridge_id, {"status": "ok"})
            return {"ok": True, "broken": False}
        first_bad = when
        for r in self.db.rows("SELECT at, ok FROM temperature_log WHERE fridge_id = ? AND at <= ? ORDER BY at DESC, id DESC", [fridge_id, when]):
            if r["ok"]:
                break
            first_bad = r["at"]
        minutes = (self.parse(when) - self.parse(first_bad)).total_seconds() / 60
        if minutes >= COLD_CHAIN_MIN:
            for u in self.db.rows("SELECT id, donation_id FROM units WHERE fridge_id = ? AND status IN ('available','quarantine','reserved')", [fridge_id]):
                self.db.update("units", u["id"], {"status": "discarded", "discard_reason": "Cold chain break", "updated_at": self.stamp()})
                self.event(u["id"], u["donation_id"], "Discarded", "Cold chain break in " + f["name"])
            self.db.update("fridges", fridge_id, {"status": "alarm"})
            self.log("System", "Cold chain break", f["name"])
            broken = True
        else:
            self.db.update("fridges", fridge_id, {"status": "warning"})
        return {"ok": False, "broken": broken, "minutes": int(minutes)}

    def reset_fridge(self, fridge_id: int) -> None:
        self.db.update("fridges", fridge_id, {"status": "ok"})
        self.log("Staff", "Fridge reset", str(fridge_id))

    def center_list(self) -> list[dict[str, Any]]:
        return self.db.rows("SELECT * FROM centers ORDER BY name")

    def tests_pending(self) -> list[dict[str, Any]]:
        return self.donations("collected")
