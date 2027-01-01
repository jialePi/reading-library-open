"""SQLite lab: retry a cancellation, then publish complete CSV snapshots."""

from contextlib import closing, contextmanager
import csv
import io
from pathlib import Path
import re
import sqlite3
import sys
from tempfile import TemporaryDirectory

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from reservation_db import connect, create_schema, reserve  # noqa: E402


V1 = """reservation,book,qty,active
K1,1,2,1
K2,2,1,1
K3,2,2,1
"""
V2 = V1.replace("K1,1,2,1", "K1,1,2,0")


@contextmanager
def write(db):
    # If BEGIN is busy, no transaction was started by this call.
    db.execute("BEGIN IMMEDIATE")
    try:
        yield
        db.execute("COMMIT")
    except BaseException:
        if db.in_transaction:
            db.execute("ROLLBACK")
        raise


def initialize(db):
    create_schema(db)
    db.executescript("""
        ALTER TABLE reservations ADD COLUMN active INTEGER NOT NULL DEFAULT 1
            CHECK (active IN (0, 1));
        CREATE TABLE receipt (
            key TEXT PRIMARY KEY NOT NULL,
            target TEXT NOT NULL REFERENCES reservations(request_id),
            reply TEXT NOT NULL
        );
        INSERT INTO books VALUES (1, 'systems', 6), (2, 'data', 4);
        CREATE TABLE version (gen INTEGER PRIMARY KEY, source TEXT NOT NULL);
        CREATE TABLE detail (
            gen INTEGER REFERENCES version(gen), rid TEXT, book INTEGER,
            qty INTEGER, active INTEGER, PRIMARY KEY (gen, rid)
        );
        CREATE TABLE summary (
            gen INTEGER REFERENCES version(gen), book INTEGER, n INTEGER,
            qty INTEGER, PRIMARY KEY (gen, book)
        );
        CREATE TABLE live (id INTEGER PRIMARY KEY CHECK (id=1),
                           gen INTEGER REFERENCES version(gen));
        INSERT INTO live VALUES (1, NULL);
    """)
    reserve(db, "K1", 1, 2)
    reserve(db, "K2", 2, 1)
    reserve(db, "K3", 2, 2)


def cancel_in_transaction(db, key, target):
    prior = db.execute("SELECT target, reply FROM receipt WHERE key=?", (key,)).fetchone()
    if prior:
        if prior[0] != target:
            raise ValueError("same key, different target")
        return prior[1]
    item = db.execute(
        "SELECT book_id, qty FROM reservations WHERE request_id=?", (target,)
    ).fetchone()
    if not item:
        raise ValueError("unknown reservation")
    changed = db.execute(
        "UPDATE reservations SET active=0 WHERE request_id=? AND active=1", (target,)
    ).rowcount
    if changed:
        book, qty = item
        db.execute("UPDATE books SET stock=stock+? WHERE book_id=?", (qty, book))
    reply = "CANCELLED" if changed else "NOT_ACTIVE"
    db.execute("INSERT INTO receipt VALUES (?,?,?)", (key, target, reply))
    return reply


def cancel(db, key, target):
    with write(db):
        return cancel_in_transaction(db, key, target)


def inventory(db):
    result = db.execute("""
        SELECT b.book_id, b.stock, SUM(r.active*r.qty)
        FROM books b JOIN reservations r USING(book_id)
        GROUP BY b.book_id, b.stock ORDER BY b.book_id
    """).fetchall()
    assert [stock + active for _, stock, active in result] == [6, 4]
    return result


def race(a, b):
    b.execute("PRAGMA busy_timeout=0")
    initial = inventory(b)
    print("before", initial)
    with write(a):
        reply = cancel_in_transaction(a, "C1", "K1")
        assert reply == "CANCELLED"
        assert inventory(b) == initial
        try:
            cancel(b, "C2", "K1")
        except sqlite3.OperationalError as exc:
            assert getattr(exc, "sqlite_errorname", None) == "SQLITE_BUSY" or str(exc) == "database is locked"
            assert not b.in_transaction
            print("B busy, sees", inventory(b))
        else:
            raise AssertionError("a second writer entered the transaction")
    print("A committed", reply, inventory(a))
    for key, expected in [("C2", "NOT_ACTIVE"), ("C1", "CANCELLED")]:
        reply = cancel(b, key, "K1")
        print("retry", key, reply, inventory(b))
        assert reply == expected and inventory(b) == [(1, 6, 0), (2, 1, 3)]
    try:
        cancel(b, "C1", "K2")
    except ValueError as exc:
        print("rejected", exc)
    else:
        raise AssertionError("reused key changed target")
    assert inventory(a) == [(1, 6, 0), (2, 1, 3)]
    assert a.execute("SELECT COUNT(*) FROM receipt").fetchone()[0] == 2


def current(db):
    return db.execute("SELECT gen FROM live WHERE id=1").fetchone()[0]


def publish(db, gen, text, interrupt=False):
    with write(db):
        old = db.execute("SELECT source FROM version WHERE gen=?", (gen,)).fetchone()
        if old:
            if old[0] != text:
                raise ValueError("changed CSV for a published version")
            return "unchanged"
        if gen != (current(db) or 0) + 1:
            raise ValueError("out of order")
        db.execute("INSERT INTO version VALUES (?,?)", (gen, text))
        rows = csv.reader(io.StringIO(text, newline=""), strict=True)
        if next(rows, None) != ["reservation", "book", "qty", "active"]:
            raise ValueError("bad header")
        seen = set()
        for index, (rid, book, qty, active) in enumerate(rows, 1):
            if (not re.fullmatch("K[1-9][0-9]*", rid) or book not in {"1", "2"}
                    or not re.fullmatch("[1-9]", qty) or active not in {"0", "1"}):
                raise ValueError("invalid row")
            seen.add(book)
            db.execute("INSERT INTO detail VALUES (?,?,?,?,?)",
                       (gen, rid, int(book), int(qty), int(active)))
            if interrupt and index == 2:
                raise InterruptedError("stopped after detail 2")
        if seen != {"1", "2"}:
            raise ValueError("missing book")
        db.execute("""
            INSERT INTO summary
            SELECT gen, book, SUM(active), SUM(active * qty)
            FROM detail WHERE gen=? GROUP BY gen, book
        """, (gen,))
        db.execute("UPDATE live SET gen=? WHERE id=1", (gen,))
    return "published"


def read_report(db, gen):
    details = db.execute(
        "SELECT rid,book,qty,active FROM detail WHERE gen=? ORDER BY rid", (gen,)
    ).fetchall()
    groups = db.execute(
        "SELECT book,n,qty FROM summary WHERE gen=? ORDER BY book", (gen,)
    ).fetchall()
    return details, groups


def check():
    with TemporaryDirectory() as folder:
        path = Path(folder) / "library.db"
        with closing(connect(path)) as a, closing(connect(path)) as b:
            initialize(a)
            publish(a, 1, V1)
            saved_gen = current(b)
            original = read_report(b, saved_gen)
            print("v1", original)
            assert original == ([("K1", 1, 2, 1), ("K2", 2, 1, 1), ("K3", 2, 2, 1)],
                                [(1, 1, 2), (2, 2, 3)])
            race(a, b)
            try:
                publish(a, 2, V2, interrupt=True)
            except InterruptedError as exc:
                print(exc, "live", current(b), "v2 rows", read_report(b, 2))
            else:
                raise AssertionError("expected interruption")
            assert current(b) == 1 and read_report(b, 2) == ([], [])
            assert b.execute("SELECT COUNT(*) FROM version").fetchone()[0] == 1
            publish(a, 2, V2)
            assert read_report(b, saved_gen) == original
            for gen, source in [(2, V2), (1, V1)]:
                status = publish(a, gen, source)
                assert status == "unchanged" and current(b) == 2
            try:
                publish(a, 2, V1)
            except ValueError as exc:
                print("rejected", exc)
            else:
                raise AssertionError("an old version was overwritten")
        with closing(connect(path)) as c:
            assert current(c) == 2 and read_report(c, 1) == original
            final = read_report(c, current(c))
            print("v2 after reopen", final)
            assert final == ([("K1", 1, 2, 0), ("K2", 2, 1, 1), ("K3", 2, 2, 1)],
                             [(1, 0, 0), (2, 2, 3)])
            assert [row[2] for row in inventory(c)] == [row[2] for row in final[1]]


if __name__ == "__main__":
    check()
