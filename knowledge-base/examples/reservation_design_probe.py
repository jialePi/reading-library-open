"""Finite multi-connection reservation check plus an explicit cache/DB capacity model."""

from concurrent.futures import ThreadPoolExecutor
import math
from pathlib import Path
import sqlite3
import tempfile
import time


def connect(path):
    db = sqlite3.connect(path, isolation_level=None, timeout=10)
    db.execute("PRAGMA busy_timeout=10000")
    db.execute("PRAGMA foreign_keys=ON")
    return db


def initialize(path):
    db = connect(path)
    try:
        db.execute("PRAGMA journal_mode=WAL")
        db.executescript("""
            CREATE TABLE events(id INTEGER PRIMARY KEY, capacity INTEGER NOT NULL,
                reserved INTEGER NOT NULL DEFAULT 0, CHECK(reserved BETWEEN 0 AND capacity));
            CREATE TABLE reservations(id INTEGER PRIMARY KEY, event_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL, request_key TEXT NOT NULL, request_hash TEXT NOT NULL,
                UNIQUE(user_id,event_id,request_key));
            CREATE TABLE outbox(message_id TEXT PRIMARY KEY, reservation_id INTEGER NOT NULL);
            INSERT INTO events(id,capacity) VALUES (1,100);
        """)
    finally:
        db.close()


def reserve(path, user_id, key="request-1", digest="same-body", fail_before_outbox=False):
    start = time.perf_counter()
    db = connect(path)
    try:
        db.execute("BEGIN IMMEDIATE")
        old = db.execute("SELECT id,request_hash FROM reservations WHERE "
                         "event_id=1 AND user_id=? AND request_key=?", (user_id, key)).fetchone()
        if old:
            result = ("CONFLICT", old[0]) if old[1] != digest else ("CONFIRMED", old[0])
        elif not db.execute("UPDATE events SET reserved=reserved+1 WHERE id=1 AND "
                            "reserved<capacity").rowcount:
            result = ("SOLD_OUT", None)
        else:
            cursor = db.execute("INSERT INTO reservations(event_id,user_id,request_key,request_hash) "
                                "VALUES(1,?,?,?)", (user_id, key, digest))
            if fail_before_outbox:
                raise RuntimeError("controlled failure before outbox")
            db.execute("INSERT INTO outbox(message_id,reservation_id) VALUES(?,?)",
                       (f"reservation-{cursor.lastrowid}", cursor.lastrowid))
            result = ("CONFIRMED", cursor.lastrowid)
        db.execute("COMMIT")
        return result[0], result[1], (time.perf_counter() - start) * 1000
    except Exception:
        db.execute("ROLLBACK")
        raise
    finally:
        db.close()


def counts(path):
    db = connect(path)
    try:
        return dict(zip(("reserved", "reservations", "outbox"),
                        (db.execute("SELECT reserved FROM events WHERE id=1").fetchone()[0],
                         db.execute("SELECT COUNT(*) FROM reservations").fetchone()[0],
                         db.execute("SELECT COUNT(*) FROM outbox").fetchone()[0])))
    finally:
        db.close()


def capacity_model(cache_hit, db_capacity=80, seconds=900, queue_capacity=800,
                   peak_rps=116, write_fraction=.2):
    """Deterministic operations-per-second fluid queue, not a latency benchmark."""
    if not (0 <= cache_hit <= 1 and 0 <= write_fraction <= 1):
        raise ValueError("fractions must be in [0,1]")
    if db_capacity <= 0 or seconds <= 0 or queue_capacity < 0 or peak_rps < 0:
        raise ValueError("invalid capacity, time or load")
    write_requests = peak_rps * write_fraction
    read_requests = peak_rps - write_requests
    demand = 2 * write_requests + (1 - cache_hit) * read_requests
    backlog = 0.0
    rejected = 0.0
    first_rejection = None
    max_backlog = 0.0
    for second in range(1, seconds + 1):
        pending = backlog + demand
        unserved = max(0.0, pending - db_capacity)
        if unserved > queue_capacity and first_rejection is None:
            first_rejection = second
        rejected += max(0.0, unserved - queue_capacity)
        backlog = min(queue_capacity, unserved)
        max_backlog = max(max_backlog, backlog)
    return {"db_operations_per_second": round(demand, 1),
            "db_capacity_operations_per_second": db_capacity,
            "seconds": seconds, "queue_capacity_operations": queue_capacity,
            "end_backlog_operations": round(backlog, 1),
            "rejected_operations": round(rejected, 1),
            "first_rejection_second": first_rejection,
            "backlog_clearance_seconds_at_capacity": round(max_backlog / db_capacity, 3)}


def compare_options():
    return {"no_cache": capacity_model(0),
            "single_copy_healthy": capacity_model(.75),
            "single_copy_one_shard_failed": capacity_model(.50),
            "replicated_healthy": capacity_model(.75),
            "replicated_one_copy_failed": capacity_model(.75),
            "replicated_if_db_only_40_ops_per_second": capacity_model(.75, db_capacity=40)}


def probe():
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "reservations.sqlite3"
        initialize(path)
        try:
            reserve(path, 999, fail_before_outbox=True)
        except RuntimeError:
            pass
        else:
            raise AssertionError("fault injection did not fire")
        assert counts(path) == {"reserved": 0, "reservations": 0, "outbox": 0}
        with ThreadPoolExecutor(max_workers=16) as pool:
            results = list(pool.map(lambda user: reserve(path, user), range(120)))
        confirmed = [r for r in results if r[0] == "CONFIRMED"]
        sold_out = [r for r in results if r[0] == "SOLD_OUT"]
        assert len(confirmed) == 100 and len(sold_out) == 20
        assert counts(path) == {"reserved": 100, "reservations": 100, "outbox": 100}
        user = next(i for i, row in enumerate(results) if row[0] == "CONFIRMED")
        original_id = results[user][1]
        with ThreadPoolExecutor(max_workers=12) as pool:
            duplicates = list(pool.map(lambda _: reserve(path, user), range(24)))
        assert all(row[:2] == ("CONFIRMED", original_id) for row in duplicates)
        assert reserve(path, user, digest="changed-body")[:2] == ("CONFLICT", original_id)
        assert counts(path) == {"reserved": 100, "reservations": 100, "outbox": 100}
        ordered = sorted(row[2] for row in results)
        rank = math.ceil(.95 * len(ordered)) - 1
        finite_p95 = round(ordered[rank], 2)
    return {"multi_connection_trial": {"requests": 120, "confirmed": 100,
                                       "sold_out": 20, "outbox": 100,
                                       "duplicate_retries": 24,
                                       "local_trial_p95_ms": finite_p95,
                                       "fault_before_outbox_rolled_back": True},
            "capacity_model": compare_options()}


if __name__ == "__main__":
    import json
    print(json.dumps(probe(), ensure_ascii=False, indent=2))
