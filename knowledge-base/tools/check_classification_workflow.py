"""Check model mathematics and the test-set isolation claim."""

import dataclasses
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "examples"))
import classification_workflow as work


def check():
    rows = work.make_data()
    train, validation, test = work.split_time(rows)
    assert max(r.day for r in train) < min(r.day for r in validation)
    assert max(r.day for r in validation) < min(r.day for r in test)
    transform = work.fit_transform(train)
    assert all(abs(sum(work.features(r, transform)[j] for r in train)) < 1e-10
               for j in (1, 2))
    # An independently calculated finite-difference derivative checks one update direction.
    w = (.15, -.2, .1)
    x = work.features(train[0], transform)
    y = train[0].escalated
    def loss(weights):
        p = work.sigmoid(sum(a * b for a, b in zip(weights, x)))
        return -(y * math.log(p) + (1 - y) * math.log1p(-p))
    eps = 1e-6
    plus = list(w); minus = list(w)
    plus[1] += eps; minus[1] -= eps
    numerical = (loss(plus) - loss(minus)) / (2 * eps)
    analytical = (work.sigmoid(sum(a * b for a, b in zip(w, x))) - y) * x[1]
    assert abs(numerical - analytical) < 1e-8

    original = work.run()
    assert original == work.run()
    assert original["validation_model_brier"] < original["validation_baseline_brier"]
    assert original["test_model_brier"] < original["test_baseline_brier"]
    assert original["test_decisions"]["cost"] == (
        original["test_decisions"]["false_positive"]
        + 4 * original["test_decisions"]["false_negative"])
    # Reversing test labels cannot affect fitting, preprocessing, or validation selection.
    modified = rows[:240] + [dataclasses.replace(r, escalated=1-r.escalated) for r in test]
    a, b, c = work.split_time(modified)
    assert a == train and b == validation and c != test
    alt_transform = work.fit_transform(a)
    assert alt_transform == transform
    for steps in (20, 100, 400):
        assert work.fit_logistic(a, alt_transform, steps) == work.fit_logistic(train, transform, steps)
    print("PASS: chronology, train-only scaling, gradient, baseline, decision cost, reproducibility, test isolation")


if __name__ == "__main__":
    check()
