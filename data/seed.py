"""Demo data: 3 centres, 320 donors, 150 days of donations, tests, stock, hospital requests, fridges and drives.

    python data/seed.py [path/to/reddrop.db]
"""

from __future__ import annotations

import os
import random
import sys
from datetime import datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from data.database import Database  # noqa: E402
from logic.core import FRIDGE_RANGE, TESTS  # noqa: E402
from logic.exceptions import ValidationError  # noqa: E402
from logic.hub import RedDropHub  # noqa: E402

MALE = ["Ahmed", "Mohamed", "Mahmoud", "Omar", "Youssef", "Karim", "Hassan", "Ali", "Tarek", "Khaled",
        "Mostafa", "Amr", "Sherif", "Hossam", "Walid", "Ibrahim", "Adel", "Ayman", "Bassem", "Ehab",
        "Fady", "Gamal", "Hazem", "Ismail", "Kamal", "Marwan", "Nabil", "Osama", "Rami", "Sameh",
        "Tamer", "Wael", "Yasser", "Ziad", "Ashraf", "Magdy", "Hany", "Salah", "Emad", "Louay"]
FEMALE_NAMES = ["Nour", "Salma", "Mariam", "Nadia", "Layla", "Hana", "Farah", "Dina", "Rana", "Yara",
                "Aya", "Jana", "Reem", "Lina", "Mai", "Sara", "Heba", "Noha", "Rania", "Mona",
                "Dalia", "Ghada", "Iman", "Nada", "Shereen", "Yasmin", "Amira", "Basma", "Doaa", "Eman",
                "Hanan", "Hoda", "Lubna", "Manal", "Nesma", "Ola", "Passant", "Rasha", "Shaimaa", "Soha"]
FIRST = MALE + FEMALE_NAMES
FEMALE = set(FEMALE_NAMES)
LAST = ["Hassan", "Ibrahim", "Mansour", "Adel", "Fathy", "Nabil", "Gaber", "Saeed", "Morsy", "Ashraf",
        "Lotfy", "Farouk", "Samir", "Younes", "Ramadan", "Aziz", "Mahmoud", "Hegazy", "Tawfik", "Sobhy",
        "Wahba", "Anwar", "Shawky", "Fouad", "Kamel", "Selim", "Rizk", "Zaki", "Habib", "Emad",
        "Abaza", "Badawy", "El-Sayed", "Ghanem", "Hamdy", "Kandil", "Labib", "Maher", "Nassar", "Osman",
        "Ragab", "Sabry", "Thabet", "Zeidan", "Barakat", "Darwish", "Fahmy", "Gad", "Hegab", "Sorour"]
TYPE_WEIGHTS = [("O+", 37), ("A+", 28), ("B+", 18), ("AB+", 6), ("O-", 4), ("A-", 3), ("B-", 3), ("AB-", 1)]
CENTERS = [("Cairo Central Blood Bank", "Cairo", "12 Qasr El Aini St, Cairo", "000 1000 0001", 8, 17, 6, 30.0444, 31.2357), ("Alexandria Donation Center", "Alexandria", "45 Corniche Rd, Alexandria", "000 1000 0002", 9, 18, 4, 31.2001, 29.9187), ("Giza Community Center", "Giza", "8 Pyramids Rd, Giza", "000 1000 0003", 9, 16, 3, 30.0131, 31.2089)]
HOSPITALS = [("Nile General Hospital", "Cairo", "Dr. Samia Fouad", 6, "teaching"), ("Alexandria University Hospital", "Alexandria", "Dr. Hany Rizk", 220, "teaching"), ("Giza Children's Hospital", "Giza", "Dr. Mona Selim", 14, "children"), ("Delta Trauma Center", "Tanta", "Dr. Amr Wahba", 95, "trauma"), ("Heliopolis Cancer Institute", "Cairo", "Dr. Layla Anwar", 18, "oncology"), ("Suez Canal Hospital", "Ismailia", "Dr. Karim Emad", 130, "general")]
STAFF = [("Dr. Nadia Hassan", "Medical director", 1), ("Omar Khaled", "Lab technician", 1), ("Salma Ibrahim", "Phlebotomist", 1), ("Tamer Gaber", "Nurse", 1), ("Hana Saeed", "Lab technician", 2), ("Youssef Adel", "Phlebotomist", 2), ("Mariam Fathy", "Nurse", 3), ("Karim Nabil", "Inventory manager", 1)]
LEVELS = {"O+": (40, 12), "O-": (14, 5), "A+": (30, 9), "A-": (8, 3), "B+": (20, 6), "B-": (6, 2), "AB+": (8, 3), "AB-": (4, 1)}



SKIPPED: list[str] = []


def skip(step: str, exc: Exception) -> None:
    """A demo step the business rules refused is fine to skip. Anything else is a bug, so re-raise it."""
    if not isinstance(exc, ValidationError):
        raise exc
    SKIPPED.append(step + ": " + str(exc))


def report_skips() -> None:
    if SKIPPED:
        print("seed: " + str(len(SKIPPED)) + " demo step(s) skipped by the business rules")
        for line in SKIPPED[:5]:
            print("  - " + line)

def seed(path: str) -> None:
    if os.path.exists(path):
        os.remove(path)
    db = Database(path)
    db.init_schema()
    conn = db.connect()
    conn.execute("PRAGMA synchronous = OFF")
    conn.execute("PRAGMA journal_mode = MEMORY")
    hub = RedDropHub(db)
    rnd = random.Random(9)
    real_now = datetime.now().replace(second=0, microsecond=0)
    db.insert("settings", {"key": "bank", "value": "RedDrop Blood Bank"})
    for t, (tg, cr) in LEVELS.items():
        db.insert("stock_levels", {"blood_type": t, "target": tg, "critical": cr})
    for n, city, addr, ph, o, c, beds, la, lo in CENTERS:
        db.insert("centers", {"name": n, "city": city, "address": addr, "phone": ph, "open_hour": o, "close_hour": c, "beds": beds, "lat": la, "lon": lo})
    for n, role, cid in STAFF:
        db.insert("staff", {"name": n, "role": role, "email": n.lower().replace("dr. ", "").replace(" ", ".") + "@reddrop.example", "center_id": cid})
    for cid in (1, 2, 3):
        for kind, (lo, hi) in FRIDGE_RANGE.items():
            nm = {"RBC": "Red cell fridge", "PLASMA": "Plasma freezer", "PLATELETS": "Platelet agitator"}[kind]
            db.insert("fridges", {"name": f"{nm} {cid}", "center_id": cid, "kind": kind, "min_c": lo, "max_c": hi, "capacity": 120, "status": "ok"})
    for n, city, contact, km, tier in HOSPITALS:
        db.insert("hospitals", {"name": n, "city": city, "contact": contact, "phone": "000 " + str(rnd.randint(1000, 9999)) + " " + str(rnd.randint(1000, 9999)), "tier": tier, "distance_km": km})
    # donors
    types = [t for t, w in TYPE_WEIGHTS for _ in range(w)]
    used: set[str] = set()
    donors: list[int] = []
    for i in range(320):
        while True:
            nm = rnd.choice(FIRST) + " " + rnd.choice(LAST)
            if nm not in used:
                used.add(nm)
                break
        sex = "F" if nm.split()[0] in FEMALE else "M"
        age = rnd.randint(18, 60)
        birth = (real_now - timedelta(days=age * 365 + rnd.randint(0, 360))).strftime("%Y-%m-%d")
        weight = round(rnd.uniform(52, 66) if sex == "F" else rnd.uniform(62, 98), 1)
        joined = (real_now - timedelta(days=rnd.randint(30, 700))).strftime("%Y-%m-%d")
        donors.append(db.insert("donors", {"code": hub.new_code("D", "donors", 5), "name": nm, "email": nm.lower().replace(" ", ".") + "@mail.example", "phone": "000" + str(rnd.randint(10000000, 99999999)), "birth_date": birth[:10], "sex": sex, "weight_kg": weight,
                                           "blood_type": rnd.choice(types), "city": rnd.choice(["Cairo", "Cairo", "Giza", "Alexandria"]), "joined": joined, "pin": "1234"}))
    # make donor 1 a regular O+ donor with a nice history, donor 2 a rare O- donor
    db.update("donors", 1, {"name": "Ahmed Sakr", "email": "ahmed.sakr@mail.example", "blood_type": "O+", "sex": "M", "weight_kg": 78.0, "birth_date": "2000-04-11"})
    db.update("donors", 2, {"blood_type": "O-"})
    # day by day simulation: donations, tests, requests
    days = 150
    don_target = {1: 12, 2: 8}
    last_don: dict[int, datetime] = {}
    cdays = {1: [], 2: [], 3: []}
    for back in range(days, -1, -1):
        day = (real_now - timedelta(days=back)).replace(hour=8, minute=0)
        hub.fixed_now = day
        # tests for yesterday's donations
        for d in db.rows("SELECT id FROM donations WHERE status = 'collected' AND at < ?", [day.strftime("%Y-%m-%dT00:00")]):
            bad = {t: "negative" for t in TESTS}
            if rnd.random() < 0.012:
                bad[rnd.choice(TESTS)] = "reactive"
            hub.fixed_now = day.replace(hour=11)
            hub.record_tests(d["id"], bad, rnd.choice([2, 5]))
        hub.fixed_now = day
        if day.weekday() == 4 and rnd.random() < 0.6:
            continue
        n = rnd.randint(4, 9) if back > 2 else rnd.randint(4, 6)
        for _ in range(n):
            did = rnd.choice(donors)
            if did in don_target and back > 7:
                pass
            lastd = last_don.get(did)
            if lastd and (day - lastd).days < 57:
                continue
            at = day.replace(hour=rnd.randint(8, 15), minute=rnd.choice([0, 30]))
            hub.fixed_now = at
            d = hub.donor(did)
            cid = rnd.choice([1, 1, 1, 2, 3])
            kind = rnd.choices(["whole", "platelets", "plasma"], [88, 7, 5])[0]
            slot = at.strftime("%H:%M")
            a = db.insert("appointments", {"code": hub.new_code("A", "appointments", 5), "donor_id": did, "center_id": cid, "day": at.strftime("%Y-%m-%d"), "slot": slot, "kind": kind, "status": "completed", "rapid_pass": rnd.randint(0, 1), "created_at": at.strftime("%Y-%m-%dT%H:%M:%S")})
            hb = round(rnd.uniform(13.2, 16.0) if d["sex"] == "M" else rnd.uniform(12.6, 14.8), 1)
            ok = rnd.random() > 0.07
            if not ok:
                hb = round(rnd.uniform(10.8, 12.3), 1)
                db.update("appointments", a, {"status": "deferred", "note": "Low hemoglobin"})
            db.insert("screenings", {"donor_id": did, "appointment_id": a, "at": at.strftime("%Y-%m-%dT%H:%M:%S"), "hemoglobin": hb, "systolic": rnd.randint(105, 138), "diastolic": rnd.randint(64, 88), "pulse": rnd.randint(58, 90), "temp_c": round(rnd.uniform(36.2, 37.0), 1),
                                      "weight_kg": d["weight_kg"], "passed": 1 if ok else 0, "reason": "" if ok else f"Hemoglobin {hb} g/dL is below {12.5 if d['sex'] == 'F' else 13.0}", "staff_id": rnd.choice([3, 4, 6, 7])})
            if not ok:
                db.insert("deferrals", {"donor_id": did, "at": at.strftime("%Y-%m-%dT%H:%M:%S"), "reason": "Low hemoglobin", "until": (at + timedelta(days=90)).strftime("%Y-%m-%d"), "permanent": 0, "source": "screening"})
                if back < 60:
                    db.update("donors", did, {"deferred_until": (at + timedelta(days=90)).strftime("%Y-%m-%d"), "deferral_reason": "Low hemoglobin"})
                continue
            vol = rnd.choice([450, 450, 450, 470, 500]) if kind == "whole" else 300
            don = db.insert("donations", {"code": hub.new_code("BAG", "donations", 6), "donor_id": did, "appointment_id": a, "center_id": cid, "at": at.strftime(FMTT), "kind": kind, "volume_ml": vol, "blood_type": d["blood_type"], "status": "collected",
                                          "reaction": "", "staff_id": rnd.choice([3, 4, 6, 7])})
            db.update("donors", did, {"donations_count": d["donations_count"] + 1, "last_donation": at.strftime("%Y-%m-%d"), "last_kind": kind, "points": d["points"] + 10})
            hub.event(None, don, "Collected", f"{vol} ml, {kind}")
            hub.make_units(don)
            hub.award_badges(did)
            last_don[did] = at
        # hospital demand
        hub.fixed_now = day.replace(hour=14)
        for _ in range(rnd.randint(0, 3) if back > 0 else 0):
            comp = rnd.choices(["RBC", "PLASMA", "PLATELETS"], [70, 18, 12])[0]
            pt = rnd.choices([t for t, w in TYPE_WEIGHTS], [w for t, w in TYPE_WEIGHTS])[0]
            hid = rnd.randint(1, len(HOSPITALS))
            rid = hub.new_request(hid, "PT-" + str(rnd.randint(10000, 99999)), pt, comp, rnd.randint(1, 3), rnd.choices(["routine", "urgent", "emergency"], [70, 22, 8])[0], "", "", HOSPITALS[hid - 1][2])
            try:
                hub.approve(rid, 8, partial=True)
                if comp == "RBC":
                    hub.crossmatch(rid, 2)
                hub.issue(rid, 8, "Released to " + HOSPITALS[hid - 1][0])
                if back > 1:
                    hub.deliver(rid)
            except Exception as exc:
                skip("request " + str(rid), exc)
                hub.cancel_request(rid, reject=True)
    hub.fixed_now = None
    report_skips()
    # some donor-visible history for donor 1: make sure at least 4 donations
    # fridge temperature log (last 24 hours) with one warning
    now = hub.now()
    for f in db.rows("SELECT * FROM fridges"):
        mid = (f["min_c"] + f["max_c"]) / 2
        for k in range(24, -1, -1):
            t = (now - timedelta(hours=k)).strftime("%Y-%m-%dT%H:%M")
            temp = round(mid + rnd.uniform(-0.6, 0.6), 1) if f["kind"] != "PLASMA" else round(mid + rnd.uniform(-3, 3), 1)
            db.insert("temperature_log", {"fridge_id": f["id"], "at": t, "temp_c": temp, "ok": 1})
    db.insert("temperature_log", {"fridge_id": 3, "at": now.strftime("%Y-%m-%dT%H:%M"), "temp_c": 24.9, "ok": 0, "note": "Door left open"})
    db.update("fridges", 3, {"status": "warning"})
    # upcoming drives and appointments
    today = hub.today_date()
    for i, (nm, host, city, addr, off, sh, eh, beds, goal) in enumerate([("Cairo University Blood Drive", "Cairo University", "Giza", "Cairo University Campus", 3, 9, 15, 6, 60), ("Mall of Egypt Community Drive", "Mall of Egypt", "6th of October", "Mall of Egypt, Main Hall", 6, 11, 19, 5, 50),
                                                                           ("Alexandria Port Authority Drive", "Port Authority", "Alexandria", "Port Authority HQ", 10, 9, 14, 4, 40), ("Heliopolis Club Drive", "Heliopolis Sporting Club", "Cairo", "Club Hall", 15, 10, 17, 5, 45)]):
        db.insert("drives", {"name": nm, "host": host, "city": city, "address": addr, "day": (today + timedelta(days=off)).isoformat(), "start_hour": sh, "end_hour": eh, "beds": beds, "goal": goal, "status": "scheduled", "center_id": 1 if city != "Alexandria" else 2})
    booked = 0
    for did in rnd.sample(donors, 120):
        if booked >= 28:
            break
        off = rnd.randint(1, 9)
        day = (today + timedelta(days=off)).isoformat()
        try:
            hub.book(did, day, rnd.choice(["09:00", "09:30", "10:00", "10:30", "11:00", "13:30"]), "whole", rnd.choice([1, 1, 2]))
            booked += 1
        except Exception as exc:
            skip("booking " + str(did) + " on " + day, exc)
            continue
    # today's appointments in the lobby (clock set to early morning so every slot is still open)
    hub.fixed_now = datetime.combine(today, datetime.min.time()).replace(hour=6)
    lobby = 0
    slots_today = ["08:00", "08:30", "09:00", "09:30", "10:00", "10:30", "11:00", "11:30", "12:00", "13:00", "13:30", "14:00", "14:30", "15:00", "15:30", "16:00"]
    for did in rnd.sample(donors, 120):
        try:
            kind = rnd.choice(["whole", "whole", "whole", "platelets", "plasma"])
            a = hub.book(did, today.isoformat(), slots_today[lobby % len(slots_today)], kind, rnd.choice([1, 1, 2]))
        except Exception as exc:
            skip("lobby booking " + str(did), exc)
            continue
        if lobby % 2:
            db.update("appointments", a["id"], {"rapid_pass": 1})
        if lobby % 5 == 4:
            db.update("appointments", a["id"], {"status": "checked_in", "rapid_pass": 1})
        lobby += 1
        if lobby >= 14:
            break
    hub.fixed_now = None
    # open hospital requests right now
    for hid, comp, pt, n, urg, ref in [(1, "RBC", "O-", 4, "emergency", "PT-70412"), (3, "PLATELETS", "A+", 2, "urgent", "PT-70388"), (5, "RBC", "B+", 3, "urgent", "PT-70355"), (2, "PLASMA", "AB+", 2, "routine", "PT-70301"), (4, "RBC", "A-", 2, "routine", "PT-70290")]:
        hub.new_request(hid, ref, pt, comp, n, urg, "", "", HOSPITALS[hid - 1][2])
    for t, b, bt in [("Urgent: O negative donors needed", "Our O negative stock is running low. Book a visit this week.", "O-"), ("Winter blood drive season", "Four drives are planned in the next two weeks. Bring a friend.", None), ("Platelet donors wanted", "Platelets last only 5 days and cancer patients need them every day.", None)]:
        db.insert("campaigns", {"title": t, "body": b, "blood_type": bt, "posted_at": hub.stamp(), "active": 1})
    hub.expire_sweep()
    hub.log("System", "Demo data loaded", f"{len(donors)} donors")
    db.connect().commit()
    db.close()


FMTT = "%Y-%m-%dT%H:%M"

if __name__ == "__main__":
    seed(sys.argv[1] if len(sys.argv) > 1 else Database().path)
    print("Demo data written.")
