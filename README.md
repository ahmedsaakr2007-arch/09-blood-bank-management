# RedDrop

Blood bank management for a donation centre: donors book a slot, staff screen and collect, the lab releases the units, and the stock board shows what is available, what expires within the week and which type is running low, down to the single unit that goes to a hospital.

![Stock levels: units available, expiring within seven days and the low marker, per blood type and component](docs/screenshots/01-stock-board.png)

![A donor record: eligibility, the next date they can donate, donation history, screenings and appointments](docs/screenshots/02-donor-record.png)

![Booking a donation: the day, the centre, and each half-hour slot with how many of its places are booked and how many are free](docs/screenshots/03-booking.png)

![The donor list at phone width: each donor stacked as a labelled block](docs/screenshots/04-donors-phone.png)

The app ships with a sample database that is made up: the donors, donations, units and hospitals in the screenshots and in a fresh install are demo data, not real people or real blood. Delete the database file to start from an empty one.
---

## Desktop window

`python app.py` opens the app in a window of its own, never in a browser tab:

1. **pywebview** - a real desktop window (WebView2 on Windows). Install it once with
   `pip install pywebview`. The app still runs without it.
2. **Microsoft Edge or Google Chrome in app mode** - a window with no tabs and no
   address bar, used when pywebview is not installed.
3. **Your default browser** - the last resort, so the app always opens.

The server picks a free port every time, so all the projects can run at the same
time. Closing the window stops the server.

| Switch | What it does |
|---|---|
| `python app.py` | open the app window (the normal way) |
| `python app.py --browser` | use the default browser instead of a window |
| `python app.py --no-window` | serve only, open nothing (tests, servers) |
| `python app.py --check` | build everything and exit |

Building the .exe with auto-py-to-exe: **One File**, **Window Based**, Script
Location `app.py`, Additional Files `web` -> `web` and `data` -> `data`, an icon of your own
(this repository does not ship one), and in Advanced -> Hidden Imports add `webview`,
`webview.platforms.winforms`, `webview.platforms.edgechromium`, `clr` and
`clr_loader`. PyInstaller's bundled hooks then copy the WebView2 and .NET files
by themselves.

## Diagrams

The four design diagrams for the project, drawn before the build, are in `docs/`:

![Use case diagram](docs/01-use-case-diagram.png)
![Activity diagram](docs/02-activity-diagram.png)
![Sequence diagram](docs/03-sequence-diagram.png)
![Data flow diagram](docs/04-data-flow-diagram.png)

## Licence

MIT, in [LICENSE](LICENSE).
