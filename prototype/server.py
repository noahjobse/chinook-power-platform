#!/usr/bin/env python3
"""Merit Order, bonus web-app backend (DSGN 4000 GL1 extension).

One file, standard library only: serves the prototype frontend and a small
JSON API that validates a curtailment notice on the server and saves it in a
SQLite database. No pip or npm. Run:  python3 server.py  then open the URL.

Invented (synthetic) data only.
"""
import json
import os
import random
import re
import sqlite3
import time
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.dirname(os.path.abspath(__file__))
APP_DIR = os.path.join(ROOT, "app")
DB_PATH = os.path.join(ROOT, "notices.db")
PORT = int(os.environ.get("PORT", "8100"))
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def init_db():
    con = sqlite3.connect(DB_PATH)
    con.execute(
        """CREATE TABLE IF NOT EXISTS notices (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            record     TEXT NOT NULL,
            site       TEXT NOT NULL,
            business   TEXT NOT NULL,
            email      TEXT NOT NULL,
            reason     TEXT NOT NULL,
            window     TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT (datetime('now'))
        )"""
    )
    con.commit()
    con.close()


def validate(data):
    """Server-side validation. Returns a dict of field -> message (empty = ok)."""
    errors = {}
    email = (data.get("email") or "").strip()
    reason = (data.get("reason") or "").strip()
    window = (data.get("window") or "").strip()
    site = (data.get("site") or "").strip()
    business = (data.get("business") or "").strip()

    if not site:
        errors["site"] = "Error: recipient site is required."
    if not business:
        errors["business"] = "Error: business is required."
    if not email:
        errors["email"] = "Error: contact email missing for this site. Add it before sending."
    elif not EMAIL_RE.match(email):
        errors["email"] = "Error: that does not look like a valid email address."
    if not reason:
        errors["reason"] = "Error: a reason for curtailment is required."
    if not window:
        errors["window"] = "Error: a curtailment window is required."
    return errors


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=APP_DIR, **kwargs)

    def log_message(self, fmt, *args):  # quieter console
        pass

    def _send_json(self, code, obj):
        body = json.dumps(obj).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/":
            self.send_response(302)
            self.send_header("Location", "/notice.html")
            self.end_headers()
            return
        if self.path.split("?")[0].rstrip("/") == "/api/notices":
            con = sqlite3.connect(DB_PATH)
            con.row_factory = sqlite3.Row
            rows = [dict(r) for r in con.execute(
                "SELECT id, record, business, site, email, created_at "
                "FROM notices ORDER BY id DESC LIMIT 20"
            ).fetchall()]
            con.close()
            return self._send_json(200, {"ok": True, "notices": rows})
        return super().do_GET()

    def do_POST(self):
        if self.path.split("?")[0].rstrip("/") != "/api/notices":
            return self._send_json(404, {"ok": False, "error": "Not found"})

        # Require JSON so cross-site "simple" form POSTs are rejected.
        ctype = (self.headers.get("Content-Type") or "").split(";")[0].strip().lower()
        if ctype != "application/json":
            return self._send_json(415, {"ok": False, "error": "Content-Type must be application/json."})

        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length) if length else b"{}"
        try:
            data = json.loads(raw or b"{}")
        except json.JSONDecodeError:
            return self._send_json(400, {"ok": False, "errors": {"_": "Invalid request body."}})

        errors = validate(data)
        time.sleep(0.8)  # simulate processing so the loading state is visible
        if errors:
            return self._send_json(400, {"ok": False, "errors": errors})

        record = f"CO-2026-{random.randint(1000, 9999)}"
        con = sqlite3.connect(DB_PATH)
        cur = con.execute(
            "INSERT INTO notices (record, site, business, email, reason, window) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (record, data.get("site", "").strip(), data.get("business", "").strip(),
             data.get("email", "").strip(), data.get("reason", "").strip(),
             data.get("window", "").strip()),
        )
        con.commit()
        new_id = cur.lastrowid
        con.close()
        return self._send_json(201, {"ok": True, "id": new_id, "record": record})


def main():
    init_db()
    server = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    print(f"Merit Order web app running at http://localhost:{PORT}")
    print(f"Database: {DB_PATH}")
    print("Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()
