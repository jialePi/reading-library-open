"""Check a frozen synthetic backtest with hand-derived cash/position states."""

import copy
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
PROGRAM = ROOT / "examples" / "frozen_backtest.py"
PRETEST = ROOT / "examples" / "frozen_backtest_pretest.json"
HOLDOUT = ROOT / "examples" / "frozen_backtest_holdout.json"
spec = importlib.util.spec_from_file_location("frozen_backtest", PROGRAM)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def expect_value_error(action):
    try:
        action()
    except ValueError:
        return
    raise AssertionError("expected ValueError")


with TemporaryDirectory() as directory:
    plan_path = Path(directory) / "plan.json"
    freeze = subprocess.run([sys.executable, str(PROGRAM), "freeze", str(PRETEST), str(plan_path)],
                            capture_output=True, text=True, timeout=5, check=True)
    plan = json.loads(freeze.stdout)
    assert json.loads(plan_path.read_text()) == plan
    assert plan["validation_final_equity_cents"] == {"1": 30020, "6": 30090}
    assert plan["selected_threshold_cents"] == 6

    evaluation = subprocess.run([sys.executable, str(PROGRAM), "evaluate", str(PRETEST),
                                 str(HOLDOUT), str(plan_path)], capture_output=True,
                                text=True, timeout=5, check=True)
    result = json.loads(evaluation.stdout)
    rows = result["holdout_net"]["rows"]
    assert [(r["day"], r["trade_shares"], r["cash_cents"], r["position"],
             r["equity_cents"]) for r in rows] == [
                 (6, 10, 19690, 10, 30060),
                 (7, 0, 19690, 10, 29890),
                 (8, -10, 29860, 0, 29860)]
    assert [(r["overnight_cents"], r["friction_cents"], r["intraday_cents"])
            for r in rows] == [(0, 20, 80), (10, 0, -180), (-10, 20, 0)]
    assert (result["holdout_net"]["net_pnl_cents"], result["holdout_net"]["turnover_shares"],
            result["holdout_net"]["friction_cents"],
            result["holdout_zero_cost_final_equity_cents"]) == (-140, 20, 40, 29900)

    pretest = module.load_bars(PRETEST)
    holdout = module.load_bars(HOLDOUT)
    changed_pretest = copy.deepcopy(pretest)
    changed_pretest[5]["close_cents"] += 1
    expect_value_error(lambda: module.evaluate(changed_pretest, holdout, plan))
    changed_plan = dict(plan, selected_threshold_cents=1)
    expect_value_error(lambda: module.evaluate(pretest, holdout, changed_plan))
    late_information = copy.deepcopy(pretest + holdout)
    late_information[5]["available_time"] = 58  # decision for day 6 is time 57
    expect_value_error(lambda: module.replay(late_information, (6, 7, 8), 6))
    missing_day = copy.deepcopy(holdout)
    missing_day[1]["day"] = 9
    expect_value_error(lambda: module.evaluate(pretest, missing_day, plan))

    print(json.dumps({"validation_scores": plan["validation_final_equity_cents"],
                      "selected_threshold_cents": plan["selected_threshold_cents"],
                      "holdout_net_pnl_cents": result["holdout_net"]["net_pnl_cents"],
                      "holdout_zero_cost_final_equity_cents": result["holdout_zero_cost_final_equity_cents"],
                      "rows": len(rows), "mutation_checks": 4}, ensure_ascii=False, sort_keys=True))
