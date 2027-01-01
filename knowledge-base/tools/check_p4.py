"""P4 synthetic local checks. All test keys and databases are ephemeral."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
import hmac
from pathlib import Path
from secrets import token_bytes
import sqlite3
from tempfile import TemporaryDirectory
from threading import Barrier

from project_checks import fails, need, run


def connect(path):
    return sqlite3.connect(path, isolation_level=None, timeout=5)


def check(w, verbose=False):
    encode, sign, apply = (w[name] for name in ("encode", "sign", "apply"))
    key = token_bytes(32)
    keys = {"k": ("A", key), "k2": ("A", token_bytes(32)), "kb": ("B", token_bytes(32))}
    msg = dict(kid="k", actor="A", shelf="X", op="count", nonce="N", until=10)
    raw = b'library.v1:["k","A","X","count","N",10]'
    tag = hmac.digest(key, raw, "sha256")
    need(encode(dict(reversed(list(msg.items())))) == raw and sign(key, msg) == tag, "编码或 MAC")
    for extra in ({"extra":1}, {"until":True}, {"nonce":""}, {"nonce":"a"*17},
                  {"until":-1}, {"until":1000001}, {"shelf":"中"}, {"op":"other"}):
        fails(encode, msg | extra)
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / "lab.db"
        with closing(connect(path)) as db:
            db.executescript("""
                CREATE TABLE grants(actor,shelf,PRIMARY KEY(actor,shelf));
                CREATE TABLE counts(shelf PRIMARY KEY,n);
                CREATE TABLE receipts(actor,nonce,shelf,PRIMARY KEY(actor,nonce));
                CREATE TABLE audit(result);
                INSERT INTO counts VALUES('X',0),('Y',0);
                INSERT INTO grants VALUES('A','X'),('A','Y'),('B','X');
            """)
            log = []

            def call(expected, m=msg, signature=tag, now=9, registry=keys):
                got = apply(db, registry, m, signature, now)
                need(got == expected and not db.in_transaction, f"应为 {expected}，实际 {got}")
                log.append(got)
                if verbose:
                    print(got, list(db.execute("SELECT * FROM counts ORDER BY shelf")))

            call("INVALID", msg | {"shelf":"Y"})
            bad = msg | {"actor":"B"}
            call("INVALID", bad, sign(key, bad))
            call("INVALID", signature=None)
            call("INVALID", msg | {"until":True})
            call("EXPIRED", now=10)
            db.execute("DELETE FROM grants WHERE actor='A' AND shelf='X'")
            call("DENIED")
            db.execute("INSERT INTO grants VALUES('A','X')")
            call("APPLIED")
            call("REPLAY")
            other = msg | {"shelf":"Y"}
            call("CONFLICT", other, sign(key, other))
            rotated = msg | {"kid":"k2", "until":20}
            call("REPLAY", rotated, sign(keys["k2"][1], rotated))
            call("INVALID", registry={})
            db.execute("DELETE FROM grants WHERE actor='A'")
            call("DENIED")
            need([r[0] for r in db.execute("SELECT result FROM audit ORDER BY rowid")] == log, "审计顺序")
            db.execute("""CREATE TEMP TRIGGER stop BEFORE INSERT ON audit
                          BEGIN SELECT RAISE(ABORT,'audit-write'); END""")
            b = msg | {"kid":"kb", "actor":"B"}
            btag = sign(keys["kb"][1], b)
            fails(apply, db, keys, b, btag, 9, error=sqlite3.IntegrityError)
            need(not db.in_transaction and list(db.execute("SELECT * FROM receipts")) == [("A","N","X")],
                 "审计失败必须整笔回滚")
        gate = Barrier(2, timeout=6)

        def write(_):
            with closing(connect(path)) as db:
                gate.wait()
                return apply(db, keys, b, btag, 9)

        with ThreadPoolExecutor(max_workers=2) as pool:
            need(sorted(pool.map(write, range(2))) == ["APPLIED","REPLAY"], "双连接争用")
        with closing(connect(path)) as db:
            need(apply(db, keys, b, btag, 9) == "REPLAY", "重开重试")
            need(dict(db.execute("SELECT * FROM counts")) == {"X":2,"Y":0}, "核对盘点次数")
            need(db.execute("SELECT count(*) FROM audit").fetchone() == (len(log)+3,), "审计缺失")
    return "消息契约、执行时撤销、密钥轮换、双写、回滚与重开"


if __name__ == "__main__":
    run("P4", check, lambda w: check(w, True), [
        ('now >= msg["until"]', 'now > msg["until"]'),
        ("if not allowed:", "if False:"),
        ('else "CONFLICT"', 'else "REPLAY"'),
        ("pair[0] != actor", "False"),
    ])
