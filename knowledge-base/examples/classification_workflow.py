"""A small, reproducible supervised-learning workflow; standard library only."""

import json
import math
import random
from dataclasses import dataclass


@dataclass(frozen=True)
class Row:
    day: int
    amount: float
    prior_incidents: int
    escalated: int
    arrival_at: int
    amount_available_at: int
    prior_available_at: int
    resolution_hours: int
    resolution_available_at: int
    label_available_at: int


def sigmoid(value):
    if value >= 0:
        return 1 / (1 + math.exp(-value))
    e = math.exp(value)
    return e / (1 + e)


def make_data(seed=19, size=300):
    """Teaching-only synthetic process, not a real customer dataset."""
    rng = random.Random(seed)
    rows = []
    for day in range(size):
        amount = rng.randrange(5, 61)
        incidents = rng.randrange(0, 4)
        probability = sigmoid(-3.3 + 0.065 * amount + 0.72 * incidents)
        escalated = int(rng.random() < probability)
        arrival_at = day * 24
        rows.append(Row(day, amount, incidents, escalated,
                        arrival_at, arrival_at, arrival_at,
                        2 + day % 3 + 10 * escalated,
                        arrival_at + 12, arrival_at + 24))
    return rows


FEATURE_TIMES = {"amount": "amount_available_at",
                 "prior_incidents": "prior_available_at",
                 "resolution_hours": "resolution_available_at"}


def audit_feature_times(rows, feature_names):
    """Reject a feature if any row lacks it at the arrival decision time."""
    for name in feature_names:
        if name not in FEATURE_TIMES:
            raise ValueError(f"unknown feature {name}")
        for row in rows:
            if getattr(row, FEATURE_TIMES[name]) > row.arrival_at:
                raise ValueError(f"future feature {name} on day {row.day}")


def audit_label_maturity(rows, cutoff):
    for row in rows:
        if row.label_available_at > cutoff:
            raise ValueError(f"unmatured label on day {row.day}")


def split_time(rows):
    if len(rows) != 300 or [r.day for r in rows] != list(range(300)):
        raise ValueError("this teaching split expects 300 chronological rows")
    return rows[:180], rows[180:240], rows[240:]


def fit_transform(train):
    means = tuple(sum(v) / len(train) for v in zip(*[(r.amount, r.prior_incidents) for r in train]))
    scales = tuple((sum((v - m) ** 2 for v in values) / len(train)) ** .5
                   for values, m in zip(zip(*[(r.amount, r.prior_incidents) for r in train]), means))
    if any(s == 0 for s in scales):
        raise ValueError("constant training feature")
    return means, scales


def features(row, transform):
    means, scales = transform
    return (1.0, (row.amount - means[0]) / scales[0],
            (row.prior_incidents - means[1]) / scales[1])


def fit_logistic(train, transform, steps=400, rate=.25):
    weights = [0.0, 0.0, 0.0]
    for _ in range(steps):
        gradient = [0.0] * 3
        for row in train:
            x = features(row, transform)
            error = sigmoid(sum(w * v for w, v in zip(weights, x))) - row.escalated
            for j in range(3):
                gradient[j] += error * x[j]
        weights = [w - rate * g / len(train) for w, g in zip(weights, gradient)]
    return tuple(weights)


def predict(rows, transform, weights):
    return [sigmoid(sum(w * x for w, x in zip(weights, features(row, transform))))
            for row in rows]


def brier(rows, probabilities):
    return sum((p - row.escalated) ** 2 for row, p in zip(rows, probabilities)) / len(rows)


def decision_cost(rows, probabilities, threshold, false_positive=1, false_negative=4):
    fp = sum(p >= threshold and not row.escalated for row, p in zip(rows, probabilities))
    fn = sum(p < threshold and row.escalated for row, p in zip(rows, probabilities))
    return {"false_positive": fp, "false_negative": fn,
            "cost": false_positive * fp + false_negative * fn}


def run(seed=19):
    train, validation, test = split_time(make_data(seed))
    transform = fit_transform(train)  # Only training data determines preprocessing.
    prevalence = sum(r.escalated for r in train) / len(train)
    baseline_validation = [prevalence] * len(validation)
    candidates = {}
    for steps in (20, 100, 400):
        weights = fit_logistic(train, transform, steps)
        candidates[steps] = (brier(validation, predict(validation, transform, weights)), weights)
    chosen_steps = min(candidates, key=lambda s: (candidates[s][0], s))
    weights = candidates[chosen_steps][1]
    validation_probs = predict(validation, transform, weights)
    thresholds = (.2, .3, .4, .5, .6)
    threshold = min(thresholds,
                    key=lambda t: (decision_cost(validation, validation_probs, t)["cost"], t))
    # Test labels first enter calculations after model and threshold are frozen.
    test_probs = predict(test, transform, weights)
    return {
        "counts": [len(train), len(validation), len(test)],
        "train_prevalence": round(prevalence, 4),
        "validation_baseline_brier": round(brier(validation, baseline_validation), 4),
        "validation_model_brier": round(candidates[chosen_steps][0], 4),
        "chosen_steps": chosen_steps,
        "chosen_threshold": threshold,
        "test_baseline_brier": round(brier(test, [prevalence] * len(test)), 4),
        "test_model_brier": round(brier(test, test_probs), 4),
        "test_decisions": decision_cost(test, test_probs, threshold),
        "train_only_means": [round(m, 4) for m in transform[0]],
        "weights": [round(w, 4) for w in weights],
    }


if __name__ == "__main__":
    print(json.dumps(run(), ensure_ascii=False, indent=2))
