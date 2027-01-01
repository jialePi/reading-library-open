"""Small standard-library grain model, not a pandas test."""

from datetime import datetime
from zoneinfo import ZoneInfo

orders = [{"order_id": 1, "amount": 100}, {"order_id": 2, "amount": 50}]
attempts = [
    {"payment_id": 11, "order_id": 1, "status": "fail"},
    {"payment_id": 12, "order_id": 1, "status": "ok"},
    {"payment_id": 13, "order_id": 2, "status": "fail"},
]
assert len({o["order_id"] for o in orders}) == len(orders)
joined = [{**o, **p} for o in orders for p in attempts if o["order_id"] == p["order_id"]]
assert len(joined) == 3
assert sum(r["amount"] for r in joined) == 250
assert sum(o["amount"] for o in orders) == 150
counts = {o["order_id"]: sum(p["order_id"] == o["order_id"] for p in attempts) for o in orders}
assert counts == {1: 2, 2: 1}
assert sum(counts.values()) == 3
times = [datetime.fromisoformat(s) for s in ("2026-09-24T23:30:00+00:00", "2026-09-25T00:30:00+00:00")]
assert [t.date().isoformat() for t in times] == ["2026-09-24", "2026-09-25"]
assert [t.astimezone(ZoneInfo("Australia/Sydney")).date().isoformat() for t in times] == ["2026-09-25"] * 2
print("PY-TABLE: merge multiplication, per-order grouping, timezone date grain model passed")
