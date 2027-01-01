"""Static synthetic order-book arithmetic; not an exchange simulator."""

from decimal import Decimal


asks = [(Decimal("100.00"), 50), (Decimal("100.05"), 80)]


def sweep(quantity, levels):
    remaining = quantity
    notional = Decimal(0)
    fills = []
    for price, available in levels:
        size = min(remaining, available)
        if size:
            fills.append((price, size))
            notional += price * size
            remaining -= size
        if remaining == 0:
            break
    return fills, notional, remaining


fills, total, missing = sweep(100, asks)
assert fills == [(Decimal("100.00"), 50), (Decimal("100.05"), 50)]
assert total == Decimal("10002.50") and total / 100 == Decimal("100.025")
assert total - Decimal("100.00") * 100 == Decimal("2.50") and missing == 0
assert sweep(200, asks)[2] == 70  # insufficient displayed depth

def fifo_fill(ahead, incoming_sell, own_size):
    return min(own_size, max(0, incoming_sell - ahead))


assert fifo_fill(200, 150, 100) == 0
assert fifo_fill(200, 220, 100) == 20
print("FIN-MICRO: depth-weighted sweep and simplified FIFO queue passed")
