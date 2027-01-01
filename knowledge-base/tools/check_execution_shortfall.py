"""Synthetic buy-order execution accounting; no venue or market model."""

from decimal import Decimal


target = 100
arrival = Decimal("10.00")
fills = [(60, Decimal("10.02")), (30, Decimal("10.05"))]
terminal = Decimal("10.08")
fees = Decimal("0.20")
filled = sum(q for q, _ in fills)
unfilled = target - filled
fill_notional = sum(q * price for q, price in fills)
fill_average = fill_notional / filled
market = [(100, Decimal("10.00")), (200, Decimal("10.04")), (100, Decimal("10.08"))]
market_vwap = sum(q * price for q, price in market) / sum(q for q, _ in market)
shortfall = sum(q * (price - arrival) for q, price in fills) + unfilled * (terminal - arrival) + fees
assert (filled, unfilled, fill_average, market_vwap) == (90, 10, Decimal("10.03"), Decimal("10.04"))
assert shortfall == Decimal("3.70") and fill_average < market_vwap
assert Decimal(filled) / sum(q for q, _ in market) == Decimal("0.225")
print("FIN-EXECUTION: fill average, session VWAP, participation and shortfall passed")
