from __future__ import annotations

import json
import mimetypes
import os
import sys
import threading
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

WEB = os.path.join(PROJECT, "web")
_LOCK = threading.Lock()
_STATE = {}


def routes():
    if "routes" not in _STATE:
        db = Database()
        if not os.path.exists(db.path):
            seed(db.path)
        db.connect()
        _STATE["routes"] = build_routes(RedDropHub(db))
    return _STATE["routes"]


def _send(start_response, status, payload, ctype):
    start_response(status, [("Content-Type", ctype), ("Content-Length", str(len(payload)))])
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
        if handler is None:
            return _json(start_response, 404, {"error": "Unknown action"})
        try:
            with _LOCK:
                result = handler(query, body)
        except ValidationError as exc:
            return _json(start_response, 400, {"error": str(exc)})
        except Exception as exc:
            return _json(start_response, 500, {"error": "Something went wrong: %s" % exc})
        return _json(start_response, 200, result)
    return _static(environ, start_response, path)
