"""Exercise the synthetic service over loopback HTTP across concurrency and process restarts."""

from concurrent.futures import ThreadPoolExecutor
import hashlib
from http import HTTPStatus
import json
from pathlib import Path
import select
import sqlite3
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request


ROOT = Path(__file__).resolve().parents[1]
SERVER = ROOT / "examples" / "http_object_authorization.py"


def start_server(db_path):
    proc = subprocess.Popen([sys.executable, str(SERVER), "--db", str(db_path)],
                            cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    ready, _, _ = select.select([proc.stdout], [], [], 8)
    if not ready:
        stop_server(proc)
        raise AssertionError("server did not start")
    line = proc.stdout.readline()
    if not line:
        error = proc.stderr.read()
        stop_server(proc)
        raise AssertionError(f"server exited: {error[:500]}")
    address = json.loads(line)
    assert address["host"] == "127.0.0.1"
    return proc, f"http://127.0.0.1:{address['port']}"


def stop_server(proc):
    if proc.poll() is None:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(timeout=5)
    for stream in (proc.stdout, proc.stderr):
        if stream:
            stream.close()


def request(base, method, path, cookie=None, csrf=None, payload=None):
    headers = {}
    if cookie:
        headers["Cookie"] = cookie
    if csrf is not None:
        headers["X-CSRF-Token"] = csrf
    body = None if payload is None else json.dumps(payload).encode("utf-8")
    if body is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(base + path, data=body, headers=headers, method=method)
    try:
        response = urllib.request.urlopen(req, timeout=5)
    except urllib.error.HTTPError as error:
        response = error
    with response:
        return response.status, json.loads(response.read()), response.headers.get("Set-Cookie")


def login(base, user, old_cookie=None):
    status, payload, set_cookie = request(base, "POST", "/login", old_cookie,
                                          payload={"user": user, "password": "demo-" +
                                                   ("other" if user == "other_teacher" else user)})
    assert status == HTTPStatus.OK
    assert payload["user"] == user and set_cookie
    assert "HttpOnly" in set_cookie and "SameSite=Strict" in set_cookie
    return set_cookie.split(";", 1)[0], payload["csrf"]


def check():
    with tempfile.TemporaryDirectory() as folder:
        db_path = Path(folder) / "school.sqlite3"
        proc, base = start_server(db_path)
        try:
            alice_old, _ = login(base, "alice", "sid=known-fixed")
            assert alice_old != "sid=known-fixed"
            assert request(base, "GET", "/submissions/7", "sid=known-fixed")[0] == 401
            alice, alice_csrf = login(base, "alice", alice_old)
            assert alice != alice_old
            assert request(base, "GET", "/submissions/7", alice_old)[0] == 401
            bob, bob_csrf = login(base, "bob")
            pat, pat_csrf = login(base, "pat")
            other, _ = login(base, "other_teacher")
            assert request(base, "POST", "/login", payload={"user": "alice",
                                                          "password": "wrong"})[0] == 401
            assert request(base, "GET", "/submissions/7")[0] == 401
            assert request(base, "GET", "/submissions/7", alice)[1]["draft"] == "A0"
            assert request(base, "GET", "/submissions", alice)[1]["ids"] == [7]
            assert request(base, "GET", "/submissions?user_id=alice", bob)[1]["ids"] == [8]
            denied = request(base, "GET", "/submissions/7?user_id=alice", bob)
            assert denied[0] == 403 and "A0" not in json.dumps(denied[1])
            assert request(base, "GET", "/submissions/7", pat)[0] == 200
            assert request(base, "GET", "/submissions/8", pat)[0] == 403
            assert request(base, "GET", "/submissions/8", other)[0] == 200
            assert request(base, "GET", "/submissions/7", other)[0] == 403
            assert request(base, "POST", "/submissions/7/draft", alice,
                           payload={"draft": "A-no-csrf"})[0] == 403
            assert request(base, "POST", "/submissions/7/draft", alice, "wrong",
                           {"draft": "A-wrong-csrf"})[0] == 403
            assert request(base, "POST", "/submissions/7/draft", bob, bob_csrf,
                           {"draft": "B-forged"})[0] == 403
            assert request(base, "POST", "/submissions/7/draft", pat, pat_csrf,
                           {"draft": "Pat-forged"})[0] == 403
            assert request(base, "POST", "/submissions/7/draft", alice, alice_csrf,
                           {"draft": "A-initial"})[0] == 200

            jobs = [("GET", "/submissions/7?user_id=alice", bob, None, None)] * 24
            jobs += [("POST", "/submissions/7/draft", bob, bob_csrf,
                      {"draft": "B-forged"})] * 24
            jobs += [("POST", "/submissions/7/draft", alice, alice_csrf,
                      {"draft": f"A-{i}"}) for i in range(20)]
            with ThreadPoolExecutor(max_workers=12) as pool:
                results = list(pool.map(lambda args: request(base, *args), jobs))
            assert [status for status, _, _ in results[:48]] == [403] * 48
            assert [status for status, _, _ in results[48:]] == [200] * 20
            current = request(base, "GET", "/submissions/7", alice)[1]
            assert current["version"] == 21 and current["draft"] in {f"A-{i}" for i in range(20)}
            assert request(base, "POST", "/logout", alice, alice_csrf, {})[0] == 200
            assert request(base, "GET", "/submissions/7", alice)[0] == 401
            assert request(base, "POST", "/submissions/7/draft", alice, alice_csrf,
                           {"draft": "A-after-logout"})[0] == 401
        finally:
            stop_server(proc)

        # A new OS process opens the same database; tokens and revocation are server-side state.
        proc, base = start_server(db_path)
        try:
            assert request(base, "GET", "/submissions/7", alice)[0] == 401
            assert request(base, "GET", "/submissions/8", bob)[0] == 200
            assert request(base, "GET", "/submissions/7", pat)[1]["version"] == 21
            assert request(base, "GET", "/submissions/7", bob)[0] == 403
            assert request(base, "POST", "/logout", bob, bob_csrf, {})[0] == 200
        finally:
            stop_server(proc)
        proc, base = start_server(db_path)
        try:
            assert request(base, "GET", "/submissions/8", bob)[0] == 401
            assert request(base, "GET", "/submissions/7", alice)[0] == 401
            assert request(base, "GET", "/submissions/7", pat)[0] == 200
        finally:
            stop_server(proc)
        with sqlite3.connect(db_path) as db:
            assert db.execute("SELECT draft,version FROM submissions WHERE id=7").fetchone() == (
                current["draft"], 21)
            rows = db.execute("SELECT token_hash,active FROM sessions").fetchall()
            assert all(len(hashed) == 64 and "sid=" not in hashed for hashed, _ in rows)
            assert db.execute("SELECT active FROM sessions WHERE token_hash=?",
                              (hashlib.sha256(alice[4:].encode()).hexdigest(),)).fetchone() == (0,)
            db.execute("UPDATE sessions SET expires_at=0 WHERE token_hash=?",
                       (hashlib.sha256(pat[4:].encode()).hexdigest(),))
        proc, base = start_server(db_path)
        try:
            assert request(base, "GET", "/submissions/7", pat)[0] == 401
        finally:
            stop_server(proc)
    print(json.dumps({"cross_user_denials": 48, "authorized_concurrent_writes": 20,
                      "persistent_draft_version": 21, "server_process_starts": 4,
                      "revoked_cookies_after_restart": ["alice", "bob"],
                      "active_teacher_after_restart": "pat",
                      "expired_teacher_after_restart": "rejected"}, sort_keys=True))


if __name__ == "__main__":
    check()
