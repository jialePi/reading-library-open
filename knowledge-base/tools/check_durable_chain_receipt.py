"""Exercise distinct process lifetimes and independently inspect both SQLite ledgers."""

import json
import sqlite3
import subprocess
import sys
import tempfile
from contextlib import closing
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PROGRAM = ROOT / "examples" / "durable_chain_receipt.py"


def block(block_id, *txids):
    return {"id": block_id, "txids": list(txids)}


def run(local, external, order, command, *args, code=0):
    p = subprocess.run([sys.executable, str(PROGRAM), command, "--local", str(local),
                        "--external", str(external), "--order", order, *map(str, args)],
                       capture_output=True, text=True)
    assert p.returncode == code, (command, p.returncode, p.stdout, p.stderr)
    return json.loads(p.stdout) if code == 0 else p.stderr


def observe(local, external, order, seq, chain, code=0):
    return run(local, external, order, "observe", "--seq", seq,
               "--chain", json.dumps(chain), code=code)


def counts(local, external, order):
    with closing(sqlite3.connect(local)) as db:
        local_row = db.execute("SELECT observation_seq,intent,recorded_delivery FROM orders WHERE order_id=?",
                               (order,)).fetchone()
    with closing(sqlite3.connect(external)) as db:
        external_count = db.execute("SELECT count(*) FROM deliveries WHERE order_id=?", (order,)).fetchone()[0]
    return (*local_row, external_count)


def main():
    a1 = [block("A1", "pay")]
    a2 = a1 + [block("A2")]
    b3 = [block("B1", "conflict"), block("B2"), block("B3")]
    c4 = [block("C1"), block("C2"), block("C3", "pay"), block("C4")]
    results = []
    with tempfile.TemporaryDirectory() as tmp:
        local, external = Path(tmp) / "receiver.sqlite", Path(tmp) / "warehouse.sqlite"
        init = run(local, external, "order-7", "init", "--txid", "pay", "--threshold", 2)
        assert init["external_delivery_count"] == 0
        assert observe(local, external, "order-7", 1, a1)["depth"] == 1
        assert run(local, external, "order-7", "dispatch")["action"] == "deferred"
        results.append(observe(local, external, "order-7", 2, a2))
        assert run(local, external, "order-7", "dispatch", "--crash-at", "after_intent", code=23) == ""
        assert counts(local, external, "order-7") == (2, 1, 0, 0)
        results.append(observe(local, external, "order-7", 3, b3))
        assert observe(local, external, "order-7", 2, a2)["action"] == "stale_ignored"
        assert run(local, external, "order-7", "dispatch")["action"] == "deferred"
        assert counts(local, external, "order-7") == (3, 1, 0, 0)
        results.append(observe(local, external, "order-7", 4, c4))
        assert run(local, external, "order-7", "dispatch", "--crash-at", "after_effect", code=24) == ""
        assert counts(local, external, "order-7") == (4, 1, 0, 1)
        results.append(observe(local, external, "order-7", 5, b3))
        recovered = run(local, external, "order-7", "dispatch")
        assert recovered["action"] == "reconciled" and recovered["review_required"]
        assert counts(local, external, "order-7") == (5, 1, 1, 1)
        assert run(local, external, "order-7", "dispatch")["action"] == "already_recorded"
        assert observe(local, external, "order-7", 5, b3)["action"] == "duplicate_ignored"
        assert "conflicts" in observe(local, external, "order-7", 5, c4, code=2)
        assert "duplicate transaction" in observe(local, external, "order-7", 6,
                                                     [block("bad", "pay", "pay")], code=2)
        assert counts(local, external, "order-7") == (5, 1, 1, 1)
        restored = observe(local, external, "order-7", 6, c4)
        assert not restored["review_required"] and restored["recorded_delivery"]
        assert counts(local, external, "order-7") == (6, 1, 1, 1)
        results.extend((recovered, restored))
        # Separate order: lost acknowledgement without an intervening reorg.
        run(local, external, "order-8", "init", "--txid", "other", "--threshold", 1)
        observe(local, external, "order-8", 1, [block("X1", "other")])
        run(local, external, "order-8", "dispatch", "--crash-at", "after_effect", code=24)
        assert run(local, external, "order-8", "dispatch")["action"] == "reconciled"
        assert counts(local, external, "order-8") == (1, 1, 1, 1)
        assert "changed" in run(local, external, "order-8", "init", "--txid", "wrong", code=2)
    output = {"order_7_trace": results, "order_7_final": {"local_seq": 6,
              "intent": True, "recorded_delivery": True, "external_delivery_count": 1},
              "order_8_lost_ack_recovered": True}
    if '--trace' in sys.argv:
        print(json.dumps(output, ensure_ascii=False, indent=2))
    print("PASS durable chain receipt: separate processes, stale/conflicting snapshots, two crash windows, reorg review, one external effect")


if __name__ == "__main__":
    main()
