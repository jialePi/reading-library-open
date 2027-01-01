"""Deterministic teaching checks for ARCH-DOMAIN; no production messaging."""


class Order:
    def __init__(self):
        self.status = "DRAFT"
        self.lines = []
        self.total = 0

    def add_line(self, quantity, unit_cents):
        if self.status != "DRAFT" or quantity <= 0 or unit_cents < 0:
            raise ValueError("invalid change")
        self.lines.append((quantity, unit_cents))
        self.total += quantity * unit_cents
        assert self.total == sum(q * p for q, p in self.lines)

    def submit(self):
        if self.status != "DRAFT" or not self.lines:
            raise ValueError("invalid submission")
        self.status = "PENDING_STOCK"


order = Order()
order.add_line(2, 300)
order.add_line(1, 450)
assert order.total == 1050
order.submit()
try:
    order.add_line(1, 1)
except ValueError:
    pass
else:
    raise AssertionError("submitted order mutated")
order.lines.append((1, 100))  # deliberate bypass counterexample
assert order.total != sum(q * p for q, p in order.lines)


class Stock:
    def __init__(self, available):
        self.available = available
        self.results = {}

    def reserve(self, event_id, amount):
        if type(amount) is not int or amount <= 0:
            raise ValueError("expected a positive integer")
        if event_id in self.results:
            original_amount, accepted = self.results[event_id]
            if amount != original_amount:
                raise ValueError("same event ID with different amount")
            return accepted
        accepted = amount <= self.available
        if accepted:
            self.available -= amount
        self.results[event_id] = (amount, accepted)
        return accepted


stock = Stock(2)
for invalid in (0, -4, 1.5, True):
    try:
        stock.reserve("invalid", invalid)
    except ValueError:
        assert stock.available == 2 and not stock.results
    else:
        raise AssertionError("invalid reservation accepted")
assert stock.reserve("evt-1", 2)
assert stock.reserve("evt-1", 2)  # lost acknowledgement, safe retry
assert stock.available == 0
assert not stock.reserve("evt-2", 1)
assert not stock.reserve("evt-2", 1)  # a rejection is replayable too

# Conflicting payloads must not reuse or overwrite either kind of receipt.
before = stock.results.copy()
for event_id, amount in (("evt-1", 99), ("evt-2", 2)):
    try:
        stock.reserve(event_id, amount)
    except ValueError:
        assert stock.results == before and stock.available == 0
    else:
        raise AssertionError("event ID reused with a different amount")
assert stock.reserve("evt-1", 2)
assert not stock.reserve("evt-2", 1)

# Deliberate counterexample: changing the ID hides the duplicate request.
ample = Stock(4)
assert ample.reserve("evt-1", 2)
assert ample.reserve("evt-3", 2)
assert ample.available == 0 and len(ample.results) == 2
print("ARCH-DOMAIN: root invariant, bypass, lifecycle and idempotent reservation passed")
