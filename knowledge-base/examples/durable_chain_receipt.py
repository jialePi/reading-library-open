"""Single-worker, trusted-snapshot delivery lesson; not a Bitcoin node or shipping service."""

import argparse
from contextlib import contextmanager
import json
import sqlite3
import sys


@contextmanager
def connect(path):
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    try:
        yield db
        db.commit()
    except BaseException:
        db.rollback()
        raise
    finally:
        db.close()


def setup(local, external, order_id, txid, threshold):
    if not order_id or not txid or type(threshold) is not int or threshold < 1:
        raise ValueError("order, txid and positive integer threshold required")
    with connect(local) as db:
        db.execute("""CREATE TABLE IF NOT EXISTS orders (
            order_id TEXT PRIMARY KEY, txid TEXT NOT NULL, threshold INTEGER NOT NULL,
            observation_seq INTEGER NOT NULL DEFAULT -1, chain_json TEXT,
            intent INTEGER NOT NULL DEFAULT 0, recorded_delivery INTEGER NOT NULL DEFAULT 0)""")
        db.execute("INSERT OR IGNORE INTO orders(order_id,txid,threshold) VALUES (?,?,?)",
                   (order_id, txid, threshold))
        row = db.execute("SELECT txid,threshold FROM orders WHERE order_id=?", (order_id,)).fetchone()
        if (row["txid"], row["threshold"]) != (txid, threshold):
            raise ValueError("order configuration changed")
    with connect(external) as db:
        db.execute("""CREATE TABLE IF NOT EXISTS deliveries (
            order_id TEXT PRIMARY KEY, txid TEXT NOT NULL)""")


def canonical_chain(value):
    if type(value) is not list:
        raise ValueError("complete branch must be a list")
    blocks = []
    ids, txids = set(), set()
    for block in value:
        if type(block) is not dict or set(block) != {"id", "txids"}:
            raise ValueError("block needs id and txids")
        block_id, block_txids = block["id"], block["txids"]
        if type(block_id) is not str or not block_id or block_id in ids:
            raise ValueError("duplicate/empty block id")
        if type(block_txids) is not list or any(type(t) is not str or not t for t in block_txids):
            raise ValueError("txids must be nonempty strings")
        for txid in block_txids:
            if txid in txids:
                raise ValueError("duplicate transaction in branch")
            txids.add(txid)
        ids.add(block_id)
        blocks.append({"id": block_id, "txids": block_txids})
    return json.dumps(blocks, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def row_for(db, order_id):
    row = db.execute("SELECT * FROM orders WHERE order_id=?", (order_id,)).fetchone()
    if row is None:
        raise ValueError("unknown order")
    return row


def view(row):
    chain = json.loads(row["chain_json"]) if row["chain_json"] is not None else []
    positions = [i for i, b in enumerate(chain) if row["txid"] in b["txids"]]
    depth = len(chain) - positions[0] if positions else 0
    eligible = depth >= row["threshold"]
    delivered = bool(row["recorded_delivery"])
    return {"observation_seq": row["observation_seq"],
            "tip": chain[-1]["id"] if chain else None, "depth": depth,
            "eligible": eligible, "intent": bool(row["intent"]),
            "recorded_delivery": delivered, "review_required": delivered and not eligible}


def observe(local, order_id, seq, chain):
    if type(seq) is not int or seq < 0:
        raise ValueError("nonnegative trusted observation sequence required")
    payload = canonical_chain(chain)
    with connect(local) as db:
        row = row_for(db, order_id)
        if seq < row["observation_seq"]:
            return {"action": "stale_ignored", **view(row)}
        if seq == row["observation_seq"]:
            if payload != row["chain_json"]:
                raise ValueError("same sequence conflicts with saved snapshot")
            return {"action": "duplicate_ignored", **view(row)}
        db.execute("UPDATE orders SET observation_seq=?,chain_json=? WHERE order_id=?",
                   (seq, payload, order_id))
        return {"action": "stored", **view(row_for(db, order_id))}


def external_delivery(external, order_id, txid):
    with connect(external) as db:
        row = db.execute("SELECT txid FROM deliveries WHERE order_id=?", (order_id,)).fetchone()
        if row is not None:
            if row["txid"] != txid:
                raise ValueError("external idempotency-key payload mismatch")
            return "existing"
        db.execute("INSERT INTO deliveries(order_id,txid) VALUES (?,?)", (order_id, txid))
        return "created"


def dispatch(local, external, order_id, crash_at=None):
    if crash_at not in (None, "after_intent", "after_effect"):
        raise ValueError("unknown crash point")
    with connect(local) as db:
        row = row_for(db, order_id)
        if row["recorded_delivery"]:
            return {"action": "already_recorded", **view(row)}
        txid = row["txid"]
    # First reconcile an external result that survived an earlier lost acknowledgement.
    with connect(external) as db:
        effect = db.execute("SELECT txid FROM deliveries WHERE order_id=?", (order_id,)).fetchone()
    if effect is not None:
        if effect["txid"] != txid:
            raise ValueError("external idempotency-key payload mismatch")
        with connect(local) as db:
            db.execute("UPDATE orders SET recorded_delivery=1 WHERE order_id=?", (order_id,))
            return {"action": "reconciled", **view(row_for(db, order_id))}
    with connect(local) as db:
        row = row_for(db, order_id)
        if not view(row)["eligible"]:
            return {"action": "deferred", **view(row)}
        db.execute("UPDATE orders SET intent=1 WHERE order_id=?", (order_id,))
    if crash_at == "after_intent":
        raise SystemExit(23)
    effect_action = external_delivery(external, order_id, txid)
    if crash_at == "after_effect":
        raise SystemExit(24)
    with connect(local) as db:
        db.execute("UPDATE orders SET recorded_delivery=1 WHERE order_id=?", (order_id,))
        return {"action": effect_action, **view(row_for(db, order_id))}


def status(local, external, order_id):
    with connect(local) as db:
        result = view(row_for(db, order_id))
    with connect(external) as db:
        result["external_delivery_count"] = db.execute(
            "SELECT count(*) FROM deliveries WHERE order_id=?", (order_id,)).fetchone()[0]
    return result


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("command", choices=("init", "observe", "dispatch", "show"))
    ap.add_argument("--local", required=True)
    ap.add_argument("--external", required=True)
    ap.add_argument("--order", required=True)
    ap.add_argument("--txid")
    ap.add_argument("--threshold", type=int, default=2)
    ap.add_argument("--seq", type=int)
    ap.add_argument("--chain")
    ap.add_argument("--crash-at", choices=("after_intent", "after_effect"))
    a = ap.parse_args()
    try:
        if a.command == "init":
            setup(a.local, a.external, a.order, a.txid, a.threshold)
            result = {"action": "initialized", **status(a.local, a.external, a.order)}
        elif a.command == "observe":
            if a.seq is None or a.chain is None:
                raise ValueError("observe needs --seq and --chain")
            result = observe(a.local, a.order, a.seq, json.loads(a.chain))
        elif a.command == "dispatch":
            result = dispatch(a.local, a.external, a.order, a.crash_at)
        else:
            result = status(a.local, a.external, a.order)
        print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    except (ValueError, sqlite3.Error, json.JSONDecodeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise SystemExit(2)


if __name__ == "__main__":
    main()
