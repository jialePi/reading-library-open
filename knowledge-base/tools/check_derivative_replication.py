"""Exact one-period no-arbitrage teaching calculation, no market quotes."""

from fractions import Fraction as F


s0, up, down, strike, gross = F(100), F(120), F(80), F(100), F(105, 100)
pay_up, pay_down = max(up - strike, 0), max(down - strike, 0)
delta = (pay_up - pay_down) / (up - down)
bond_now = (pay_down - delta * down) / gross
price = delta * s0 + bond_now
p = (gross * s0 - down) / (up - down)
assert (pay_up, pay_down, delta, p) == (20, 0, F(1, 2), F(5, 8))
assert delta * up + bond_now * gross == pay_up
assert delta * down + bond_now * gross == pay_down
assert price == (p * pay_up + (1 - p) * pay_down) / gross == F(250, 21)
assert s0 * gross == 105  # no-income forward delivery price in this model
print("FIN-DERIVATIVE: two-state replication, risk-neutral price and forward relation passed")
