"""Small Python service/UoW teaching example with fake and SQLite boundaries."""

import sqlite3
from typing import Protocol


class InsufficientStock(Exception):
    pass


class UnitOfWork(Protocol):
    def __enter__(self): ...
    def __exit__(self, exc_type, exc, tb): ...
    def available(self, sku: str) -> int: ...
    def record(self, sku: str, quantity: int) -> None: ...
    def commit(self) -> None: ...


def reserve(uow: UnitOfWork, sku: str, quantity: int) -> int:
    if quantity <= 0:
        raise ValueError("quantity must be positive")
    with uow:
        before = uow.available(sku)
        if before < quantity:
            raise InsufficientStock(sku)
        uow.record(sku, quantity)
        uow.commit()
        return before - quantity


class FakeUow:
    def __init__(self, stock=5):
        self.stock = stock
        self.pending = 0
        self.committed = False

    def __enter__(self):
        self.committed = False
        return self

    def __exit__(self, *_):
        if not self.committed:
            self.pending = 0

    def available(self, sku):
        assert sku == "A"
        return self.stock

    def record(self, sku, quantity):
        self.pending += quantity

    def commit(self):
        self.stock -= self.pending
        self.pending = 0
        self.committed = True


fake = FakeUow()
assert reserve(fake, "A", 3) == 2 and fake.stock == 2 and fake.committed
with fake:
    fake.record("A", 1)
    # Leave the second scope without committing anything.
assert not fake.committed and fake.pending == 0 and fake.stock == 2
assert reserve(fake, "A", 1) == 1
try:
    reserve(FakeUow(), "A", 6)
except InsufficientStock:
    pass
else:
    raise AssertionError("insufficient stock accepted")
try:
    reserve(FakeUow(), "A", 0)
except ValueError:
    pass
else:
    raise AssertionError("nonpositive quantity accepted")


class SqliteUow:
    def __init__(self, conn, fail_after_update=False):
        self.conn = conn
        self.fail_after_update = fail_after_update
        self.committed = False

    def __enter__(self):
        self.conn.execute("BEGIN")
        self.committed = False
        return self

    def __exit__(self, *_):
        if not self.committed:
            self.conn.rollback()

    def available(self, sku):
        row = self.conn.execute("SELECT n FROM inventory WHERE sku=?", (sku,)).fetchone()
        return row[0] if row else 0

    def record(self, sku, quantity):
        cursor = self.conn.execute("UPDATE inventory SET n=n-? WHERE sku=? AND n>=?", (quantity, sku, quantity))
        if cursor.rowcount != 1:
            raise InsufficientStock(sku)
        if self.fail_after_update:
            raise RuntimeError("injected failure")
        self.conn.execute("INSERT INTO reservations(sku,q) VALUES (?,?)", (sku, quantity))

    def commit(self):
        self.conn.commit()
        self.committed = True


conn = sqlite3.connect(":memory:", isolation_level=None)
conn.execute("CREATE TABLE inventory(sku TEXT PRIMARY KEY,n INTEGER NOT NULL)")
conn.execute("CREATE TABLE reservations(sku TEXT,q INTEGER NOT NULL)")
conn.execute("INSERT INTO inventory VALUES ('A',5)")
try:
    reserve(SqliteUow(conn, fail_after_update=True), "A", 3)
except RuntimeError:
    pass
else:
    raise AssertionError("injected failure lost")
assert conn.execute("SELECT n FROM inventory WHERE sku='A'").fetchone()[0] == 5
assert conn.execute("SELECT count(*) FROM reservations").fetchone()[0] == 0
uow = SqliteUow(conn)
assert reserve(uow, "A", 3) == 2
assert conn.execute("SELECT n FROM inventory WHERE sku='A'").fetchone()[0] == 2
assert conn.execute("SELECT count(*) FROM reservations").fetchone()[0] == 1

# A previous scope's commit must never suppress rollback in a later scope.
try:
    reserve(uow, "A", 3)
except InsufficientStock:
    assert not conn.in_transaction
else:
    raise AssertionError("insufficient stock accepted on reuse")
assert reserve(uow, "A", 1) == 1
uow.fail_after_update = True
try:
    reserve(uow, "A", 1)
except RuntimeError:
    assert not conn.in_transaction
else:
    raise AssertionError("injected failure lost on reuse")
assert conn.execute("SELECT n FROM inventory WHERE sku='A'").fetchone() == (1,)
assert conn.execute("SELECT q FROM reservations ORDER BY rowid").fetchall() == [(3,), (1,)]
uow.fail_after_update = False
assert reserve(uow, "A", 1) == 0 and not conn.in_transaction
conn.close()
print("PY-DESIGN: fake service contract and SQLite commit/rollback passed")
