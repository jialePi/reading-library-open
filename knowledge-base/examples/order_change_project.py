"""One small project across refactor, feature, schema expansion, and rollback checks."""

import sqlite3


def legacy_amount(raw_qty):
    qty = int(raw_qty)
    if qty < 1 or qty > 100:
        raise ValueError("quantity")
    total = qty * 125
    if qty >= 10:
        total = total * 9 // 10
    return total


def parse_quantity(raw_qty):
    qty = int(raw_qty)
    if qty < 1 or qty > 100:
        raise ValueError("quantity")
    return qty


def price(qty, promo_code=None):
    total = qty * 125
    if qty >= 10:
        total = total * 9 // 10
    if promo_code is None:
        return total
    if promo_code != "SAVE5":
        raise ValueError("promo_code")
    return total * 95 // 100


def refactored_amount(raw_qty):
    return price(parse_quantity(raw_qty))


def database():
    db = sqlite3.connect(":memory:")
    db.execute("""CREATE TABLE orders (
        id TEXT PRIMARY KEY, quantity INTEGER NOT NULL,
        total_cents INTEGER NOT NULL CHECK(total_cents >= 0))""")
    return db


def expand_schema(db):
    db.execute("ALTER TABLE orders ADD COLUMN promo_code TEXT")


def submit_v1(db, order_id, raw_qty):
    qty = int(raw_qty)
    total = legacy_amount(raw_qty)
    with db:
        db.execute("INSERT INTO orders(id, quantity, total_cents) VALUES (?,?,?)",
                   (order_id, qty, total))
    return total


def submit_v2(db, order_id, raw_qty, promo_code=None, fail_after_insert=False):
    qty = parse_quantity(raw_qty)
    total = price(qty, promo_code)
    with db:
        db.execute("INSERT INTO orders(id, quantity, total_cents, promo_code) VALUES (?,?,?,?)",
                   (order_id, qty, total, promo_code))
        if fail_after_insert:
            raise RuntimeError("simulated failure")
    return total


def read_v1(db, order_id):
    return db.execute("SELECT quantity,total_cents FROM orders WHERE id=?", (order_id,)).fetchone()


def read_v2(db, order_id):
    return db.execute("SELECT quantity,total_cents,promo_code FROM orders WHERE id=?", (order_id,)).fetchone()


if __name__ == "__main__":
    db = database()
    submit_v1(db, "old", "10")
    expand_schema(db)
    submit_v2(db, "new", "11", "SAVE5")
    print({"old_reader_new_order": read_v1(db, "new"),
           "new_reader_old_order": read_v2(db, "old"),
           "new_reader_new_order": read_v2(db, "new")})
    db.close()
