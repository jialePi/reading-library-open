"""One fictional worksheet, two SQLite files, no printer or network."""
import multiprocessing
import sqlite3
import tempfile
from contextlib import closing, contextmanager
from pathlib import Path


# Each branch in this exercise contains exactly one of these records.
RECORDS = {
    "x": ("K", "Q", "studio", 6),
    "y": ("K", "Q", "garden", 6),
    "z": ("K", "Q", "studio", 6),
}
REQUEST = ("K", "Q", "studio", 6)
JOB = ("K", "Q", "map")
REPORTS = [(1, "x"), (2, "x-"), (3, "y-"), (2, "x-"),
           (4, "z"), (5, "z-"), (5, "z-")]


@contextmanager
def connect(path):
    with closing(sqlite3.connect(path)) as db, db:
        yield db


def setup(local, printer):
    with connect(local) as db:
        db.execute("CREATE TABLE snapshots(seq INTEGER PRIMARY KEY, branch TEXT)")
        db.execute("CREATE TABLE attempts(seq INTEGER PRIMARY KEY, proof TEXT)")
        db.execute("CREATE TABLE receipts(job TEXT PRIMARY KEY, proof TEXT)")
    with connect(printer) as db:
        db.execute("CREATE TABLE pages(job TEXT PRIMARY KEY, owner TEXT, item TEXT, proof TEXT)")


def observe(local, seq, branch):
    with connect(local) as db:
        last = db.execute("SELECT * FROM snapshots ORDER BY seq DESC LIMIT 1").fetchone()
        if last and seq < last[0]:
            return "stale"
        if last and seq == last[0]:
            if last[1] != branch:
                raise ValueError("conflicting observation")
            return "duplicate"
        db.execute("INSERT INTO snapshots VALUES(?,?)", (seq, branch))
        return "stored"


def current(db):
    seq, branch = db.execute("SELECT * FROM snapshots ORDER BY seq DESC LIMIT 1").fetchone()
    for offset, record in enumerate(branch):
        if record != "-" and RECORDS[record] == REQUEST:
            return seq, record, len(branch) - offset
    return seq, None, 0


def lookup(db, job):
    row = db.execute("SELECT * FROM pages WHERE job=?", (job[0],)).fetchone()
    if row and row[:3] != job:
        raise ValueError("different work under the same job number")
    return row[3] if row else None


def deliver(printer, job, proof):
    with connect(printer) as db:
        db.execute("BEGIN IMMEDIATE")
        previous = lookup(db, job)
        if previous:
            return previous
        db.execute("INSERT INTO pages VALUES(?,?,?,?)", (*job, proof))
        return proof


def recover(local, printer, crash=None):
    with connect(local) as db:
        seq, record, depth = current(db)
        if db.execute("SELECT 1 FROM receipts").fetchone():
            return "known"
        pending = db.execute("SELECT 1 FROM attempts").fetchone()

    proof = None
    if pending:
        # This read cannot create a page, even after an observation has changed.
        with connect(printer) as db:
            proof = lookup(db, JOB)
    if proof:
        action = "reconciled"
    else:
        if depth < 2:
            return "wait"
        with connect(local) as db:
            db.execute("INSERT OR IGNORE INTO attempts VALUES(?,?)", (seq, record))
        if crash == "before":
            raise SystemExit(71)
        proof = deliver(printer, JOB, record)
        if crash == "after":
            raise SystemExit(72)
        action = "issued"

    with connect(local) as db:
        db.execute("INSERT INTO receipts VALUES(?,?)", (JOB[0], proof))
    return action


def inspect(local, printer):
    with connect(local) as db:
        seq, _, depth = current(db)
        attempts = db.execute("SELECT proof FROM attempts ORDER BY seq").fetchall()
        receipt = db.execute("SELECT proof FROM receipts").fetchone()
    with connect(printer) as db:
        pages = db.execute("SELECT * FROM pages").fetchall()
    confirmed = receipt[0] if receipt else "-"
    page = pages[0][3] if pages else "-"
    if pages and pages != [(*JOB, page)]:
        raise AssertionError(pages)
    return (seq, depth, "".join(a[0] for a in attempts) or "-",
            confirmed, page, bool(receipt) and depth < 2)


def run(folder, crash):
    local, printer = folder / "desk.db", folder / "printer.db"
    setup(local, printer)
    after = crash == "after"
    first_page = "x" if after else "-"
    final_proof = "x" if after else "z"
    final_attempts = "x" if after else "xz"
    # (last sequence, matching depth, attempts, receipt, page, review needed)
    missing = (3, 0, "x", first_page, first_page, after)
    done = (5, 2, final_attempts, final_proof, final_proof, False)
    expected = [
        ("wait", (1, 1, "-", "-", "-", False)),
        ("interrupted", (2, 2, "x", "-", first_page, False)),
        ("reconciled" if after else "wait", missing),
        ("stale", missing),
        ("known" if after else "wait", (4, 1, "x", first_page, first_page, after)),
        ("known" if after else "issued", done),
        ("duplicate", done),
    ]
    print("中断位置", "制图室提交后" if after else "调用制图室前")
    print("步 动作 采用序号 匹配深度 attempts receipt page 需复查")
    for step, (seq, branch) in enumerate(REPORTS, 1):
        action = observe(local, seq, branch)
        if step == 2:
            child = multiprocessing.get_context("spawn").Process(
                target=recover, args=(local, printer, crash))
            child.start()
            child.join()
            if child.exitcode != (72 if after else 71):
                raise RuntimeError(f"unexpected exit {child.exitcode}")
            action = "interrupted"
        elif action == "stored":
            action = recover(local, printer)
        state = inspect(local, printer)
        print(step, action, *state)
        if (action, state) != expected[step - 1]:
            raise AssertionError(expected[step - 1])

    # Independently exercise printer-side deduplication on a late repeat.
    if deliver(printer, JOB, "z") != final_proof or inspect(local, printer) != done:
        raise AssertionError("duplicate changed the receipt or page")


if __name__ == "__main__":
    for failure in ("after", "before"):
        with tempfile.TemporaryDirectory() as directory:
            run(Path(directory), failure)
    print("两轮核对通过。每轮只发一份，首次依据分别为 x 和 z。")
