"""Exercise each transaction boundary in the two-service teaching model."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "examples"))
import order_message_handoff as handoff


def check():
    order, receiver = handoff.databases()
    try:
        try:
            handoff.submit(order, "failed", 9, fail_before_commit=True)
            raise AssertionError("failure was not raised")
        except RuntimeError:
            pass
        assert handoff.status(order, "failed") is None
        assert order.execute("SELECT count(*) FROM outbox").fetchone()[0] == 0

        assert handoff.submit(order, "K", 25) == "PENDING"
        assert handoff.submit(order, "K", 25) == "PENDING"
        assert order.execute("SELECT count(*) FROM outbox").fetchone()[0] == 1
        try:
            handoff.submit(order, "K", 26)
            raise AssertionError("conflicting payload accepted")
        except ValueError:
            pass
        assert handoff.status(order, "K") == {"amount": 25, "state": "PENDING"}
        assert receiver.execute("SELECT count(*) FROM charges").fetchone()[0] == 0

        assert handoff.deliver(order, receiver, "K", lose_ack=True) == "ack_lost"
        assert handoff.status(order, "K")["state"] == "PENDING"
        assert receiver.execute("SELECT amount FROM charges WHERE request_key='K'").fetchone() == (25,)
        assert handoff.deliver(order, receiver, "K") == "confirmed"
        assert handoff.deliver(order, receiver, "K") == "already_confirmed"
        assert handoff.status(order, "K")["state"] == "CONFIRMED"
        assert receiver.execute("SELECT count(*) FROM charges").fetchone()[0] == 1
        assert receiver.execute("SELECT count(*) FROM inbox").fetchone()[0] == 1

        assert handoff.submit(order, "L", 10) == "PENDING"
        assert handoff.deliver(order, receiver, "L") == "confirmed"
        assert receiver.execute("SELECT sum(amount) FROM charges").fetchone()[0] == 35
        assert order.execute("SELECT count(*) FROM requests").fetchone()[0] == 2
        print("PASS: local rollback, stable-key replay/conflict, unknown status, lost ack, inbox dedup, two independent requests")
    finally:
        order.close(); receiver.close()


if __name__ == "__main__":
    check()
