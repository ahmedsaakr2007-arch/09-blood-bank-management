# Plan (RedDrop, blood bank management)

## Users
| User | What they do |
| --- | --- |
| Donor | Books a slot or a blood drive, answers the RapidPass questions, follows each donation on the Blood Journey, sees vitals, badges and the next eligible date |
| Blood bank staff | Checks donors in, screens vitals, collects, enters test results, watches stock and fridges, handles hospital requests, plans drives and campaigns |
| Hospital | Requests red cells, plasma or platelets and follows approval, crossmatch, issue and delivery |

## Look
Modelled on the American Red Cross Blood Donor app and its 2025 brand palette: Red #E21224 (a deeper #C8102E carries text-bearing buttons), Gray #212529, cool grays #9F9FA3, #D7D7D8, #F0F0F0, green #8EC06C and blue #0091CD. The donor site has a white header, a red hero, blood-type need chips and an appointment flow. The staff console has a charcoal sidebar with a red marker, KPI cards, a stock matrix with level bars, a visit queue and a request flow. Dark mode uses lighter charcoal surfaces (#1B1E21, #2A2E33) so the brand gray stays visible. Light backgrounds carry dark text, dark backgrounds light text.

## Rules (R1-R20)
See README section 3. Enforced in logic/core.py, donors.py, inventory.py, requests.py and hub.py, covered by tests/test_hub.py.

## Data (24 tables)
settings, staff, centers, donors, drives, appointments, questionnaires, screenings, deferrals, donations, test_results, fridges, temperature_log, units, hospitals, requests, crossmatches, stock_levels, badges, campaigns, notifications, activity_log, unit_events, transfers.

## Demo data
First run simulates 150 days: 320 donors, about 450 donations with tests, 1,280 units in stock with expiries, 190 hospital requests (5 open), 515 appointments with 14 in today's queue, 6 fridges with temperature logs, upcoming blood drives and campaigns. O negative and AB negative are critical on purpose.

## Pages
Donor: Home, Book, My visits (RapidPass), Blood Journey, My health, Badges, Blood drives. Staff: Dashboard, Today and check-in, Donors and donor file, Lab testing, Inventory, Stock levels, Hospital requests and request file, Cold chain, Blood drives, Campaigns, Reports, Activity, Settings.
