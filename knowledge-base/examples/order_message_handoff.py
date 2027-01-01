"""Two local SQLite services model request uncertainty and repeated message delivery."""

import json
import sqlite3


def order_database(path=":memory:"):
    order = sqlite3.connect(path)
    order.executescript("""
        CREATE TABLE IF NOT EXISTS requests(key TEXT PRIMARY KEY, amount INTEGER NOT NULL CHECK(amount > 0),
                              state TEXT NOT NULL CHECK(state IN ('PENDING','CONFIRMED')));
        CREATE TABLE IF NOT EXISTS outbox(event_id TEXT PRIMARY KEY, request_key TEXT NOT NULL UNIQUE,
                            amount INTEGER NOT NULL, sent INTEGER NOT NULL DEFAULT 0);
    """)
    return order


def receiver_database(path=":memory:"):
    receiver = sqlite3.connect(path)
    receiver.executescript("""
        CREATE TABLE IF NOT EXISTS inbox(event_id TEXT PRIMARY KEY, request_key TEXT NOT NULL,
                                        amount INTEGER NOT NULL CHECK(amount > 0));
        CREATE TABLE IF NOT EXISTS charges(request_key TEXT PRIMARY KEY, amount INTEGER NOT NULL);
    """)
    return receiver


def databases():
    order = order_database()
    receiver = receiver_database()
    return order, receiver


def submit(order, key, amount, fail_before_commit=False):
    if not key or not isinstance(amount, int) or amount <= 0:
        raise ValueError("invalid request")
    old = order.execute("SELECT amount, state FROM requests WHERE key=?", (key,)).fetchone()
    if old is not None:
        if old[0] != amount:
            raise ValueError("same key, different amount")
        return old[1]
    try:
        with order:
            order.execute("INSERT INTO requests VALUES (?, ?, 'PENDING')", (key, amount))
            order.execute("INSERT INTO outbox(event_id,request_key,amount) VALUES (?,?,?)",
                          ("event:" + key, key, amount))
            if fail_before_commit:
                raise RuntimeError("simulated local failure")
    except sqlite3.IntegrityError:
        # A concurrent caller must re-read after conflict; this local demo uses one connection.
        raise
    return "PENDING"


def status(order, key):
    row = order.execute("SELECT amount,state FROM requests WHERE key=?", (key,)).fetchone()
    return None if row is None else {"amount": row[0], "state": row[1]}


def event_for(order, key):
    row = order.execute("SELECT event_id,request_key,amount,sent FROM outbox WHERE request_key=?",
                        (key,)).fetchone()
    if row is None:
        raise KeyError(key)
    return {"event_id": row[0], "request_key": row[1], "amount": row[2], "sent": bool(row[3])}


def receive(receiver, event_id, key, amount):
    if not event_id or not key or not isinstance(amount, int) or amount <= 0:
        raise ValueError("invalid event")
    with receiver:
        # Elect the writer before the read. Two publishers can otherwise both
        # see a missing row and the second insert fails instead of deduplicating.
        receiver.execute("BEGIN IMMEDIATE")
        seen = receiver.execute("SELECT request_key,amount FROM inbox WHERE event_id=?",
                                (event_id,)).fetchone()
        if seen:
            if seen != (key, amount):
                raise ValueError("same event id, different payload")
            return "duplicate"
        receiver.execute("INSERT INTO inbox VALUES (?,?,?)", (event_id, key, amount))
        receiver.execute("INSERT INTO charges VALUES (?,?)", (key, amount))
    return "applied"


def confirm(order, event_id):
    with order:
        order.execute("BEGIN IMMEDIATE")
        row = order.execute("SELECT request_key,sent FROM outbox WHERE event_id=?",
                            (event_id,)).fetchone()
        if row is None:
            raise KeyError(event_id)
        if row[1]:
            return "already_confirmed"
        order.execute("UPDATE outbox SET sent=1 WHERE event_id=?", (event_id,))
        order.execute("UPDATE requests SET state='CONFIRMED' WHERE key=?", (row[0],))
    return "confirmed"


def deliver(order, receiver, key, lose_ack=False):
    event = event_for(order, key)
    if event["sent"]:
        return "already_confirmed"
    receive(receiver, event["event_id"], key, event["amount"])
    # Model a lost acknowledgement after the receiver committed.
    if lose_ack:
        return "ack_lost"
    return confirm(order, event["event_id"])


def demonstration():
    order, receiver = databases()
    submit(order, "req-7", 25)
    after_client_timeout = status(order, "req-7")
    first_delivery = deliver(order, receiver, "req-7", lose_ack=True)
    after_lost_ack = status(order, "req-7")
    second_delivery = deliver(order, receiver, "req-7")
    charges = receiver.execute("SELECT request_key,amount FROM charges").fetchall()
    result = {"client_timeout_query": after_client_timeout,
              "first_delivery": first_delivery, "after_lost_ack_query": after_lost_ack,
              "second_delivery": second_delivery, "final_query": status(order, "req-7"),
              "charges": charges}
    order.close();receiver.close()
    return result


if __name__ == "__main__":
    print(json.dumps(demonstration(), ensure_ascii=False, indent=2))
