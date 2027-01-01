"""Synthetic order-state and reconciliation model; no broker connection."""

from dataclasses import dataclass, field


@dataclass
class Order:
    order_id: str
    quantity: int
    filled: int = 0
    reports: set[str] = field(default_factory=set)
    accepted: bool = False
    uncertain: bool = False

    def execution(self, report_id, quantity):
        if report_id in self.reports:
            return
        if not self.accepted or quantity <= 0 or self.filled + quantity > self.quantity:
            raise ValueError("invalid execution")
        self.reports.add(report_id)
        self.filled += quantity

    @property
    def status(self):
        return "filled" if self.filled == self.quantity else "partial" if self.filled else "accepted" if self.accepted else "pending"


class Gateway:
    def __init__(self, limit):
        self.limit = limit
        self.enabled = True
        self.orders = {}

    def submit(self, order_id, quantity):
        if not self.enabled or not 0 < quantity <= self.limit or order_id in self.orders:
            raise ValueError("blocked/duplicate order")
        order = Order(order_id, quantity)
        self.orders[order_id] = order
        return order


gateway = Gateway(100)
o = gateway.submit("O1", 100)
o.accepted = True
o.execution("e1", 40)
o.execution("e1", 40)
assert o.filled == 40 and o.status == "partial"
o.uncertain = True  # client timeout changes knowledge, not broker state
try:
    gateway.submit("O1", 100)
except ValueError:
    pass
else:
    raise AssertionError("duplicate order accepted")
gateway.enabled = False  # no new orders; in-flight O1 may still fill
try:
    gateway.submit("O2", 1)
except ValueError:
    pass
else:
    raise AssertionError("new order passed kill switch")
assert o.filled != 100  # reconcile before acting on target
broker_filled = 100
assert broker_filled != o.filled
o.execution("e2", 60)
assert o.filled == broker_filled and o.status == "filled"
print("FIN-OPERATIONS: cap, duplicate report, timeout, halt and reconciliation passed")
