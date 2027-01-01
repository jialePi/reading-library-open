"""Loopback-only synthetic HTTP object authorization; public demo credentials, no TLS."""

import argparse
from http import HTTPStatus
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import hashlib
import hmac
import json
from pathlib import Path
import secrets
import sqlite3
import time
from urllib.parse import urlsplit


DEMO_PASSWORDS = {"alice": "demo-alice", "bob": "demo-bob", "pat": "demo-pat",
                  "other_teacher": "demo-other"}
SESSION_SECONDS = 3600


def connect(path):
    db = sqlite3.connect(path, isolation_level=None, timeout=5)
    db.execute("PRAGMA busy_timeout=5000")
    db.execute("PRAGMA foreign_keys=ON")
    return db


def initialize(path):
    db = connect(path)
    try:
        db.execute("PRAGMA journal_mode=WAL")
        db.executescript("""
            CREATE TABLE IF NOT EXISTS submissions (
                id INTEGER PRIMARY KEY, owner TEXT NOT NULL, course TEXT NOT NULL,
                draft TEXT NOT NULL, version INTEGER NOT NULL DEFAULT 0);
            CREATE TABLE IF NOT EXISTS teacher_courses (
                teacher TEXT NOT NULL, course TEXT NOT NULL,
                PRIMARY KEY (teacher, course));
            CREATE TABLE IF NOT EXISTS sessions (
                token_hash TEXT PRIMARY KEY, principal TEXT NOT NULL,
                csrf TEXT NOT NULL, active INTEGER NOT NULL,
                created_at INTEGER NOT NULL, expires_at INTEGER NOT NULL);
        """)
        db.execute("INSERT OR IGNORE INTO submissions(id,owner,course,draft) VALUES(7,'alice','math','A0')")
        db.execute("INSERT OR IGNORE INTO submissions(id,owner,course,draft) VALUES(8,'bob','history','B0')")
        db.execute("INSERT OR IGNORE INTO teacher_courses VALUES('pat','math')")
        db.execute("INSERT OR IGNORE INTO teacher_courses VALUES('other_teacher','history')")
    finally:
        db.close()


def token_hash(token):
    return hashlib.sha256(token.encode("ascii")).hexdigest()


def handler_for(path):
    class Handler(BaseHTTPRequestHandler):
        server_version = "TeachingHTTP/1"

        def log_message(self, format, *args):
            # Do not log request headers, cookies, body or session tokens.
            pass

        def reply(self, status, payload, cookie=None):
            body = json.dumps(payload, ensure_ascii=False, sort_keys=True).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(body)))
            if cookie is not None:
                self.send_header("Set-Cookie", cookie)
            self.end_headers()
            self.wfile.write(body)

        def read_json(self):
            try:
                size = int(self.headers.get("Content-Length", ""))
                if not 0 < size <= 4096:
                    return None
                value = json.loads(self.rfile.read(size))
                return value if type(value) is dict else None
            except (ValueError, UnicodeDecodeError, json.JSONDecodeError):
                return None

        def cookie_token(self):
            try:
                cookie = SimpleCookie()
                cookie.load(self.headers.get("Cookie", ""))
                token = cookie["sid"].value if "sid" in cookie else None
                return token if token and token.isascii() and len(token) <= 256 else None
            except Exception:
                return None

        def session(self, db):
            token = self.cookie_token()
            if token is None:
                return None
            row = db.execute("SELECT principal,csrf FROM sessions WHERE token_hash=? "
                             "AND active=1 AND expires_at>?", (token_hash(token), int(time.time()))).fetchone()
            return row

        def can_read(self, db, principal, owner, course):
            if principal == owner:
                return True
            return db.execute("SELECT 1 FROM teacher_courses WHERE teacher=? AND course=?",
                              (principal, course)).fetchone() is not None

        def object_id(self, path):
            parts = path.strip("/").split("/")
            if len(parts) < 2 or parts[0] != "submissions" or not parts[1].isascii() or not parts[1].isdigit():
                return None
            return int(parts[1]) if len(parts[1]) <= 10 else None

        def do_GET(self):
            path_part = urlsplit(self.path).path
            db = connect(path)
            try:
                db.execute("BEGIN IMMEDIATE")
                session = self.session(db)
                if session is None:
                    result = (HTTPStatus.UNAUTHORIZED, {"error": "unauthenticated"})
                elif path_part == "/submissions":
                    rows = db.execute("SELECT id FROM submissions WHERE owner=? OR EXISTS "
                                      "(SELECT 1 FROM teacher_courses WHERE teacher=? "
                                      "AND course=submissions.course) ORDER BY id",
                                      (session[0], session[0])).fetchall()
                    result = (HTTPStatus.OK, {"ids": [row[0] for row in rows]})
                else:
                    oid = self.object_id(path_part)
                    row = db.execute("SELECT owner,course,draft,version FROM submissions WHERE id=?",
                                     (oid,)).fetchone() if oid is not None and path_part == f"/submissions/{oid}" else None
                    if row is None:
                        result = (HTTPStatus.NOT_FOUND, {"error": "not_found"})
                    elif not self.can_read(db, session[0], row[0], row[1]):
                        result = (HTTPStatus.FORBIDDEN, {"error": "denied"})
                    else:
                        result = (HTTPStatus.OK, {"id": oid, "owner": row[0],
                                                  "course": row[1], "draft": row[2], "version": row[3]})
                db.execute("COMMIT")
            except Exception:
                db.execute("ROLLBACK")
                raise
            finally:
                db.close()
            self.reply(*result)

        def do_POST(self):
            path_part = urlsplit(self.path).path
            data = self.read_json()
            if data is None:
                self.reply(HTTPStatus.BAD_REQUEST, {"error": "bad_json"})
                return
            db = connect(path)
            cookie = None
            try:
                db.execute("BEGIN IMMEDIATE")
                if path_part == "/login":
                    user, password = data.get("user"), data.get("password")
                    expected = DEMO_PASSWORDS.get(user) if type(user) is str else None
                    if type(password) is not str or expected is None or not hmac.compare_digest(password, expected):
                        result = (HTTPStatus.UNAUTHORIZED, {"error": "bad_credentials"})
                    else:
                        prior = self.cookie_token()
                        if prior:
                            db.execute("UPDATE sessions SET active=0 WHERE token_hash=?", (token_hash(prior),))
                        token = secrets.token_urlsafe(32)
                        csrf = secrets.token_urlsafe(32)
                        now = int(time.time())
                        db.execute("INSERT INTO sessions VALUES(?,?,?,1,?,?)",
                                   (token_hash(token), user, csrf, now, now + SESSION_SECONDS))
                        cookie = f"sid={token}; Path=/; HttpOnly; SameSite=Strict"
                        result = (HTTPStatus.OK, {"user": user, "csrf": csrf})
                else:
                    session = self.session(db)
                    if session is None:
                        result = (HTTPStatus.UNAUTHORIZED, {"error": "unauthenticated"})
                    elif self.headers.get("X-CSRF-Token") != session[1]:
                        result = (HTTPStatus.FORBIDDEN, {"error": "csrf"})
                    elif path_part == "/logout":
                        db.execute("UPDATE sessions SET active=0 WHERE token_hash=?",
                                   (token_hash(self.cookie_token()),))
                        cookie = "sid=; Path=/; HttpOnly; SameSite=Strict; Max-Age=0"
                        result = (HTTPStatus.OK, {"logged_out": True})
                    else:
                        oid = self.object_id(path_part)
                        if oid is None or path_part != f"/submissions/{oid}/draft":
                            result = (HTTPStatus.NOT_FOUND, {"error": "not_found"})
                        elif set(data) != {"draft"} or type(data["draft"]) is not str or len(data["draft"]) > 1000:
                            result = (HTTPStatus.BAD_REQUEST, {"error": "bad_draft"})
                        else:
                            row = db.execute("SELECT owner FROM submissions WHERE id=?", (oid,)).fetchone()
                            if row is None:
                                result = (HTTPStatus.NOT_FOUND, {"error": "not_found"})
                            elif row[0] != session[0]:
                                result = (HTTPStatus.FORBIDDEN, {"error": "denied"})
                            else:
                                db.execute("UPDATE submissions SET draft=?,version=version+1 WHERE id=?",
                                           (data["draft"], oid))
                                version = db.execute("SELECT version FROM submissions WHERE id=?", (oid,)).fetchone()[0]
                                result = (HTTPStatus.OK, {"id": oid, "version": version})
                db.execute("COMMIT")
            except Exception:
                db.execute("ROLLBACK")
                raise
            finally:
                db.close()
            self.reply(*result, cookie=cookie)

    return Handler


def serve(path):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    initialize(path)
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler_for(path))
    print(json.dumps({"host": "127.0.0.1", "port": server.server_port}), flush=True)
    try:
        server.serve_forever()
    finally:
        server.server_close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--db", required=True)
    options = parser.parse_args()
    serve(options.db)
