"""Retrospective year holdout on the pinned Palmer raw CSV; not the paper's model."""

import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[2]
DATA = Path(__file__).with_name("penguins_raw.csv")
DATA_SHA256 = "144f623143c9360fd77322a4f86acb06dc198814dbd2669724c63e6457b907bd"
FEATURES = ("Culmen Length (mm)", "Culmen Depth (mm)",
            "Flipper Length (mm)", "Body Mass (g)")
SEASONS = ("PAL0708", "PAL0809", "PAL0910")
THRESHOLDS = (.35, .4, .45, .5, .55, .6, .65)
STEPS = 800
RATE = .08
RIDGE = .04


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                                   allow_nan=False).encode()).hexdigest()


def read_raw():
    raw = DATA.read_bytes()
    if hashlib.sha256(raw).hexdigest() != DATA_SHA256:
        raise ValueError("pinned raw CSV hash mismatch")
    with DATA.open(newline="", encoding="utf-8-sig") as stream:
        reader = csv.DictReader(stream)
        required = {"studyName", "Species", "Sex", *FEATURES}
        if not required.issubset(reader.fieldnames or ()):
            raise ValueError("missing required columns")
        rows = list(reader)
    if len(rows) != 344 or any(r["studyName"] not in SEASONS for r in rows):
        raise ValueError("unexpected pinned raw cohort")
    return rows


def select(rows, season):
    chosen, excluded = [], {"unknown_sex": 0, "missing_morphology": 0}
    for source_row, row in enumerate(rows, start=2):
        if row["studyName"] != season:
            continue
        if row["Sex"] not in ("MALE", "FEMALE"):
            excluded["unknown_sex"] += 1
            continue
        if any(row[name] in ("", "NA") for name in FEATURES):
            excluded["missing_morphology"] += 1
            continue
        values = tuple(float(row[name]) for name in FEATURES)
        if not all(math.isfinite(x) for x in values):
            raise ValueError("nonfinite morphology")
        chosen.append({"source_row": source_row, "season": season,
                       "species": row["Species"], "x": values,
                       "y": int(row["Sex"] == "MALE")})
    return chosen, excluded


def sigmoid(z):
    if z >= 0:
        return 1 / (1 + math.exp(-z))
    e = math.exp(z)
    return e / (1 + e)


def fit_species(train):
    models = {}
    for species in sorted({r["species"] for r in train}):
        subset = [r for r in train if r["species"] == species]
        if {r["y"] for r in subset} != {0, 1}:
            raise ValueError("both labels needed in each training species")
        means = [sum(r["x"][j] for r in subset) / len(subset) for j in range(4)]
        scales = [(sum((r["x"][j] - means[j]) ** 2 for r in subset) / len(subset)) ** .5
                  for j in range(4)]
        if any(s == 0 for s in scales):
            raise ValueError("constant training feature")
        weights = [0.0] * 5
        for _ in range(STEPS):
            gradient = [0.0] * 5
            for row in subset:
                x = [1.0] + [(row["x"][j] - means[j]) / scales[j] for j in range(4)]
                error = sigmoid(sum(w * v for w, v in zip(weights, x))) - row["y"]
                for j in range(5):
                    gradient[j] += error * x[j]
            weights[0] -= RATE * gradient[0] / len(subset)
            for j in range(1, 5):
                weights[j] -= RATE * (gradient[j] / len(subset) + RIDGE * weights[j])
        models[species] = {"n": len(subset), "male": sum(r["y"] for r in subset),
                           "means": means, "scales": scales, "weights": weights}
    return models


def probability(row, model):
    x = [1.0] + [(row["x"][j] - model["means"][j]) / model["scales"][j]
                 for j in range(4)]
    return sigmoid(sum(w * v for w, v in zip(model["weights"], x)))


def predict(rows, models):
    if any(r["species"] not in models for r in rows):
        raise ValueError("unseen species in evaluation")
    return [probability(r, models[r["species"]]) for r in rows]


def report(rows, probabilities, threshold):
    counts = {"tp": 0, "tn": 0, "fp": 0, "fn": 0}
    for row, p in zip(rows, probabilities, strict=True):
        positive = p >= threshold
        counts[("t" if positive == bool(row["y"]) else "f") +
               ("p" if positive else "n")] += 1
    n = len(rows)
    actual_positive = counts["tp"] + counts["fn"]
    actual_negative = counts["tn"] + counts["fp"]
    return {"n": n, **counts,
            "errors": counts["fp"] + counts["fn"],
            "brier": sum((p - r["y"]) ** 2 for r, p in zip(rows, probabilities, strict=True)) / n,
            "false_negative_rate": counts["fn"] / actual_positive if actual_positive else None,
            "false_positive_rate": counts["fp"] / actual_negative if actual_negative else None}


def freeze():
    raw = read_raw()
    train, train_excluded = select(raw, SEASONS[0])
    validation, validation_excluded = select(raw, SEASONS[1])
    models = fit_species(train)
    vp = predict(validation, models)
    # A single global threshold; all choices use validation only.
    threshold = min(THRESHOLDS,
                    key=lambda t: (report(validation, vp, t)["errors"], abs(t - .5), t))
    baseline = [models[r["species"]]["male"] / models[r["species"]]["n"]
                for r in validation]
    plan = {"version": 1, "source_sha256": DATA_SHA256,
            "training_season": SEASONS[0], "validation_season": SEASONS[1],
            "holdout_season": SEASONS[2], "features": list(FEATURES),
            "steps": STEPS, "rate": RATE, "ridge": RIDGE,
            "training": {"included": len(train), "excluded": train_excluded},
            "validation": {"included": len(validation), "excluded": validation_excluded,
                           "model": report(validation, vp, threshold),
                           "species_prevalence_baseline_brier": report(validation, baseline, .5)["brier"]},
            "models": models, "threshold": threshold,
            "threshold_candidates": list(THRESHOLDS)}
    plan["plan_sha256"] = digest(plan)
    return plan


def evaluate(plan):
    unsigned = {k: v for k, v in plan.items() if k != "plan_sha256"}
    if plan.get("plan_sha256") != digest(unsigned):
        raise ValueError("plan fingerprint mismatch")
    if (plan.get("version"), plan.get("source_sha256"), plan.get("features"),
            plan.get("training_season"), plan.get("validation_season"),
            plan.get("holdout_season")) != (1, DATA_SHA256, list(FEATURES), *SEASONS):
        raise ValueError("unsupported plan/source")
    raw = read_raw()
    test, excluded = select(raw, SEASONS[2])
    probabilities = predict(test, plan["models"])
    baseline = [plan["models"][r["species"]]["male"] /
                plan["models"][r["species"]]["n"] for r in test]
    by_species = {}
    for species in sorted(plan["models"]):
        pairs = [(r, p) for r, p in zip(test, probabilities, strict=True)
                 if r["species"] == species]
        by_species[species] = report([r for r, _ in pairs], [p for _, p in pairs],
                                    plan["threshold"])
    overall = report(test, probabilities, plan["threshold"])
    if sum(x["n"] for x in by_species.values()) != overall["n"] or \
            any(sum(x[k] for x in by_species.values()) != overall[k]
                for k in ("tp", "tn", "fp", "fn")):
        raise AssertionError("species groups do not reconcile")
    errors = [{"source_row": r["source_row"], "species": r["species"],
               "actual_male": r["y"], "male_probability": round(p, 6),
               "type": "FP" if p >= plan["threshold"] else "FN"}
              for r, p in zip(test, probabilities, strict=True)
              if (p >= plan["threshold"]) != bool(r["y"])]
    return {"plan_sha256": plan["plan_sha256"], "source_sha256": DATA_SHA256,
            "holdout_season": SEASONS[2], "included": len(test), "excluded": excluded,
            "threshold": plan["threshold"], "overall": overall,
            "species_prevalence_baseline_brier": report(test, baseline, .5)["brier"],
            "by_species": by_species, "errors": errors,
            "scope": "Retrospective same-study season holdout, not the paper's model or an independent population/deployment validation."}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="command", required=True)
    sub.add_parser("freeze").add_argument("plan")
    ep = sub.add_parser("evaluate")
    ep.add_argument("plan")
    ep.add_argument("report")
    a = ap.parse_args()
    try:
        if a.command == "freeze":
            result, destination = freeze(), Path(a.plan)
        else:
            result = evaluate(json.loads(Path(a.plan).read_text(encoding="utf-8")))
            destination = Path(a.report)
        with destination.open("x", encoding="utf-8") as out:
            json.dump(result, out, ensure_ascii=False, indent=2, sort_keys=True)
            out.write("\n")
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f"penguin prediction failed: {exc}", file=sys.stderr)
        return 1
    print(json.dumps({"written": str(destination),
                      "plan_sha256": result["plan_sha256"]}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
