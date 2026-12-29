from __future__ import annotations

import json
import mimetypes
import os
import shutil
import sqlite3
import sys
import threading
import urllib.request
from urllib.parse import parse_qs

PROJECT = os.path.dirname(os.path.abspath(__file__))
if PROJECT not in sys.path:
    sys.path.insert(0, PROJECT)
os.environ.setdefault("APP_DB", os.path.join(PROJECT, "reddrop.db"))

from data.database import Database
from data.seed import seed
from logic.exceptions import ValidationError
from logic.hub import RedDropHub
from ui.api import build_routes
from data.retime import rebase as _rebase

WEB = os.path.join(PROJECT, "web")
_LOCK = threading.Lock()
_STATE = {}

# One file at one URL, refreshed by committing it once. Any failure falls back to the
# copy shipped in the repo, so a broken pack can never leave the demo with no data.
DEMO_PACK_URL = os.environ.get(
    "DEMO_PACK_URL",
    "https://ahmedsaakr2007-arch.github.io/landing-samples/demo-data/reddrop.db",
)


def _pack_date(path: str):
    """The demo_pack value in a database file, or None when it has none."""
    try:
        with sqlite3.connect(path) as con:
            row = con.execute("SELECT value FROM settings WHERE key = 'demo_pack'").fetchone()
        return row[0] if row else None
    except Exception:
        return None


def _fetch_pack(path: str) -> bool:
    """Copy the shared pack to `path`. True when it landed and looks like SQLite."""
    if not DEMO_PACK_URL:
        return False
    tmp = path + ".download"
    try:
        req = urllib.request.Request(DEMO_PACK_URL, headers={"User-Agent": "reddrop-demo"})
        with urllib.request.urlopen(req, timeout=8) as r, open(tmp, "wb") as f:
            shutil.copyfileobj(r, f)
        with open(tmp, "rb") as f:
            if f.read(15) != b"SQLite format 3":
                os.remove(tmp)
                return False
        return True
    except Exception as exc:  # a pack failure must never break the demo
        print(f"demo pack fetch failed: {type(exc).__name__}: {exc}", flush=True)
        try:
            if os.path.exists(tmp):
                os.remove(tmp)
        except OSError:
            pass
        return False


def _prepare_database() -> None:
    """Take the pack when it is newer than what is on disk, seed if there is nothing.

    The pack only replaces the live database when its demo_pack date differs, so a reload
    with no new pack keeps whatever visitors have done, and a reload after a refresh picks
    the new data up instead of waiting for the file to be deleted by hand.
    """
    path = os.environ["APP_DB"]
    if _fetch_pack(path):
        downloaded = path + ".download"
        if not os.path.exists(path) or _pack_date(downloaded) != _pack_date(path):
            os.replace(downloaded, path)
        else:
            os.remove(downloaded)
    if not os.path.exists(path):
        seed(path)
    # The demo ships with the dates it was seeded on; move them onto today when the app starts.
    try:
        _rebase(path)
    except Exception:
        pass


_prepare_database()


SECURITY_HEADERS = [
    ("X-Content-Type-Options", "nosniff"),
    ("X-Frame-Options", "DENY"),
    ("Referrer-Policy", "strict-origin-when-cross-origin"),
    ("Strict-Transport-Security", "max-age=31536000; includeSubDomains"),
    ("Content-Security-Policy",
     "default-src 'none'; script-src 'self' 'sha256-S4xV+q19kIzM6+EHAi8Ju0HyfLrTWko+l9WySiBGbGg='; "
     "style-src 'self' 'unsafe-inline'; img-src 'self' data:; font-src 'self'; "
     "connect-src 'self'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'"),
]


def routes():
    if "routes" not in _STATE:
        db = Database()
        if not os.path.exists(db.path):
            seed(db.path)
        db.connect()
        _STATE["routes"] = build_routes(RedDropHub(db))
    return _STATE["routes"]


def _send(start_response, status, payload, ctype):
    start_response(status, [("Content-Type", ctype), ("Content-Length", str(len(payload)))] + SECURITY_HEADERS)
    return [payload]


def _json(start_response, status, data):
    body = json.dumps(data, ensure_ascii=False).encode("utf-8")
    return _send(start_response, "%d %s" % (status, "OK" if status == 200 else "ERROR"),
                 body, "application/json; charset=utf-8")


def _static(environ, start_response, path):
    rel = path.lstrip("/") or "index.html"
    target = os.path.normpath(os.path.join(WEB, rel))
    if not target.startswith(WEB) or not os.path.isfile(target):
        target = os.path.join(WEB, "index.html")
    ctype = mimetypes.guess_type(target)[0] or "application/octet-stream"
    with open(target, "rb") as handle:
        return _send(start_response, "200 OK", handle.read(), ctype)


def application(environ, start_response):
    if environ.get("wsgi.url_scheme") == "http":
        target = "https://" + environ.get("HTTP_HOST", "") + (environ.get("PATH_INFO", "/") or "/")
        query = environ.get("QUERY_STRING", "")
        if query:
            target += "?" + query
        start_response("301 Moved Permanently", [("Location", target), ("Content-Length", "0")] + SECURITY_HEADERS)
        return [b""]
    path = environ.get("PATH_INFO", "/") or "/"
    if path.startswith("/api/"):
        name = path[5:].strip("/")
        query = {k: v[0] for k, v in parse_qs(environ.get("QUERY_STRING", "")).items()}
        body = {}
        if environ.get("REQUEST_METHOD") == "POST":
            size = int(environ.get("CONTENT_LENGTH") or 0)
            raw = environ["wsgi.input"].read(size) if size else b"{}"
            try:
                body = json.loads(raw.decode("utf-8") or "{}")
            except ValueError:
                return _json(start_response, 400, {"error": "Bad request body"})
        handler = routes().get("/api/" + name)
        if handler is None and name == "__pack":
            def handler(q, b):  # noqa: ANN001 - which data this instance is running
                return {"pack": _pack_date(os.environ["APP_DB"]),
                        "url": DEMO_PACK_URL if _pack_date(os.environ["APP_DB"]) else None}
        if handler is None:
            return _json(start_response, 404, {"error": "Unknown action"})
        try:
            with _LOCK:
                result = handler(query, body)
        except ValidationError as exc:
            return _json(start_response, 400, {"error": str(exc)})
        except Exception as exc:
            return _json(start_response, 500, {"error": "Something went wrong"})
        return _json(start_response, 200, result)
    return _static(environ, start_response, path)
