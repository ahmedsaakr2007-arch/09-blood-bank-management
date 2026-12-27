"""RedDropHub: the one object the UI tier talks to. Adds dashboards, drives, campaigns and reports to donors, stock and requests."""

from __future__ import annotations

from datetime import timedelta
from typing import Any

from logic.core import TYPES
from logic.requests import Requests


class RedDropHub(Requests):
    # ------------------------------------------------------------ sessions and lookups
    def who(self, q: str = "") -> dict[str, Any]:
        if q:
            like = f"%{q.strip()}%"
            donors = self.db.rows("SELECT id, name, code, blood_type FROM donors WHERE name LIKE ? OR code LIKE ? ORDER BY name LIMIT 50", [like, like])
        else:
            donors = self.db.rows("SELECT id, name, code, blood_type FROM donors ORDER BY id LIMIT 50")
        return {"staff": self.db.rows("SELECT s.id, s.name, s.role, c.name AS center FROM staff s LEFT JOIN centers c ON c.id = s.center_id WHERE s.active = 1 ORDER BY s.id"), "donors": donors,
                "hospitals": self.db.rows("SELECT id, name, city FROM hospitals ORDER BY id")}

    def lookups(self) -> dict[str, Any]:
        return {"centers": self.center_list(), "types": TYPES, "hospitals": self.db.rows("SELECT * FROM hospitals ORDER BY name"), "drives": self.drives("upcoming"), "tests": ["HIV", "HBV", "HCV", "Syphilis", "Malaria"]}

    def search(self, q: str) -> dict[str, Any]:
        q = q.strip()
        if len(q) < 2:
            return {"donors": [], "units": [], "requests": []}
        return {"donors": self.donors(q=q)[:8], "units": self.units(q=q, limit=8), "requests": self.db.rows("SELECT r.id, r.code, r.component, r.status, h.name AS hospital FROM requests r JOIN hospitals h ON h.id = r.hospital_id WHERE r.code LIKE ? OR r.patient_ref LIKE ? LIMIT 6", [f"%{q}%", f"%{q}%"])}

    def notifications(self, donor_id: int) -> list[dict[str, Any]]:
        return self.db.rows("SELECT * FROM notifications WHERE donor_id = ? ORDER BY at DESC, id DESC LIMIT 30", [donor_id])

    def mark_seen(self, donor_id: int) -> None:
        self.db.run("UPDATE notifications SET seen = 1 WHERE donor_id = ?", [donor_id])

    # ------------------------------------------------------------ donor home
    def donor_home(self, donor_id: int) -> dict[str, Any]:
        p = self.donor_profile(donor_id)
        d = p["donor"]
        st = self.stock()
        needs = [t for t in st["types"] if t["state"] in ("critical", "low")]
        upcoming = self.db.rows("SELECT a.*, c.name AS center, c.address, dr.name AS drive FROM appointments a LEFT JOIN centers c ON c.id = a.center_id LEFT JOIN drives dr ON dr.id = a.drive_id WHERE a.donor_id = ? AND a.status = 'booked' AND a.day >= ? ORDER BY a.day, a.slot", [donor_id, self.today()])
        rank = self.db.value("SELECT COUNT(*) FROM donors WHERE points > ?", [d["points"]]) + 1
        return {"profile": p, "needs": needs, "your_need": next((t for t in st["types"] if t["blood_type"] == d["blood_type"]), None), "upcoming": upcoming, "drives": self.drives("upcoming")[:4],
                "campaigns": self.campaigns(True), "notifications": self.notifications(donor_id)[:6], "rank": rank, "donors_total": self.db.value("SELECT COUNT(*) FROM donors")}

    # ------------------------------------------------------------ drives and campaigns
    def drives(self, when: str = "") -> list[dict[str, Any]]:
        sql = "SELECT * FROM drives"
        args: list[Any] = []
        if when == "upcoming":
            sql += " WHERE day >= ? AND status != 'cancelled'"; args.append(self.today())
        rows = self.db.rows(sql + " ORDER BY day, start_hour", args)
        for r in rows:
            r["booked"] = self.db.value("SELECT COUNT(*) FROM appointments WHERE drive_id = ? AND status != 'cancelled'", [r["id"]])
            r["collected"] = self.db.value("SELECT COUNT(*) FROM donations WHERE drive_id = ?", [r["id"]])
            r["capacity"] = r["beds"] * (r["end_hour"] - r["start_hour"]) * 2
        return rows

    def save_drive(self, b: dict[str, Any], drive_id: int | None = None) -> int:
        self.need(len(str(b.get("name", "")).strip()) >= 3, "Name the blood drive.")
        self.parse_day(b.get("day", ""))
        sh, eh = int(b.get("start_hour") or 0), int(b.get("end_hour") or 0)
        self.need(0 <= sh < eh <= 24, "The drive must end after it starts.")
        beds = int(b.get("beds") or 0)
        self.need(1 <= beds <= 30, "Beds must be between 1 and 30.")
        vals = {"name": b["name"].strip(), "host": str(b.get("host", "")), "city": str(b.get("city", "")), "address": str(b.get("address", "")), "day": b["day"], "start_hour": sh, "end_hour": eh, "beds": beds, "goal": int(b.get("goal") or 40), "center_id": int(b.get("center_id") or 0) or None}
        if drive_id:
            self.db.update("drives", drive_id, vals)
            return drive_id
        vals["status"] = "scheduled"
        new_id = self.db.insert("drives", vals)
        self.log("Staff", "Drive created", vals["name"])
        return new_id

    def cancel_drive(self, drive_id: int) -> None:
        self.db.update("drives", drive_id, {"status": "cancelled"})
        for a in self.db.rows("SELECT * FROM appointments WHERE drive_id = ? AND status = 'booked'", [drive_id]):
            self.db.update("appointments", a["id"], {"status": "cancelled"})
            self.notify(a["donor_id"], "The blood drive on " + a["day"] + " was cancelled. Please book another time.", "#/d/book")

    def campaigns(self, active_only: bool = False) -> list[dict[str, Any]]:
        return self.db.rows("SELECT * FROM campaigns" + (" WHERE active = 1" if active_only else "") + " ORDER BY posted_at DESC")

    def post_campaign(self, title: str, body: str, blood_type: str = "") -> int:
        self.need(len(title.strip()) >= 3 and len(body.strip()) >= 5, "Write a title and a message.")
        cid = self.db.insert("campaigns", {"title": title.strip(), "body": body.strip(), "blood_type": blood_type or None, "posted_at": self.stamp(), "active": 1})
        n = 0
        for d in self.db.rows("SELECT id, blood_type FROM donors WHERE permanent_deferral = 0"):
            if not blood_type or d["blood_type"] == blood_type:
                self.notify(d["id"], title.strip(), "#/d/home")
                n += 1
        self.log("Staff", "Campaign sent", f"{title.strip()} to {n} donors")
        return cid

    def hospitals(self) -> list[dict[str, Any]]:
        rows = self.db.rows("SELECT * FROM hospitals ORDER BY name")
        for h in rows:
            h["open_requests"] = self.db.value("SELECT COUNT(*) FROM requests WHERE hospital_id = ? AND status IN ('pending','approved','issued')", [h["id"]])
            h["units_received"] = self.db.value("SELECT COUNT(*) FROM units u JOIN requests r ON r.id = u.request_id WHERE r.hospital_id = ? AND u.status IN ('issued','delivered')", [h["id"]])
        return rows

    def activity(self) -> list[dict[str, Any]]:
        return self.db.rows("SELECT * FROM activity_log ORDER BY id DESC LIMIT 200")

    def staff(self) -> list[dict[str, Any]]:
        return self.db.rows("SELECT s.*, c.name AS center FROM staff s LEFT JOIN centers c ON c.id = s.center_id ORDER BY s.id")

    # ------------------------------------------------------------ staff dashboard
    def public_rules(self) -> dict[str, Any]:
        """The rules the public page is allowed to quote, straight from the engine."""
        from logic.core import INTERVAL_DAYS, MAX_AGE, MIN_AGE, MIN_WEIGHT
        from logic.donors import QUESTIONS
        return {"min_age": MIN_AGE, "max_age": MAX_AGE, "min_weight": MIN_WEIGHT,
                "intervals": INTERVAL_DAYS,
                "questions": [{"text": t, "days": d} for t, d in QUESTIONS.values() if d and d > 0]}

    def dashboard(self) -> dict[str, Any]:
        st = self.stock()
        today = self.today()
        days = [(self.today_date() - timedelta(days=i)).isoformat() for i in range(13, -1, -1)]
        counts = {r["day"]: r["n"] for r in self.db.rows("SELECT substr(at, 1, 10) AS day, COUNT(*) AS n FROM donations WHERE at >= ? GROUP BY day", [days[0]])}
        by_type = self.db.rows("SELECT blood_type, COUNT(*) AS n FROM donors GROUP BY blood_type ORDER BY n DESC")
        return {"stock": st, "today": {"appointments": self.db.value("SELECT COUNT(*) FROM appointments WHERE day = ? AND status != 'cancelled'", [today]), "checked_in": self.db.value("SELECT COUNT(*) FROM appointments WHERE day = ? AND status = 'checked_in'", [today]),
                                        "donated": self.db.value("SELECT COUNT(*) FROM donations WHERE substr(at, 1, 10) = ?", [today]), "deferred": self.db.value("SELECT COUNT(*) FROM appointments WHERE day = ? AND status = 'deferred'", [today]),
                                        "waiting": self.db.value("SELECT COUNT(*) FROM appointments WHERE day = ? AND status IN ('booked','checked_in')", [today])},
                "pending_tests": self.db.value("SELECT COUNT(*) FROM donations WHERE status = 'collected'"), "pending_requests": self.db.value("SELECT COUNT(*) FROM requests WHERE status = 'pending'"),
                "emergency": self.db.rows("SELECT r.*, h.name AS hospital FROM requests r JOIN hospitals h ON h.id = r.hospital_id WHERE r.status IN ('pending','approved') AND r.urgency = 'emergency' ORDER BY r.requested_at"),
                "donations_14d": [{"day": d, "n": counts.get(d, 0)} for d in days], "donors_by_type": by_type, "drives": self.drives("upcoming")[:4],
                "fridge_alerts": [f for f in self.fridges() if f["status"] != "ok"], "donors_total": self.db.value("SELECT COUNT(*) FROM donors"), "eligible_now": len([d for d in self.donors() if d["eligible"]]), "eligible_whole": len([d for d in self.donors() if d.get("eligible_whole")]),
                "recent_requests": self.requests()[:6]}

    def reports(self, start: str, end: str) -> dict[str, Any]:
        self.parse_day(start); self.parse_day(end)
        a, b = start, end + "T23:59"
        total = self.db.value("SELECT COUNT(*) FROM donations WHERE at BETWEEN ? AND ?", [a, b])
        units = {r["status"]: r["n"] for r in self.db.rows("SELECT status, COUNT(*) AS n FROM units WHERE made_at BETWEEN ? AND ? GROUP BY status", [a, b])}
        made = sum(units.values()) or 1
        screens = self.db.value("SELECT COUNT(*) FROM screenings WHERE at BETWEEN ? AND ?", [a, b]) or 1
        return {"start": start, "end": end, "totals": {"donations": total, "liters": round(self.db.value("SELECT SUM(volume_ml) FROM donations WHERE at BETWEEN ? AND ?", [a, b]) / 1000, 1), "new_donors": self.db.value("SELECT COUNT(*) FROM donors WHERE joined BETWEEN ? AND ?", [start, end]),
                                                       "deferral_rate": round(100 * self.db.value("SELECT COUNT(*) FROM screenings WHERE passed = 0 AND at BETWEEN ? AND ?", [a, b]) / screens, 1), "wastage": round(100 * (units.get("expired", 0) + units.get("discarded", 0)) / made, 1),
                                                       "requests": self.db.value("SELECT COUNT(*) FROM requests WHERE requested_at BETWEEN ? AND ?", [a, b])},
                "daily": self.db.rows("SELECT substr(at, 1, 10) AS day, COUNT(*) AS n FROM donations WHERE at BETWEEN ? AND ? GROUP BY day ORDER BY day", [a, b]),
                "by_center": self.db.rows("SELECT COALESCE(c.name, 'Mobile drive') AS name, COUNT(*) AS n FROM donations d LEFT JOIN centers c ON c.id = d.center_id WHERE d.at BETWEEN ? AND ? GROUP BY name ORDER BY n DESC", [a, b]),
                "by_type": self.db.rows("SELECT blood_type AS name, COUNT(*) AS n FROM donations WHERE at BETWEEN ? AND ? GROUP BY blood_type ORDER BY n DESC", [a, b]),
                "by_kind": self.db.rows("SELECT kind AS name, COUNT(*) AS n FROM donations WHERE at BETWEEN ? AND ? GROUP BY kind", [a, b]),
                "deferrals": self.db.rows("SELECT reason AS name, COUNT(*) AS n FROM deferrals WHERE at BETWEEN ? AND ? GROUP BY reason ORDER BY n DESC LIMIT 8", [a, b]),
                "units": [{"name": k, "n": v} for k, v in sorted(units.items())],
                "hospitals": self.db.rows("SELECT h.name, COUNT(*) AS requests, SUM(r.units_needed) AS units FROM requests r JOIN hospitals h ON h.id = r.hospital_id WHERE r.requested_at BETWEEN ? AND ? GROUP BY h.name ORDER BY units DESC", [a, b]),
                "top_donors": self.db.rows("SELECT d.name, d.code, d.blood_type, COUNT(*) AS n FROM donations o JOIN donors d ON d.id = o.donor_id WHERE o.at BETWEEN ? AND ? GROUP BY d.id ORDER BY n DESC, d.name LIMIT 8", [a, b])}

    def get_settings(self) -> dict[str, Any]:
        return {"bank": self.db.value("SELECT value FROM settings WHERE key = 'bank'", [], "RedDrop Blood Bank"), "levels": self.db.rows("SELECT * FROM stock_levels ORDER BY blood_type"),
                "rules": {"min_age": 17, "max_age": 65, "min_weight": 50, "whole_days": 56, "platelet_days": 7, "plasma_days": 28, "hb_f": 12.5, "hb_m": 13.0, "shelf": {"RBC": 42, "PLASMA": 365, "PLATELETS": 5}, "cold_chain_min": 30}}

    def set_level(self, blood_type: str, target: int, critical: int) -> None:
        self.need(blood_type in TYPES, "Unknown blood type.")
        self.need(0 <= critical < target <= 500, "The critical level must be below the target.")
        self.db.run("INSERT OR REPLACE INTO stock_levels (blood_type, target, critical) VALUES (?, ?, ?)", [blood_type, target, critical])
