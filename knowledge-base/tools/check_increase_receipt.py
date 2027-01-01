"""第 151 篇独立改题。在临时数据库里验证重复增量、提交后中断和回执。

只演示同一写库的本机业务契约。教学密钥是公开的。不要与设置配额示例共用数据库。
"""
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
import hmac
import multiprocessing
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "examples"))
from authenticated_command import Packet, message_bytes
from persistent_authenticated_command import PersistentReceiver, connect

KEYS = {"old": b"public-teaching-example-v1", "new": b"public-teaching-example-v2"}


def encode(p):
    # The existing length-delimited fields are reused. In this operation limit means delta.
    data = message_bytes(p.key_id, p.sequence, p.target, p.limit)
    if p.limit < 1 or p.sequence >= 2**63:
        raise ValueError("expected delta 1..100 and a positive signed SQLite sequence")
    return b"increase-v1\0" + data


def issue(sequence, delta, key="old", target="alice"):
    p = Packet(key, sequence, target, delta, b"")
    return replace(p, tag=hmac.digest(KEYS[key], encode(p), "sha256"))


def apply(db, packet):
    try:
        data = encode(packet)
    except (TypeError, AttributeError, ValueError):
        return "FORMAT", None
    key = db.execute("SELECT principal, secret FROM keys WHERE key_id=? AND active=1",
                     (packet.key_id,)).fetchone()
    if key is None:
        return "KEY", None
    principal, secret = key
    if not isinstance(packet.tag, bytes) or not hmac.compare_digest(
            hmac.digest(secret, data, "sha256"), packet.tag):
        return "AUTH", None
    if principal != packet.target:
        return "DENIED", None

    # Only an authorized request may read a receipt. Rotation preserves the principal.
    number, delta = packet.sequence, packet.limit
    saved = db.execute("SELECT delta, result FROM receipts WHERE principal=? AND seq=?",
                       (principal, number)).fetchone()
    if saved:
        return ("RECEIPT", saved[1]) if saved[0] == delta else ("CONFLICT", None)
    high, quota = db.execute("SELECT highest_sequence, quota_limit FROM principals WHERE principal=?",
                             (principal,)).fetchone()
    if number <= high:
        return "STALE", None
    if quota + delta > 100:
        return "LIMIT", None
    result = quota + delta
    db.execute("UPDATE principals SET highest_sequence=?, quota_limit=? WHERE principal=?",
               (number, result, principal))
    db.execute("INSERT INTO receipts VALUES(?,?,?,?)", (principal, number, delta, result))
    return "APPLIED", result


def deliver(path, packet, interrupt=False):
    db = connect(path)
    try:
        db.execute("BEGIN IMMEDIATE")
        status, result = apply(db, packet)
        db.commit()
        if interrupt and status == "APPLIED":
            os._exit(74)  # Child only. Simulate loss of the acknowledgement.
        return status, result
    finally:
        db.close()


def check(path):
    receiver = PersistentReceiver(path)
    receiver.provision("old", "alice", KEYS["old"])
    db = connect(path)
    try:
        db.execute("CREATE TABLE receipts(principal TEXT, seq INTEGER, delta INTEGER, "
                   "result INTEGER, PRIMARY KEY(principal, seq))")
        db.execute("UPDATE principals SET quota_limit=7 WHERE principal='alice'")

        def state():
            return db.execute("SELECT highest_sequence, quota_limit, (SELECT count(*) FROM receipts) "
                              "FROM principals WHERE principal='alice'").fetchone()

        initial = state()
        assert initial == (0, 7, 0)
        first = issue(2, 3)
        context = multiprocessing.get_context("spawn")
        worker = context.Process(target=deliver, args=(path, first, True))
        worker.start()
        worker.join(15)
        if worker.is_alive():
            worker.terminate()
            worker.join()
            raise TimeoutError("worker did not stop")
        assert worker.exitcode == 74
        committed = state()
        assert committed == (2, 10, 1)
        assert deliver(path, first) == ("RECEIPT", 10)
        assert deliver(path, issue(2, 4)) == ("CONFLICT", None)
        receiver.rotate("old", "new", KEYS["new"])
        assert deliver(path, first) == ("KEY", None)
        assert deliver(path, issue(2, 3, "new")) == ("RECEIPT", 10)
        assert deliver(path, issue(1, 1, "new")) == ("STALE", None)
        assert deliver(path, issue(4, 1, "new", "bob")) == ("DENIED", None)
        second = issue(4, 1, "new")
        assert deliver(path, replace(second, limit=2)) == ("AUTH", None)
        assert deliver(path, replace(second, limit=0)) == ("FORMAT", None)
        assert deliver(path, issue(4, 100, "new")) == ("LIMIT", None)
        assert state() == committed
        with ProcessPoolExecutor(4, mp_context=context) as pool:
            results = list(pool.map(deliver, [path] * 24, [second] * 24))
        assert results.count(("APPLIED", 11)) == 1
        assert results.count(("RECEIPT", 11)) == 23
        assert deliver(path, issue(2, 3, "new")) == ("RECEIPT", 10)
        assert state() == (4, 11, 2)
        print("PASS (最高序号, 配额, 回执数)", initial, "→", committed, "→", state())
    finally:
        db.close()


if __name__ == "__main__":
    with TemporaryDirectory() as directory:
        check(Path(directory) / "quota.db")
