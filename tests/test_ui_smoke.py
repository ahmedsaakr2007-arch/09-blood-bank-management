"""Smoke test of the RedDrop web app: the server starts, every API route answers and every page opens.

The API part needs only the standard library. The browser part skips itself when Playwright is missing:

    pip install playwright && playwright install chromium
    python tests/test_ui_smoke.py
"""

from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(HERE)
PAGES = ["gate", "d/home", "d/book", "d/appointments", "d/journey", "d/health", "d/badges", "d/drives", "s/dashboard", "s/queue", "s/donors", "s/donors/1", "s/tests", "s/inventory", "s/stock", "s/requests", "s/requests/185", "s/fridges", "s/drives", "s/campaigns", "s/reports", "s/activity", "s/settings"]

try:
    from playwright.sync_api import sync_playwright  # type: ignore[import-not-found]
except ImportError:
    sync_playwright = None  # type: ignore[assignment]


def _free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


class SmokeTest(unittest.TestCase):
    proc: subprocess.Popen
    port: int

    @classmethod
    def setUpClass(cls):
        cls.port = _free_port()
        env = dict(os.environ, PORT=str(cls.port), APP_DB=os.path.join(tempfile.mkdtemp(), "t.db"), NO_BROWSER="1")
        cls.proc = subprocess.Popen([sys.executable, "app.py"], cwd=PROJECT, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(120):
            with socket.socket() as sock:
                if sock.connect_ex(("127.0.0.1", cls.port)) == 0:
                    return
            time.sleep(0.5)
        raise RuntimeError("server did not start")

    @classmethod
    def tearDownClass(cls):
        cls.proc.terminate()

    def get(self, path: str) -> bytes:
        with urllib.request.urlopen(f"http://127.0.0.1:{self.port}{path}", timeout=30) as resp:
            return resp.read()

    def test_index_and_assets(self):
        self.assertIn(b"<div", self.get("/"))
        for asset in ("/theme.css", "/app-core.js", "/app-donor.js", "/app-staff.js", "/app-lab.js", "/app-more.js", "/app-boot.js", "/kit.js", "/i18n-data.js"):
            self.assertTrue(self.get(asset))

    def test_demo_data_is_seeded_on_first_run(self):
        self.assertGreaterEqual(len(json.loads(self.get("/api/donors?staff=1"))), 200)
        self.assertGreaterEqual(len(json.loads(self.get("/api/requests?staff=1"))), 50)
        self.assertGreaterEqual(len(json.loads(self.get("/api/units?staff=1&status="))), 300)

    def test_api_routes_answer_json(self):
        for route in ("/api/who", "/api/lookups", "/api/home?donor=1", "/api/me?donor=1", "/api/notifications?donor=1", "/api/questions", "/api/stock", "/api/drives", "/api/campaigns", "/api/settings", "/api/centers",
                      "/api/dashboard?staff=1", "/api/donors?staff=1", "/api/donor?staff=1&id=1", "/api/appointments?staff=1", "/api/donations?staff=1", "/api/tests/pending?staff=1", "/api/units?staff=1", "/api/fridges?staff=1",
                      "/api/requests?staff=1", "/api/hospitals?staff=1", "/api/staff?staff=1", "/api/activity?staff=1", "/api/reports?staff=1", "/api/journey?id=1", "/api/search?q=ahmed"):
            self.assertIsNotNone(json.loads(self.get(route)), route)

    def test_unknown_staff_cannot_open_console_routes(self):
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            self.get("/api/dashboard?staff=999")
        self.assertIn(ctx.exception.code, (400, 403))

    def test_unknown_api_route_is_404(self):
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            self.get("/api/nope")
        self.assertEqual(ctx.exception.code, 404)

    @unittest.skipIf(sync_playwright is None, "Playwright is not installed")
    def test_every_page_opens_without_errors(self):
        assert sync_playwright is not None
        with sync_playwright() as pw:
            exe = next((c for c in (os.environ.get("CHROME_PATH"), "/usr/bin/google-chrome") if c and os.path.exists(c)), None)
            try:
                browser = pw.chromium.launch(executable_path=exe, args=["--no-sandbox"])
            except Exception as exc:                       # no browser installed: skip, do not fail
                self.skipTest(f"no browser available: {exc}".splitlines()[0])
            page = browser.new_page()
            errors: list[str] = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(f"http://127.0.0.1:{self.port}/#/{PAGES[0]}")
            for name in PAGES:
                page.evaluate("h => { location.hash = h }", "#/" + name)
                page.wait_for_timeout(600)
                self.assertTrue(page.inner_text("body").strip(), name)
            page.close()
            self.assertEqual(errors, [])
            browser.close()


if __name__ == "__main__":
    unittest.main(verbosity=2)
