"""Synthetic financial-data arithmetic and chronology; no live prices."""

from datetime import datetime
from decimal import Decimal


def holding_return(old_shares, old_price, split_new_per_old, new_price, dividend_per_new_share=0):
    old_value = Decimal(old_shares) * Decimal(old_price)
    new_shares = Decimal(old_shares) * Decimal(split_new_per_old)
    new_value = new_shares * (Decimal(new_price) + Decimal(dividend_per_new_share))
    return new_value / old_value - 1


r12 = holding_return(1, 100, 2, 51)
r23 = holding_return(2, 51, 1, 50, 1)
assert r12 == Decimal("0.02") and r23 == 0
assert (1 + r12) * (1 + r23) - 1 == Decimal("0.02")
assert Decimal(51) / Decimal(100) - 1 == Decimal("-0.49")
close_available = datetime.fromisoformat("2026-09-24T16:01:00-04:00")
signal_time = datetime.fromisoformat("2026-09-24T16:02:00-04:00")
same_close_fill = datetime.fromisoformat("2026-09-24T16:00:00-04:00")
next_fill = datetime.fromisoformat("2026-09-25T09:30:00-04:00")
assert close_available <= signal_time <= next_fill
assert not (close_available <= signal_time <= same_close_fill)
print("FIN-DATA: split/dividend return and available/signal/fill chronology passed")
