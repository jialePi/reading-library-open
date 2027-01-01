"""Synthetic two-stage classification audit; test labels are generated in evaluate."""

import argparse
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import sys

import classification_workflow as work

SEED = 19
FEATURES = ("amount", "prior_incidents")
STEPS = (20, 100, 400)
THRESHOLDS = (.2, .3, .4, .5, .6)


def digest(value):
    data = json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(data.encode("utf-8")).hexdigest()


def rows_digest(rows):
    return digest([asdict(row) for row in rows])


def confusion(rows, probabilities, threshold):
    counts = {"tn": 0, "fp": 0, "fn": 0, "tp": 0}
    for row, p in zip(rows, probabilities, strict=True):
        predicted = int(p >= threshold)
        counts[("t" if predicted == row.escalated else "f") +
               ("p" if predicted else "n")] += 1
    n = len(rows)
    negatives = counts["tn"] + counts["fp"]
    positives = counts["tp"] + counts["fn"]
    predicted_positive = counts["tp"] + counts["fp"]
    return {**counts, "n": n, "actual_positive": positives,
            "actual_negative": negatives,
            "false_negative_rate": counts["fn"] / positives if positives else None,
            "false_positive_rate": counts["fp"] / negatives if negatives else None,
            "precision": counts["tp"] / predicted_positive if predicted_positive else None,
            "cost_fp1_fn4": counts["fp"] + 4 * counts["fn"]}


def freeze():
    # Only 240 chronological observations exist in this process.
    pretest = work.make_data(SEED, size=240)
    train, validation = pretest[:180], pretest[180:]
    work.audit_feature_times(pretest, FEATURES)
    work.audit_label_maturity(train, 180 * 24)
    work.audit_label_maturity(validation, 240 * 24)
    try:
        work.audit_feature_times(pretest, ("resolution_hours",))
    except ValueError:
        rejected = "resolution_hours"
    else:
        raise AssertionError("delayed feature was accepted")
    # This deliberately invalid rule is inspected only on validation rows.
    apparent_accuracy = sum(int(row.resolution_hours >= 10) == row.escalated
                            for row in validation) / len(validation)
    transform = work.fit_transform(train)
    prevalence = sum(row.escalated for row in train) / len(train)
    candidates = {}
    for steps in STEPS:
        weights = work.fit_logistic(train, transform, steps)
        candidates[steps] = (work.brier(validation,
                                        work.predict(validation, transform, weights)), weights)
    chosen = min(STEPS, key=lambda s: (candidates[s][0], s))
    weights = candidates[chosen][1]
    val_probabilities = work.predict(validation, transform, weights)
    threshold = min(THRESHOLDS,
                    key=lambda t: (work.decision_cost(validation, val_probabilities, t)["cost"], t))
    plan = {"version": 1, "seed": SEED, "feature_names": list(FEATURES),
            "train_count": len(train), "validation_count": len(validation),
            "pretest_sha256": rows_digest(pretest),
            "means": list(transform[0]), "scales": list(transform[1]),
            "weights": list(weights), "chosen_steps": chosen, "threshold": threshold,
            "train_prevalence": prevalence,
            "validation_candidate_brier": {str(s): candidates[s][0] for s in STEPS},
            "validation_confusion": confusion(validation, val_probabilities, threshold),
            "rejected_future_feature": rejected,
            "invalid_rule_validation_accuracy": apparent_accuracy,
            "slices_fixed_before_test": ["prior=0", "prior>=1", "amount<=32", "amount>32"]}
    plan["plan_sha256"] = digest(plan)
    return plan


def evaluate(plan):
    unsigned = {k: v for k, v in plan.items() if k != "plan_sha256"}
    if plan.get("plan_sha256") != digest(unsigned):
        raise ValueError("frozen plan fingerprint mismatch")
    if plan.get("version") != 1 or plan.get("seed") != SEED or \
            plan.get("feature_names") != list(FEATURES) or \
            plan.get("slices_fixed_before_test") != ["prior=0", "prior>=1", "amount<=32", "amount>32"]:
        raise ValueError("unsupported frozen plan")
    pretest = work.make_data(SEED, size=240)
    if rows_digest(pretest) != plan["pretest_sha256"]:
        raise ValueError("pretest input changed")
    # Test rows and labels first exist in this separate evaluation process.
    test = work.make_data(SEED, size=300)[240:]
    work.audit_feature_times(test, FEATURES)
    work.audit_label_maturity(test, 300 * 24)
    transform = (tuple(plan["means"]), tuple(plan["scales"]))
    probabilities = work.predict(test, transform, tuple(plan["weights"]))
    threshold = plan["threshold"]
    slices = {
        "prior=0": lambda r: r.prior_incidents == 0,
        "prior>=1": lambda r: r.prior_incidents >= 1,
        "amount<=32": lambda r: r.amount <= 32,
        "amount>32": lambda r: r.amount > 32,
    }
    slice_reports = {}
    for name, predicate in slices.items():
        pairs = [(row, p) for row, p in zip(test, probabilities, strict=True) if predicate(row)]
        slice_reports[name] = confusion([row for row, _ in pairs],
                                        [p for _, p in pairs], threshold)
    errors = []
    for row, p in zip(test, probabilities, strict=True):
        predicted = int(p >= threshold)
        if predicted != row.escalated:
            errors.append({"day": row.day, "amount": row.amount,
                           "prior_incidents": row.prior_incidents,
                           "actual": row.escalated, "predicted": predicted,
                           "probability": round(p, 6),
                           "type": "FP" if predicted else "FN"})
    all_cases = confusion(test, probabilities, threshold)
    if len(errors) != all_cases["fp"] + all_cases["fn"]:
        raise AssertionError("error rows do not reconcile with confusion counts")
    return {"plan_sha256": plan["plan_sha256"], "test_sha256": rows_digest(test),
            "test_count": len(test), "test_brier": work.brier(test, probabilities),
            "baseline_brier": work.brier(test, [plan["train_prevalence"]] * len(test)),
            "all": all_cases, "predefined_slices": slice_reports,
            "errors_by_day": errors,
            "scope": "Synthetic fixed seed; one procedural holdout evaluation, not an enforced blind test or deployment guarantee."}


def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("freeze").add_argument("plan")
    evaluate_parser = sub.add_parser("evaluate")
    evaluate_parser.add_argument("plan")
    evaluate_parser.add_argument("report")
    args = parser.parse_args()
    try:
        if args.command == "freeze":
            output = freeze()
            destination = Path(args.plan)
        else:
            plan = json.loads(Path(args.plan).read_text(encoding="utf-8"))
            output = evaluate(plan)
            destination = Path(args.report)
        with destination.open("x", encoding="utf-8") as stream:
            json.dump(output, stream, ensure_ascii=False, indent=2, sort_keys=True)
            stream.write("\n")
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f"workflow failed: {exc}", file=sys.stderr)
        return 1
    print(json.dumps({"written": str(destination),
                      "plan_sha256": output["plan_sha256"]}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
