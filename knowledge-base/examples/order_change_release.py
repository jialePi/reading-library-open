"""Second bounded order change: a separate v3 writer against a shared file database."""

import argparse
import json
import sqlite3

import order_change_project as old


def connect(path):
    db = sqlite3.connect(path, timeout=5)
    db.execute("PRAGMA busy_timeout=5000")
    return db


def create_v1_schema(db):
    db.execute("""CREATE TABLE orders (
        id TEXT PRIMARY KEY, quantity INTEGER NOT NULL,
        total_cents INTEGER NOT NULL CHECK(total_cents >= 0))""")
    db.commit()


def price_v3(qty, promo_code=None):
    if promo_code == "EARLY50":
        if not 1 <= qty <= 9:
            raise ValueError("EARLY50 only applies to quantity 1..9")
        return qty * 125 - 50
    return old.price(qty, promo_code)


def submit_v3(db, order_id, raw_qty, promo_code=None, fail_after_insert=False):
    qty = old.parse_quantity(raw_qty)
    total = price_v3(qty, promo_code)
    with db:
        db.execute("INSERT INTO orders(id,quantity,total_cents,promo_code) VALUES(?,?,?,?)",
                   (order_id, qty, total, promo_code))
        if fail_after_insert:
            raise RuntimeError("controlled post-insert failure")
    return total


def run(path, action, order_id=None, raw_qty=None, promo_code=None, fail_after_insert=False):
    db = connect(path)
    try:
        if action == "create_v1_schema":
            create_v1_schema(db)
            return {"status": "created_v1_schema"}
        if action == "expand":
            old.expand_schema(db)
            db.commit()
            return {"status": "expanded"}
        if action == "v1_write":
            amount = old.submit_v1(db, order_id, raw_qty)
        elif action == "v2_write":
            amount = old.submit_v2(db, order_id, raw_qty, promo_code,
                                   fail_after_insert=fail_after_insert)
        elif action == "v3_write":
            amount = submit_v3(db, order_id, raw_qty, promo_code,
                               fail_after_insert=fail_after_insert)
        elif action == "v1_read":
            return {"row": old.read_v1(db, order_id)}
        elif action in ("v2_read", "v3_read"):
            return {"row": old.read_v2(db, order_id)}
        else:
            raise ValueError("unknown action")
        return {"amount_cents": amount, "status": "written"}
    finally:
        db.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--db", required=True)
    parser.add_argument("--action", required=True)
    parser.add_argument("--order-id")
    parser.add_argument("--raw-qty")
    parser.add_argument("--promo-code")
    parser.add_argument("--fail-after-insert", action="store_true")
    args = parser.parse_args()
    try:
        result = run(args.db, args.action, args.order_id, args.raw_qty,
                     args.promo_code, args.fail_after_insert)
    except (ValueError, sqlite3.Error, RuntimeError) as exc:
        print(json.dumps({"error": type(exc).__name__, "message": str(exc)}), flush=True)
        raise SystemExit(2)
    print(json.dumps(result), flush=True)


if __name__ == "__main__":
    main()
