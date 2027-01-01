"""Synthetic four-period information and cost model, not investment research."""

from decimal import Decimal
from itertools import product


returns = [Decimal(x) for x in ("0.10", "-0.10", "0.10", "-0.10")]


def equity(positions, cost=Decimal("0")):
    wealth = Decimal(1)
    previous = 0
    for position, ret in zip(positions, returns, strict=True):
        wealth *= 1 - cost * abs(position - previous)
        wealth *= 1 + position * ret
        previous = position
    wealth *= 1 - cost * abs(previous)  # close any remaining position
    return wealth


oracle = [int(ret > 0) for ret in returns]  # illegal same-period answer
lagged = [0] + [int(ret > 0) for ret in returns[:-1]]
assert oracle == [1, 0, 1, 0] and lagged == [0, 1, 0, 1]
assert equity(oracle) == Decimal("1.21")
assert equity(lagged) == Decimal("0.81")
cost = Decimal("0.01")
assert equity(oracle, cost) < equity(oracle)
assert equity(lagged, cost) < equity(lagged)
candidates = list(product((0, 1), repeat=4))
assert len(candidates) == 16
assert max(equity(p) for p in candidates) == equity(oracle)
print("FIN-BACKTEST: same-period leakage, lagged positions, costs and ex-post selection passed")
