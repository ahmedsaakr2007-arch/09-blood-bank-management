-- RedDrop blood bank: 24 tables. Times are ISO text (YYYY-MM-DDTHH:MM), volumes in millilitres.
DROP TABLE IF EXISTS settings;
CREATE TABLE settings (key TEXT PRIMARY KEY, value TEXT NOT NULL);

DROP TABLE IF EXISTS staff;
CREATE TABLE staff (id INTEGER PRIMARY KEY, name TEXT NOT NULL, role TEXT NOT NULL, email TEXT, center_id INTEGER, active INTEGER NOT NULL DEFAULT 1);

DROP TABLE IF EXISTS centers;
CREATE TABLE centers (id INTEGER PRIMARY KEY, name TEXT NOT NULL, city TEXT NOT NULL, address TEXT, phone TEXT, open_hour INTEGER NOT NULL DEFAULT 8, close_hour INTEGER NOT NULL DEFAULT 17, beds INTEGER NOT NULL DEFAULT 6, kind TEXT NOT NULL DEFAULT 'center', lat REAL, lon REAL);

DROP TABLE IF EXISTS donors;
CREATE TABLE donors (id INTEGER PRIMARY KEY, code TEXT UNIQUE NOT NULL, name TEXT NOT NULL, email TEXT, phone TEXT, birth_date TEXT NOT NULL, sex TEXT NOT NULL, weight_kg REAL NOT NULL,
  blood_type TEXT NOT NULL, city TEXT, joined TEXT NOT NULL, deferred_until TEXT, permanent_deferral INTEGER NOT NULL DEFAULT 0, deferral_reason TEXT, donations_count INTEGER NOT NULL DEFAULT 0, last_donation TEXT, last_kind TEXT,
  points INTEGER NOT NULL DEFAULT 0, notes TEXT NOT NULL DEFAULT '', pin TEXT NOT NULL DEFAULT '0000', consent INTEGER NOT NULL DEFAULT 1);

DROP TABLE IF EXISTS drives;
CREATE TABLE drives (id INTEGER PRIMARY KEY, name TEXT NOT NULL, host TEXT, city TEXT NOT NULL, address TEXT, day TEXT NOT NULL, start_hour INTEGER NOT NULL, end_hour INTEGER NOT NULL, beds INTEGER NOT NULL DEFAULT 4, goal INTEGER NOT NULL DEFAULT 40, status TEXT NOT NULL DEFAULT 'scheduled', center_id INTEGER);

DROP TABLE IF EXISTS appointments;
CREATE TABLE appointments (id INTEGER PRIMARY KEY, code TEXT UNIQUE NOT NULL, donor_id INTEGER NOT NULL, center_id INTEGER, drive_id INTEGER, day TEXT NOT NULL, slot TEXT NOT NULL, kind TEXT NOT NULL DEFAULT 'whole',
  status TEXT NOT NULL DEFAULT 'booked', rapid_pass INTEGER NOT NULL DEFAULT 0, created_at TEXT NOT NULL, note TEXT NOT NULL DEFAULT '');
CREATE INDEX ix_appt_day ON appointments(day, center_id);

DROP TABLE IF EXISTS questionnaires;
CREATE TABLE questionnaires (id INTEGER PRIMARY KEY, appointment_id INTEGER, donor_id INTEGER NOT NULL, at TEXT NOT NULL, answers TEXT NOT NULL, flags TEXT NOT NULL DEFAULT '', passed INTEGER NOT NULL DEFAULT 1);

DROP TABLE IF EXISTS screenings;
CREATE TABLE screenings (id INTEGER PRIMARY KEY, donor_id INTEGER NOT NULL, appointment_id INTEGER, at TEXT NOT NULL, hemoglobin REAL, systolic INTEGER, diastolic INTEGER, pulse INTEGER, temp_c REAL, weight_kg REAL, passed INTEGER NOT NULL, reason TEXT NOT NULL DEFAULT '', staff_id INTEGER);

DROP TABLE IF EXISTS deferrals;
CREATE TABLE deferrals (id INTEGER PRIMARY KEY, donor_id INTEGER NOT NULL, at TEXT NOT NULL, reason TEXT NOT NULL, until TEXT, permanent INTEGER NOT NULL DEFAULT 0, source TEXT NOT NULL DEFAULT 'screening', lifted INTEGER NOT NULL DEFAULT 0);

DROP TABLE IF EXISTS donations;
CREATE TABLE donations (id INTEGER PRIMARY KEY, code TEXT UNIQUE NOT NULL, donor_id INTEGER NOT NULL, appointment_id INTEGER, center_id INTEGER, drive_id INTEGER, at TEXT NOT NULL, kind TEXT NOT NULL DEFAULT 'whole',
  volume_ml INTEGER NOT NULL, blood_type TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'collected', reaction TEXT NOT NULL DEFAULT '', staff_id INTEGER, tested_at TEXT, processed_at TEXT);
CREATE INDEX ix_don_donor ON donations(donor_id);

DROP TABLE IF EXISTS test_results;
CREATE TABLE test_results (id INTEGER PRIMARY KEY, donation_id INTEGER NOT NULL, test TEXT NOT NULL, result TEXT NOT NULL, at TEXT NOT NULL, staff_id INTEGER);

DROP TABLE IF EXISTS fridges;
CREATE TABLE fridges (id INTEGER PRIMARY KEY, name TEXT NOT NULL, center_id INTEGER NOT NULL, kind TEXT NOT NULL, min_c REAL NOT NULL, max_c REAL NOT NULL, capacity INTEGER NOT NULL, status TEXT NOT NULL DEFAULT 'ok');

DROP TABLE IF EXISTS temperature_log;
CREATE TABLE temperature_log (id INTEGER PRIMARY KEY, fridge_id INTEGER NOT NULL, at TEXT NOT NULL, temp_c REAL NOT NULL, ok INTEGER NOT NULL DEFAULT 1, note TEXT NOT NULL DEFAULT '');

DROP TABLE IF EXISTS units;
CREATE TABLE units (id INTEGER PRIMARY KEY, code TEXT UNIQUE NOT NULL, donation_id INTEGER NOT NULL, component TEXT NOT NULL, blood_type TEXT NOT NULL, volume_ml INTEGER NOT NULL, made_at TEXT NOT NULL, expires_at TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'quarantine', fridge_id INTEGER, center_id INTEGER, request_id INTEGER, discard_reason TEXT NOT NULL DEFAULT '', updated_at TEXT NOT NULL);
CREATE INDEX ix_unit_stock ON units(status, component, blood_type);

DROP TABLE IF EXISTS hospitals;
CREATE TABLE hospitals (id INTEGER PRIMARY KEY, name TEXT NOT NULL, city TEXT NOT NULL, contact TEXT, phone TEXT, tier TEXT NOT NULL DEFAULT 'general', distance_km REAL NOT NULL DEFAULT 10);

DROP TABLE IF EXISTS requests;
CREATE TABLE requests (id INTEGER PRIMARY KEY, code TEXT UNIQUE NOT NULL, hospital_id INTEGER NOT NULL, patient_ref TEXT NOT NULL, patient_type TEXT NOT NULL, component TEXT NOT NULL, units_needed INTEGER NOT NULL,
  urgency TEXT NOT NULL DEFAULT 'routine', status TEXT NOT NULL DEFAULT 'pending', requested_at TEXT NOT NULL, needed_by TEXT, decided_at TEXT, delivered_at TEXT, note TEXT NOT NULL DEFAULT '', requested_by TEXT);

DROP TABLE IF EXISTS crossmatches;
CREATE TABLE crossmatches (id INTEGER PRIMARY KEY, request_id INTEGER NOT NULL, unit_id INTEGER NOT NULL, at TEXT NOT NULL, result TEXT NOT NULL, staff_id INTEGER);

DROP TABLE IF EXISTS stock_levels;
CREATE TABLE stock_levels (blood_type TEXT PRIMARY KEY, target INTEGER NOT NULL, critical INTEGER NOT NULL);

DROP TABLE IF EXISTS badges;
CREATE TABLE badges (id INTEGER PRIMARY KEY, donor_id INTEGER NOT NULL, badge TEXT NOT NULL, earned_at TEXT NOT NULL);

DROP TABLE IF EXISTS campaigns;
CREATE TABLE campaigns (id INTEGER PRIMARY KEY, title TEXT NOT NULL, body TEXT NOT NULL, blood_type TEXT, posted_at TEXT NOT NULL, active INTEGER NOT NULL DEFAULT 1);

DROP TABLE IF EXISTS notifications;
CREATE TABLE notifications (id INTEGER PRIMARY KEY, donor_id INTEGER, at TEXT NOT NULL, text TEXT NOT NULL, link TEXT NOT NULL DEFAULT '', seen INTEGER NOT NULL DEFAULT 0);

DROP TABLE IF EXISTS activity_log;
CREATE TABLE activity_log (id INTEGER PRIMARY KEY, at TEXT NOT NULL, actor TEXT NOT NULL, action TEXT NOT NULL, detail TEXT NOT NULL DEFAULT '');

DROP TABLE IF EXISTS unit_events;
CREATE TABLE unit_events (id INTEGER PRIMARY KEY, unit_id INTEGER, donation_id INTEGER, at TEXT NOT NULL, event TEXT NOT NULL, detail TEXT NOT NULL DEFAULT '', actor TEXT NOT NULL DEFAULT 'system');
CREATE INDEX ix_ue_don ON unit_events(donation_id);

DROP TABLE IF EXISTS transfers;
CREATE TABLE transfers (id INTEGER PRIMARY KEY, unit_id INTEGER NOT NULL, from_center INTEGER NOT NULL, to_center INTEGER NOT NULL, at TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'sent', actor TEXT NOT NULL DEFAULT 'system');
