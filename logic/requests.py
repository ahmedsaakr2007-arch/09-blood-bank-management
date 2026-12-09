"""Hospital requests: matching with FEFO, crossmatch, issue and delivery."""

from __future__ import annotations

from typing import Any

from logic.core import COMPONENTS, TYPES, unit_ok
from logic.inventory import Inventory

URGENCY = ["routine", "urgent", "emergency"]


class Requests(Inventory):
    def new_request(self, hospital_id: int, patient_ref: str, patient_type: str, component: str, units_needed: int, urgency: str = "routine", needed_by: str = "", note: str = "", requested_by: str = "") -> int:
        h = self.db.row("SELECT * FROM hospitals WHERE id = ?", [hospital_id])
        self.need(h is not None, "Choose a hospital.")
        self.need(len(patient_ref.strip()) >= 2, "Enter the patient reference (a code, never a name).")
        self.need(patient_type in TYPES, "Choose the patient's blood type.")
        self.need(component in COMPONENTS, "Choose red cells, plasma or platelets.")
        self.need(1 <= int(units_needed) <= 20, "Ask for 1 to 20 units.")
        self.need(urgency in URGENCY, "Choose routine, urgent or emergency.")
        rid = self.db.insert("requests", {"code": self.new_code("RQ", "requests", 5), "hospital_id": hospital_id, "patient_ref": patient_ref.strip(), "patient_type": patient_type, "component": component, "units_needed": int(units_needed),
                                          "urgency": urgency, "status": "pending", "requested_at": self.stamp(), "needed_by": needed_by or None, "note": note, "requested_by": requested_by or (h["contact"] if h else "")})
        self.log(h["name"] if h else "Hospital", "Blood requested", f"{units_needed} x {component} for {patient_type}")
        return rid

    def request_row(self, request_id: int) -> dict[str, Any]:
        r = self.db.row("SELECT r.*, h.name AS hospital, h.city, h.distance_km FROM requests r JOIN hospitals h ON h.id = r.hospital_id WHERE r.id = ?", [request_id])
        self.need(r is not None, "That request does not exist.")
        assert r is not None
        return r

    def requests(self, status: str = "", hospital_id: int = 0) -> list[dict[str, Any]]:
        sql = "SELECT r.*, h.name AS hospital, h.city FROM requests r JOIN hospitals h ON h.id = r.hospital_id WHERE 1 = 1"
        args: list[Any] = []
        if status:
            sql += " AND r.status = ?"; args.append(status)
        if hospital_id:
            sql += " AND r.hospital_id = ?"; args.append(hospital_id)
        rows = self.db.rows(sql + " ORDER BY CASE r.urgency WHEN 'emergency' THEN 0 WHEN 'urgent' THEN 1 ELSE 2 END, r.requested_at DESC", args)
        for r in rows:
            r["reserved"] = self.db.value("SELECT COUNT(*) FROM units WHERE request_id = ?", [r["id"]])
        return rows

    def candidates(self, request_id: int) -> list[dict[str, Any]]:
        """R11-R15: released, in-date, compatible units. R13: the unit that expires first comes first, an exact type match breaks ties."""
        r = self.request_row(request_id)
        self.expire_sweep()
        rows = self.db.rows("SELECT u.*, f.name AS fridge FROM units u LEFT JOIN fridges f ON f.id = u.fridge_id WHERE u.status = 'available' AND u.component = ? AND u.expires_at >= ?", [r["component"], self.now_s()])
        ok = [u for u in rows if unit_ok(r["component"], u["blood_type"], r["patient_type"])]
        ok.sort(key=lambda u: (u["expires_at"], u["blood_type"] != r["patient_type"]))
        for u in ok:
            u["exact"] = u["blood_type"] == r["patient_type"]
        return ok

    def approve(self, request_id: int, staff_id: int = 0, partial: bool = False) -> dict[str, Any]:
        r = self.request_row(request_id)
        self.need(r["status"] == "pending", "Only pending requests can be approved.", "R18")
        have = self.db.value("SELECT COUNT(*) FROM units WHERE request_id = ?", [request_id])
        need = r["units_needed"] - have
        cands = self.candidates(request_id)
        self.need(len(cands) >= need or partial, f"Not enough compatible units: {need} needed, {len(cands)} in stock.", "R15")
        self.need(bool(cands), "No compatible unit is in stock right now.", "R15")
        take = cands[:need]
        for u in take:
            self.db.update("units", u["id"], {"status": "reserved", "request_id": request_id, "updated_at": self.stamp()})
            self.event(u["id"], u["donation_id"], "Reserved", "Reserved for " + r["code"], self.staff_name(staff_id))
        self.db.update("requests", request_id, {"status": "approved", "decided_at": self.stamp()})
        self.log(self.staff_name(staff_id), "Request approved", f"{r['code']} {len(take)}/{r['units_needed']} units")
        return {"reserved": len(take), "short": max(0, need - len(take))}

    def crossmatch(self, request_id: int, staff_id: int = 0) -> dict[str, Any]:
        """R17: every reserved red cell unit gets a crossmatch record against the patient."""
        r = self.request_row(request_id)
        self.need(r["status"] == "approved", "Approve the request first.", "R18")
        done, bad = 0, 0
        for u in self.db.rows("SELECT * FROM units WHERE request_id = ? AND status = 'reserved'", [request_id]):
            ok = unit_ok(u["component"], u["blood_type"], r["patient_type"])
            if self.db.value("SELECT 1 FROM crossmatches WHERE request_id = ? AND unit_id = ?", [request_id, u["id"]], 0):
                continue
            self.db.insert("crossmatches", {"request_id": request_id, "unit_id": u["id"], "at": self.stamp(), "result": "compatible" if ok else "incompatible", "staff_id": staff_id or None})
            done += 1
            if not ok:
                bad += 1
                self.db.update("units", u["id"], {"status": "available", "request_id": None, "updated_at": self.stamp()})
        return {"matched": done, "incompatible": bad}

    def issue(self, request_id: int, staff_id: int = 0, reason: str = "") -> None:
        r = self.request_row(request_id)
        self.need(r["status"] == "approved", "Only approved requests can be issued.", "R18")
        units = self.db.rows("SELECT * FROM units WHERE request_id = ? AND status = 'reserved'", [request_id])
        self.need(bool(units), "No units are reserved for this request.")
        if r["component"] == "RBC":
            for u in units:
                ok = self.db.value("SELECT 1 FROM crossmatches WHERE request_id = ? AND unit_id = ? AND result = 'compatible'", [request_id, u["id"]], 0)
                self.need(bool(ok), "Crossmatch every red cell unit before issuing (" + u["code"] + ").", "R17")
        for u in units:
            self.need(u["expires_at"] >= self.now_s(), "Unit " + u["code"] + " has expired.", "R11")
        self.need(bool(reason and reason.strip()), "Give a reason for issuing these units.")
        for u in units:
            self.db.update("units", u["id"], {"status": "issued", "updated_at": self.stamp()})
            self.event(u["id"], u["donation_id"], "Issued", "Sent to " + r["hospital"] + (" (" + reason.strip() + ")" if reason.strip() else ""), self.staff_name(staff_id))
        self.db.update("requests", request_id, {"status": "issued"})
        self.log(self.staff_name(staff_id), "Units issued", f"{r['code']} to {r['hospital']}" + (": " + reason.strip() if reason.strip() else ""))

    def deliver(self, request_id: int) -> None:
        r = self.request_row(request_id)
        self.need(r["status"] == "issued", "Only issued requests can be delivered.", "R18")
        for u in self.db.rows("SELECT * FROM units WHERE request_id = ? AND status = 'issued'", [request_id]):
            self.db.update("units", u["id"], {"status": "delivered", "updated_at": self.stamp()})
            self.event(u["id"], u["donation_id"], "Delivered", "Arrived at " + r["hospital"])
            don = self.db.row("SELECT donor_id FROM donations WHERE id = ?", [u["donation_id"]])
            if don:
                self.notify(don["donor_id"], "Your blood has reached " + r["hospital"] + " and will help a patient.", "#/d/journey")
        self.db.update("requests", request_id, {"status": "delivered", "delivered_at": self.stamp()})

    def cancel_request(self, request_id: int, reject: bool = False) -> None:
        r = self.request_row(request_id)
        self.need(r["status"] in ("pending", "approved"), "Only open requests can be cancelled.", "R18")
        self.db.run("UPDATE units SET status = 'available', request_id = NULL, updated_at = ? WHERE request_id = ? AND status = 'reserved'", [self.stamp(), request_id])
        self.db.update("requests", request_id, {"status": "rejected" if reject else "cancelled", "decided_at": self.stamp()})
