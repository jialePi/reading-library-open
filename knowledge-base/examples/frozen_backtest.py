"""Synthetic, single-asset, two-stage backtest: freeze on pretest, evaluate holdout.

The split and prices are teaching inputs. This is not a market execution model.
"""

import hashlib
import json
from pathlib import Path
import sys

INITIAL_CASH = 30000  # cents
TARGET_SHARES = 10
SLIPPAGE_CENTS = 1  # adverse cents per share, fixed teaching assumption
FEE_CENTS = 10  # per nonzero order
CANDIDATES = (1, 6)  # minimum prior close-to-close rise, in cents
VALIDATION_DAYS = (3, 4, 5)
HOLDOUT_DAYS = (6, 7, 8)


def canonical_hash(value):
    payload = json.dumps(value, ensure_ascii=False, sort_keys=True,
                         separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def load_bars(path):
    bars = json.loads(Path(path).read_text())
    if not isinstance(bars, list):
        raise ValueError("bars must be a list")
    for i, bar in enumerate(bars):
        if not isinstance(bar, dict) or set(bar) != {
                "day", "open_cents", "close_cents", "available_time"}:
            raise ValueError("invalid bar columns")
        if any(type(bar[k]) is not int for k in bar):
            raise ValueError("bar values must be integers")
        if i and bar["day"] != bars[i-1]["day"] + 1:
            raise ValueError("days must be consecutive")
        if min(bar["open_cents"], bar["close_cents"]) <= 0:
            raise ValueError("prices must be positive")
        if bar["available_time"] < bar["day"] * 10 + 5:
            raise ValueError("close cannot be available before close time")
    return bars


def validate_sequence(bars):
    if [b["day"] for b in bars] != list(range(len(bars))):
        raise ValueError("expected day 0 onward")
    for prior, current in zip(bars, bars[1:]):
        if prior["available_time"] >= current["day"] * 10 + 1:
            raise ValueError("prior close unavailable before next open")


def replay(bars, days, threshold, *, slip=SLIPPAGE_CENTS, fee=FEE_CENTS):
    """At each day's open trade using only the two previous available closes."""
    if type(threshold) is not int or threshold < 0 or any(type(x) is not int or x < 0 for x in (slip, fee)):
        raise ValueError("invalid policy or costs")
    validate_sequence(bars)
    if not days or tuple(days) != tuple(range(days[0], days[-1] + 1)) or days[0] < 2 or days[-1] >= len(bars):
        raise ValueError("invalid evaluation days")
    cash, position = INITIAL_CASH, 0
    rows = []
    previous_equity = INITIAL_CASH
    for day in days:
        prior, before, current = bars[day-1], bars[day-2], bars[day]
        decision_time = prior["day"] * 10 + 7
        execution_time = current["day"] * 10 + 1
        if max(prior["available_time"], before["available_time"]) > decision_time or decision_time >= execution_time:
            raise ValueError("look-ahead or impossible execution time")
        signal_cents = prior["close_cents"] - before["close_cents"]
        target = TARGET_SHARES if signal_cents >= threshold else 0
        delta = target - position
        old_position = position
        friction = abs(delta) * slip + (fee if delta else 0)
        trade_price = current["open_cents"] + (slip if delta > 0 else -slip if delta < 0 else 0)
        if delta and trade_price <= 0:
            raise ValueError("invalid execution price")
        if delta > 0 and cash < delta * trade_price + fee:
            raise ValueError("insufficient cash")
        cash -= delta * trade_price + (fee if delta else 0)
        position = target
        equity = cash + position * current["close_cents"]
        overnight = old_position * (current["open_cents"] - prior["close_cents"])
        intraday = position * (current["close_cents"] - current["open_cents"])
        if equity != previous_equity + overnight - friction + intraday:
            raise AssertionError("wealth reconciliation failed")
        rows.append({"day": day, "known_closes": [before["close_cents"], prior["close_cents"]],
                     "decision_time": decision_time, "execution_time": execution_time,
                     "signal_cents": signal_cents, "trade_shares": delta,
                     "trade_price_cents": trade_price if delta else None,
                     "friction_cents": friction, "overnight_cents": overnight,
                     "intraday_cents": intraday, "cash_cents": cash,
                     "position": position, "mark_cents": current["close_cents"],
                     "equity_cents": equity})
        previous_equity = equity
    return {"rows": rows, "final_equity_cents": previous_equity,
            "net_pnl_cents": previous_equity - INITIAL_CASH,
            "trades": sum(row["trade_shares"] != 0 for row in rows),
            "turnover_shares": sum(abs(row["trade_shares"]) for row in rows),
            "friction_cents": sum(row["friction_cents"] for row in rows)}


def freeze(pretest):
    if len(pretest) != 6:
        raise ValueError("six pretest bars required")
    validate_sequence(pretest)
    scores = {str(threshold): replay(pretest, VALIDATION_DAYS, threshold)["final_equity_cents"]
              for threshold in CANDIDATES}
    selected = max(CANDIDATES, key=lambda threshold: (scores[str(threshold)], -threshold))
    return {"version": 1, "pretest_sha256": canonical_hash(pretest),
            "candidates_cents": list(CANDIDATES), "validation_days": list(VALIDATION_DAYS),
            "validation_final_equity_cents": scores, "selected_threshold_cents": selected,
            "initial_cash_cents": INITIAL_CASH, "target_shares": TARGET_SHARES,
            "slippage_cents_per_share": SLIPPAGE_CENTS, "fee_cents_per_order": FEE_CENTS,
            "holdout_days": list(HOLDOUT_DAYS),
            "selection_rule": "highest validation net final equity; tie: lower threshold"}


def evaluate(pretest, holdout, plan):
    if plan != freeze(pretest):
        raise ValueError("frozen plan or pretest input changed")
    if [b["day"] for b in holdout] != list(HOLDOUT_DAYS):
        raise ValueError("expected exactly three holdout bars")
    bars = pretest + holdout
    validate_sequence(bars)
    threshold = plan["selected_threshold_cents"]
    net = replay(bars, HOLDOUT_DAYS, threshold)
    gross = replay(bars, HOLDOUT_DAYS, threshold, slip=0, fee=0)
    return {"frozen_plan_sha256": canonical_hash(plan),
            "holdout_sha256": canonical_hash(holdout),
            "selected_threshold_cents": threshold,
            "holdout_net": net, "holdout_zero_cost_final_equity_cents": gross["final_equity_cents"],
            "cash_baseline_final_equity_cents": INITIAL_CASH,
            "interpretation": "synthetic three-day holdout; no performance inference"}


def main(argv):
    if len(argv) == 4 and argv[1] == "freeze":
        plan = freeze(load_bars(argv[2]))
        Path(argv[3]).write_text(json.dumps(plan, ensure_ascii=False, indent=2) + "\n")
        print(json.dumps(plan, ensure_ascii=False, sort_keys=True))
    elif len(argv) == 5 and argv[1] == "evaluate":
        result = evaluate(load_bars(argv[2]), load_bars(argv[3]),
                          json.loads(Path(argv[4]).read_text()))
        print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    else:
        raise ValueError("usage: frozen_backtest.py freeze PRETEST PLAN | evaluate PRETEST HOLDOUT PLAN")


if __name__ == "__main__":
    try:
        main(sys.argv)
    except (ValueError, KeyError) as error:
        print(f"{type(error).__name__}: {error}", file=sys.stderr)
        sys.exit(2)
