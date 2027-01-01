"""Single-connection SQLite teaching check for DESIGN-TRADEOFF."""

import sqlite3


db = sqlite3.connect(":memory:")
db.execute("CREATE TABLE events(id INTEGER PRIMARY KEY, capacity INTEGER, reserved INTEGER DEFAULT 0, CHECK(reserved BETWEEN 0 AND capacity))")
db.execute("CREATE TABLE reservations(id INTEGER PRIMARY KEY, event_id INTEGER, user_id INTEGER, request_key TEXT, request_hash TEXT, UNIQUE(user_id,event_id,request_key))")
db.execute("CREATE TABLE outbox(message_id TEXT PRIMARY KEY, reservation_id INTEGER)")
db.execute("INSERT INTO events(id,capacity) VALUES (1,100)")


def reserve(user_id, key, digest):
    with db:
        old = db.execute("SELECT id,request_hash FROM reservations WHERE user_id=? AND event_id=1 AND request_key=?", (user_id, key)).fetchone()
        if old:
            if old[1] != digest:
                return "CONFLICT", old[0]
            return "CONFIRMED", old[0]
        updated = db.execute("UPDATE events SET reserved=reserved+1 WHERE id=1 AND reserved<capacity").rowcount
        if not updated:
            return "SOLD_OUT", None
        cur = db.execute("INSERT INTO reservations(event_id,user_id,request_key,request_hash) VALUES (1,?,?,?)", (user_id, key, digest))
        db.execute("INSERT INTO outbox(message_id,reservation_id) VALUES (?,?)", (f"reservation-{cur.lastrowid}", cur.lastrowid))
        return "CONFIRMED", cur.lastrowid


for user in range(100):
    assert reserve(user, "request-1", "same-body")[0] == "CONFIRMED"
assert reserve(100, "request-1", "same-body")[0] == "SOLD_OUT"
status, ident = reserve(1, "request-1", "same-body")
assert status == "CONFIRMED" and ident == 2
assert reserve(1, "request-1", "changed-body")[0] == "CONFLICT"
assert db.execute("SELECT reserved FROM events").fetchone()[0] == 100
assert db.execute("SELECT count(*) FROM reservations").fetchone()[0] == 100
assert db.execute("SELECT count(*) FROM outbox").fetchone()[0] == 100
try:
    with db:
        db.execute("INSERT INTO outbox(message_id,reservation_id) VALUES ('duplicate',1)")
        db.execute("INSERT INTO outbox(message_id,reservation_id) VALUES ('duplicate',2)")
except sqlite3.IntegrityError:
    pass
else:
    raise AssertionError("expected transaction failure")
assert db.execute("SELECT count(*) FROM outbox").fetchone()[0] == 100
print("DESIGN-TRADEOFF: capacity, idempotency, conflict and transaction rollback passed")
