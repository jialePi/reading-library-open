"""Two local SQLite files, one opening per call. Only child processes crash."""
import multiprocessing
import os
import sqlite3
import tempfile
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
from threading import Barrier


def initialize(desk, board):
    with closing(sqlite3.connect(desk)) as db:
        db.execute("""CREATE TABLE tickets(
            number INTEGER PRIMARY KEY, site TEXT NOT NULL, req INTEGER NOT NULL,
            units INTEGER NOT NULL CHECK(units > 0), sent INTEGER NOT NULL DEFAULT 0,
            UNIQUE(site, req))""")
    with closing(sqlite3.connect(board)) as db:
        db.execute("""CREATE TABLE seen(
            site TEXT NOT NULL, req INTEGER NOT NULL, units INTEGER NOT NULL,
            PRIMARY KEY(site, req))""")
        db.execute("""CREATE TABLE load(total INTEGER NOT NULL
                    CHECK(typeof(total)='integer' AND total >= 0))""")
        db.execute("INSERT INTO load VALUES (0)")
        db.commit()


def issue(db, event):
    old = db.execute("SELECT units, number FROM tickets WHERE site=? AND req=?",
                     event[:2]).fetchone()
    if old:
        return old[1] if old[0] == event[2] else "conflict"
    # A ticket with sent=0 is also a durable outbox entry.
    return db.execute("INSERT INTO tickets(site,req,units) VALUES(?,?,?)", event).lastrowid


def receive(db, event):
    old = db.execute("SELECT units FROM seen WHERE site=? AND req=?", event[:2]).fetchone()
    if old:
        return "replay" if old[0] == event[2] else "conflict"
    db.execute("INSERT INTO seen VALUES(?,?,?)", event)
    db.execute("UPDATE load SET total=total+?", (event[2],))
    return "applied"


def transact(path, action, event, crash=None):
    with closing(sqlite3.connect(path, timeout=10)) as db:
        db.execute("BEGIN IMMEDIATE")  # Serialize writers before reading the old value.
        result = action(db, event)
        if crash == "before":
            os._exit(71)
        db.commit()
        if crash == "after":
            os._exit(72)
        return result


def lose_reply(path, action, event, when):
    child = multiprocessing.get_context("spawn").Process(
        target=transact, args=(path, action, event, when))
    child.start()
    child.join()
    expected = {"before": 71, "after": 72}[when]
    if child.exitcode != expected:
        raise RuntimeError(f"unexpected exit {child.exitcode}")
    return "unknown"  # Exit codes belong to the test harness, not the caller.


def pending(desk):
    with closing(sqlite3.connect(desk)) as db:
        return db.execute("SELECT site,req,units FROM tickets WHERE sent=0 "
                          "ORDER BY number").fetchall()


def confirm(desk, event, result):
    if result in ("applied", "replay"):
        with closing(sqlite3.connect(desk)) as db:
            db.execute("UPDATE tickets SET sent=1 WHERE site=? AND req=? AND units=?", event)
            db.commit()


def snapshot(desk, board):
    with closing(sqlite3.connect(desk)) as db:
        rows = db.execute("SELECT * FROM tickets ORDER BY number").fetchall()
    with closing(sqlite3.connect(board)) as db:
        seen = db.execute("SELECT * FROM seen ORDER BY site,req").fetchall()
        total = db.execute("SELECT total FROM load").fetchone()[0]
    return rows, seen, total


def race(board, event):
    start = Barrier(2, timeout=10)

    def deliver():
        start.wait()
        return transact(board, receive, event)

    with ThreadPoolExecutor(max_workers=2) as pool:
        copies = [pool.submit(deliver) for _ in range(2)]
        return sorted(copy.result() for copy in copies)


def run(folder):
    desk, board = folder / "desk.db", folder / "board.db"
    initialize(desk, board)
    east, west = ("E", 7, 3), ("W", 7, 2)
    queued, acked = (1, *east, 0), (1, *east, 1)
    both = [acked, (2, *west, 0)]
    done = [acked, (2, *west, 1)]

    def check(step, result, expected, tickets, seen, total):
        state = snapshot(desk, board)
        print(step, result, *state)
        if result != expected or state != (tickets, seen, total):
            raise AssertionError((step, "expected", expected, tickets, seen, total))

    check(1, lose_reply(desk, issue, east, "after"), "unknown", [queued], [], 0)
    check(2, transact(desk, issue, east), 1, [queued], [], 0)
    check(3, transact(desk, issue, ("E", 7, 9)), "conflict", [queued], [], 0)
    copy, = pending(desk)
    result = lose_reply(board, receive, copy, "after")
    confirm(desk, copy, result)
    check(4, result, "unknown", [queued], [east], 3)
    retry, = pending(desk)
    result = transact(board, receive, retry)
    confirm(desk, retry, result)
    check(5, result, "replay", [acked], [east], 3)
    check(6, transact(board, receive, copy), "replay", [acked], [east], 3)
    check(7, transact(desk, issue, west), 2, both, [east], 3)
    message, = pending(desk)
    result = lose_reply(board, receive, message, "before")
    confirm(desk, message, result)
    check(8, result, "unknown", both, [east], 3)
    retry, = pending(desk)
    results = race(board, retry)
    for result in results:
        confirm(desk, retry, result)
    check(9, results, ["applied", "replay"], done, [east, west], 5)
    check(10, transact(board, receive, ("W", 7, 6)), "conflict", done, [east, west], 5)


def check_total_limit(folder):
    """An exceptional total must not commit the corresponding receipt either."""
    desk, board = folder / "extra-desk", folder / "extra-board"
    initialize(desk, board)
    first = ("E", 1, 2**63 - 1)
    transact(board, receive, first)
    before = snapshot(desk, board)
    try:
        transact(board, receive, ("W", 1, 2))
    except sqlite3.IntegrityError:
        assert snapshot(desk, board) == before
    else:
        raise AssertionError("超出精确范围的总数不应落账")


if __name__ == "__main__":
    print("步骤 答复 工单(号,站,请求,工时,送达) 入账(站,请求,工时) 总工时")
    with tempfile.TemporaryDirectory() as directory:
        run(Path(directory))
        check_total_limit(Path(directory))
    print("十步核对通过。两张工单，合计 5 小时。")
