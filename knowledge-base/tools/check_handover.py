"""Reproduce the handover examples using only the trusted project answers."""
from contextlib import closing
from fractions import Fraction
from pathlib import Path
import runpy
from secrets import token_bytes
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory

from project_checks import KB, block, need
from p1 import lab
import tiny_language
import tiny_vm


def booking(work, folder):
    source, sink = lab.setup(folder)
    steps = ["BOOK A 2", "BOOK B 1", "drop", "CANCEL C A", "sync", "sync", "sync"]
    states = []
    with closing(lab.connect(source)) as db, closing(lab.connect(sink)) as display:
        for step in steps:
            if step in ("drop", "sync"):
                lab.relay(source, sink, work["accept"], lose_ack=step == "drop")
            else:
                work["handle"](db, step, lambda: None)
            head = db.execute("SELECT id FROM outbox WHERE sent=0 ORDER BY rowid LIMIT 1").fetchone()
            states.append((db.execute("SELECT free FROM stock").fetchone()[0],
                           display.execute("SELECT free FROM stock").fetchone()[0], head and head[0]))
    need(states == [(1, 3, "A"), (0, 3, "A"), (0, 1, "A"), (2, 1, "A"),
                    (2, 1, "B"), (2, 0, "C"), (2, 2, None)], f"P1 {states}")


def weighting(work, folder):
    errors = [("A", 0), ("A", 0), ("A", 6), ("B", 10)]
    summarize = work["summarize"]
    need(summarize(errors) == (4, 6), "P2 缺测")
    for e in range(13):
        need(summarize(errors + [("C", e)]) == (Fraction(16+e, 5), Fraction(12+e, 3)), f"P2 e={e}")


def delivery(work, folder):
    for expr, error, output in [("false then 3 else 4/0", "runtime at character 37", ""),
                                ("true then 3 else 4/0", "", "7\n3\n"),
                                ("true then 3 else false", "type at character 15", "")]:
        text = f"print 7; print if {expr};"
        result = subprocess.run([sys.executable, KB / "examples/tiny_language.py", text],
                                text=True, capture_output=True, timeout=5)
        need(result.returncode == (2 if error else 0) and result.stdout == output and
             (result.stderr.startswith(error + ":") if error else not result.stderr), f"P3 {text}")
        tree = tiny_language.parse(text)
        trace = []
        try:
            tiny_language.check_types(tree)
            values = tiny_vm.execute(work["compile_tree"](tree), trace)
        except tiny_language.LanguageError as exc:
            need(error == f"{exc.phase} at character {exc.position}", "P3 阶段或位置")
            need(sum(row[1] == "PRINT" for row in trace) == int(exc.phase == "runtime"), "P3 输出次数")
        else:
            need(not error and values == [7, 3], "P3 执行结果")


def counting(work, folder):
    key = token_bytes(32)
    msg = dict(kid="K", actor="A", shelf="X", op="count", nonce="N", until=10)
    tag = work["sign"](key, msg)
    for revoke in (True, False):
        with closing(sqlite3.connect(":memory:", isolation_level=None)) as db:
            db.executescript("""
                CREATE TABLE grants(actor,shelf,PRIMARY KEY(actor,shelf));
                CREATE TABLE counts(shelf PRIMARY KEY,n);
                CREATE TABLE receipts(actor,nonce,shelf,PRIMARY KEY(actor,nonce));
                CREATE TABLE audit(result);
                INSERT INTO counts VALUES('X',0);
                INSERT INTO grants VALUES('A','X');
            """)
            expected = ["APPLIED", "DENIED" if revoke else "REPLAY", "REPLAY", "EXPIRED"]
            for now, status in zip((6, 7, 8, 10), expected):
                if revoke and now == 7:
                    db.execute("DELETE FROM grants")
                if revoke and now == 8:
                    db.execute("INSERT INTO grants VALUES('A','X')")
                need(work["apply"](db, {"K": ("A", key)}, msg, tag, now) == status, f"P4 t={now}")
            need([r[0] for r in db.execute("SELECT result FROM audit ORDER BY rowid")] == expected,
                 "P4 审计顺序")
            need(db.execute("SELECT n FROM counts").fetchall() == [(1,)] and
                 db.execute("SELECT COUNT(*) FROM receipts").fetchone() == (1,), "P4 次数与回执")


def availability(work, folder):
    events = [(0, "A", "R"), (1, "A", "W"), (5, "A", "F"), (6, "A", "F"), (7, "A", "R")]
    miss, hit = (None, 1000, False), (0, 2, False)
    for ttl, middle in [(5, [miss, miss]), (6, [hit, miss]), (7, [hit, (0, 2, True)])]:
        need(work["replay"](events, ttl) == [(0, 30, False), *middle, (1, 30, False)], f"P5 TTL={ttl}")


def policy(work, folder):
    for first in (False, True):
        result = work["rollout"]({(2, 1): "S", (1, 1): "R"}, [first, not first], 1, 3)
        need(result == (-2 if first else 5, 1, first), "P6 时间步")


def ledger(work, folder):
    prices = [(8, 8), (10, 10), (98, 9), (12, 8)]
    for fee, expected in [(2, (10, 0, 4, 0)), (3, (100, 0, 0, 1))]:
        rows = work["backtest"](prices, fee)
        need((*rows[-1][:2], sum(r[3] for r in rows), sum(r[4] for r in rows)) == expected,
             f"P6 fee={fee}")


if __name__ == "__main__":
    for name, check in [("P1", booking), ("P2", weighting), ("P3", delivery), ("P4", counting),
                        ("P5", availability), ("P6-rl", policy), ("P6-book", ledger)]:
        with TemporaryDirectory() as tmp:
            path = Path(tmp, "answer.py")
            path.write_text(block(name), encoding="utf-8")
            check(runpy.run_path(str(path)), tmp)
            print("PASS 交接", name)
