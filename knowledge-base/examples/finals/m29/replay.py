"""Synthetic integer accounting for M29. No external data, orders or file I/O."""
from dataclasses import dataclass


PRICES = [(88, 90), (91, 92), (95, 97), (99, 96), (102, 99),
          (103, 101), (97, 96), (99, 102), (94, 100)]


@dataclass(frozen=True)
class Row:
    target: int
    trade: int
    rejected: bool
    paid: int
    cash: int
    units: int
    nav: int
    overnight: int
    day: int
    drawdown: int


def replay(prices, fee, cash_only=False):
    if type(fee) is not int or fee < 0:
        raise ValueError("fee")
    cash = nav = peak = 100
    units = 0
    closes = []
    rows = []
    for opening, close in prices:
        if any(type(p) is not int or p <= 0 for p in (opening, close)):
            raise ValueError("price")
        target = int(not cash_only and len(closes) >= 2 and closes[-1] > closes[-2])
        requested = target - units
        rejected = requested != 0 and cash - requested * opening - fee < 0
        trade = 0 if rejected else requested
        paid = abs(trade) * fee
        overnight = units * (opening - closes[-1]) if closes else 0
        cash -= trade * opening + paid
        units += trade
        day = units * (close - opening)
        previous = nav
        nav = cash + units * close
        peak = max(peak, nav)
        assert cash >= 0 and units in (0, 1)
        assert nav - previous == overnight + day - paid
        rows.append(Row(target, trade, rejected, paid, cash, units, nav,
                        overnight, day, peak - nav))
        closes.append(close)
    return rows


def backtest(prices, fee):
    """Five columns in the P6 ledger format."""
    return [(r.cash, r.units, r.nav, r.paid, r.rejected) for r in replay(prices, fee)]


def report(prices, fee, cash_only=False):
    rows = replay(prices, fee, cash_only)
    print("费用", fee, "只持现金", cash_only)
    for t, row in enumerate(rows, 1):
        print(t, row)
    totals = (rows[-1].nav, sum(abs(r.trade) for r in rows), sum(r.paid for r in rows),
              sum(r.rejected for r in rows), max(r.drawdown for r in rows),
              sum(r.overnight for r in rows), sum(r.day for r in rows))
    print("最终净值、成交数、总费用、拒单数、最大回撤额、隔夜合计、日内合计", totals)
    return totals


def checks():
    changed = PRICES.copy()
    changed[5] = (103, 98)
    for fee in (1, 2):
        before, after = replay(PRICES, fee), replay(changed, fee)
        assert before[:5] == after[:5]
        left, right = before[5], after[5]
        assert (left.target, left.trade, left.rejected, left.paid, left.cash, left.units) == (
            right.target, right.trade, right.rejected, right.paid, right.cash, right.units)
        assert right.nav - left.nav == -3 * left.units
        assert before[6].target == 1 and after[6].target == 0
        print("改第六期收盘，费用", fee, "新第六、七期", right, after[6])
    assert backtest([], 0) == []
    # Buying at 98 plus 2 leaves zero. Selling at 1 cannot cover a fee of 2.
    assert backtest([(1, 1), (1, 2), (98, 1), (1, 1)], 2)[-1] == (0, 1, 1, 0, True)
    for bad in (0, -1, 1.5, True):
        try:
            backtest([(bad, 2)], 1)
        except ValueError:
            pass
        else:
            raise AssertionError("Accepted invalid price")
    for bad in (-1, 1.5, True):
        try:
            backtest([], bad)
        except ValueError:
            pass
        else:
            raise AssertionError("Accepted invalid fee")


if __name__ == "__main__":
    low = report(PRICES, 1)
    high = report(PRICES, 2)
    base = report(PRICES, 1, cash_only=True)
    assert low[:5] == (104, 5, 5, 0, 8)
    assert high[:5] == (105, 5, 10, 1, 3)
    assert base == (100, 0, 0, 0, 0, 0, 0)
    checks()
