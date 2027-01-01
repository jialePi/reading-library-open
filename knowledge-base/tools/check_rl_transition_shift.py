"""Verify changed dynamics, exact transfer regret, sampled learning and evaluation roles."""

import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "examples"))
import rl_transition_shift as shift
import tabular_rl_experiment as rl


class FixedDraw:
    def __init__(self, value):
        self.value = value

    def random(self):
        return self.value


def check():
    assert rl.transition("A", "explore", FixedDraw(.7), .8) == ("B", 0.0)
    assert rl.transition("A", "explore", FixedDraw(.7), .6) == ("T", -1.0)
    for bad in (-.01, 1.01):
        try:
            rl.transition("A", "explore", FixedDraw(.5), bad)
        except ValueError:
            pass
        else:
            raise AssertionError("invalid transition probability accepted")
    assert math.isclose(3 / 4.6, .6521739130434783)
    assert rl.exact_benchmark(.6)["A_explore_using_4"] == 1.76
    assert rl.exact_benchmark(.8)["A_explore_using_4"] == 2.68
    assert math.isclose(shift.exact_policy_value({"A": "explore", "B": "stay"}, .6),
                        .6 * .9 * (.4 / .28) - .4)
    result = shift.run()
    assert result == shift.run()
    assert result["fixed_train_seeds"] == [11, 12, 13, 14, 15]
    assert result["known_model_optimal_values"] == {"old": 2.68, "new": 2.0}
    assert len(result["runs"]) == 5
    assert [row["old_policy"]["A"] for row in result["runs"]] == [
        "explore", "explore", "explore", "safe", "explore"]
    assert all(row["new_policy"]["A"] == "safe" for row in result["runs"])
    assert [row["old_policy_new_model"]["exact_regret"] for row in result["runs"]] == [
        .24, .24, .24, 0.0, .24]
    assert all(row["retrained_policy_new_model"]["exact_regret"] == 0
               and row["retrained_policy_new_model"]["held_out"]["mean"] == 2
               and row["retrained_policy_new_model"]["held_out"]["se"] == 0
               and row["new_visits"]["A:explore"] > 0
               and row["train_truncated"] == [0, 0]
               for row in result["runs"])
    assert all(abs(row["old_policy_old_model"]["exact_value"] -
                   shift.exact_policy_value(row["old_policy"], .8)) < 1e-6
               for row in result["runs"])
    assert result["runs"][1]["old_policy_new_model"]["held_out"]["mean"] > 1.9
    print(json.dumps({"old_to_new_exact_regrets": [r["old_policy_new_model"]["exact_regret"]
                                                  for r in result["runs"]],
                      "retrained_new_exact_regrets": [r["retrained_policy_new_model"]["exact_regret"]
                                                     for r in result["runs"]],
                      "changed_branch": "checked", "fixed_training_seeds": 5,
                      "new_model_train_explore_visits": [r["new_visits"]["A:explore"]
                                                         for r in result["runs"]]}, sort_keys=True))


if __name__ == "__main__":
    check()
