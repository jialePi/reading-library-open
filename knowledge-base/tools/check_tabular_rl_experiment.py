"""Verify the known-model benchmark, sampled training, and held-out evaluation."""

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "examples"))
import tabular_rl_experiment as rl


class FixedDraw:
    def __init__(self, value):
        self.value = value
    def random(self):
        return self.value


def check():
    assert rl.transition("A", "explore", FixedDraw(.1)) == ("B", 0.0)
    assert rl.transition("A", "explore", FixedDraw(.9)) == ("T", -1.0)
    assert rl.transition("B", "stay", FixedDraw(.1)) == ("B", 1.0)
    assert rl.transition("B", "stay", FixedDraw(.9)) == ("T", -2.0)
    benchmark = rl.exact_benchmark()
    assert benchmark == {"B_cash": 4.0, "B_stay_using_4": 3.28,
                         "A_safe": 2.0, "A_explore_using_4": 2.68}

    no_explore, counts, trunc = rl.train(7, episodes=100, epsilon=0)
    assert rl.greedy(no_explore, "A") == "safe"
    assert counts["A", "explore"] == counts["B", "cash"] == counts["B", "stay"] == 0
    assert trunc == 0

    q, visits, trunc = rl.train(11)
    assert (q, visits, trunc) == rl.train(11)
    assert all(n > 0 for n in visits.values()) and trunc == 0
    assert (rl.greedy(q, "A"), rl.greedy(q, "B")) == ("explore", "cash")
    q_bad, _, _ = rl.train(14)
    assert rl.greedy(q_bad, "A") == "safe"  # A documented finite-sample failure.

    optimum = {key: 0.0 for key in visits}
    optimum["A", "explore"] = 1.0
    optimum["B", "cash"] = 1.0
    evaluation = rl.evaluate(optimum, 1099, episodes=10000)
    assert abs(evaluation["mean"] - 2.68) < .08
    assert evaluation["truncated"] == 0
    assert math.isclose(rl.evaluate(q_bad, 1099, 100)["mean"], 2.0)
    assert len(rl.report()["runs"]) == 5
    print("PASS: transition branches, exact benchmark, zero-coverage failure, sampled training, seed failure, held-out policy evaluation")


if __name__ == "__main__":
    check()
