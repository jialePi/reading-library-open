"""Partial replication of Table 2 (SDI only) and a separate course decision experiment.

Run from a clean checkout with Python 3.11+. The source CSV stays read-only.
No label combination is treated as a recovered observation.
"""
from fractions import Fraction as F
from itertools import product
import json
import platform
from statistics import mean

from describe import SPECIES
import sex_prediction_year_holdout as model


# Gorman et al. (2014), doi:10.1371/journal.pone.0090081, Statistical methods
# (SDI sample sizes) and Table 2, last column in hundredths. These are targets,
# not inputs to the estimates. Order: four FEATURES, mean of all, mean without mass.
PUBLISHED = {
    "Adelie": (137, [-9, -8, -2, -20, -10, -6]),
    "Chinstrap": (54, [-11, -10, -5, -10, -9, -9]),
    "Gentoo": (116, [-8, -10, -4, -17, -10, -7]),
}


def hundredths(ratio):
    """Round exactly once, half away from zero, returning integer hundredths."""
    num, den = ratio.as_integer_ratio()
    magnitude = (200 * abs(num) + den) // (2 * den)
    return -magnitude if num < 0 else magnitude


def indices(measured):
    """Pairs of label and four measurements. Only complete records are allowed."""
    groups = {label: [x for sex, x in measured if sex == label] for label in ("FEMALE", "MALE")}
    if sum(map(len, groups.values())) != len(measured) or not all(groups.values()):
        raise ValueError("two known groups required")
    ratios = []
    for j in range(4):
        female, male = (mean(x[j] for x in groups[label]) for label in ("FEMALE", "MALE"))
        if min(female, male) <= 0:
            raise ValueError("positive measurements required")
        ratios.append((female - male) / min(female, male))
    return ratios + [mean(ratios), mean(ratios[:3])]


def table2(rows):
    result = {}
    for species, name in SPECIES.items():
        known, unknown = [], []
        for row in rows:
            if row["Species"] != species or row["Clutch Completion"] != "Yes":
                continue
            if any(row[field] in ("NA", "") for field in model.FEATURES):
                continue
            values = tuple(F(row[field]) for field in model.FEATURES)
            if row["Sex"] == "NA":
                unknown.append(values)
            else:
                known.append((row["Sex"], values))

        if len(unknown) > 5:
            raise ValueError("unexpected cohort for finite enumeration")
        exact = indices(known)
        base = list(map(hundredths, exact))
        paper_n, target = PUBLISHED[name]
        matches = 0
        for assignment in product(("FEMALE", "MALE"), repeat=len(unknown)):
            expanded = known + list(zip(assignment, unknown, strict=True))
            current = list(map(hundredths, indices(expanded)))
            matches += int(len(expanded) == paper_n and current == target)
        result[name] = {
            "paper_n": paper_n, "known_n": len(known), "missing_sex_n": len(unknown),
            "raw_indices": [round(float(x), 7) for x in exact],
            "paper_hundredths": target, "complete_cases_hundredths": base,
            "matching_cells": sum(x == y for x, y in zip(target, base, strict=True)),
            "assignments": 2 ** len(unknown), "matching_all_after_completion": matches,
        }
    return result


def loss(probability, actual, threshold):
    # The course model codes male as 1. Gorman et al. used female as 1.
    if probability >= threshold:
        return 2 if actual == 0 else 0
    return int(actual == 1)


def decision_experiment(rows):
    """Retrospective comparison. Thresholds are selected using PAL0809 only."""
    plan = model.freeze()
    val, _ = model.select(rows, model.SEASONS[1])
    scores = model.predict(val, plan["models"])
    costs = {t: sum(loss(p, r["y"], t) for p, r in zip(scores, val, strict=True))
             for t in model.THRESHOLDS}
    baseline = plan["threshold"]
    chosen = min(costs, key=lambda t: (costs[t], abs(t - 0.5), t))
    test, _ = model.select(rows, model.SEASONS[2])
    scores = model.predict(test, plan["models"])
    changed = [r["source_row"] for r, p in zip(test, scores, strict=True)
               if (p >= baseline) != (p >= chosen)]
    missing, rejected = {}, []
    for line, row in enumerate(rows, 2):
        if row["studyName"] != model.SEASONS[2] or row["Sex"] != "NA":
            continue
        if any(row[k] in ("NA", "") for k in model.FEATURES):
            rejected.append(line)
            continue
        values = tuple(float(row[k]) for k in model.FEATURES)
        missing[line] = model.probability({"x": values}, plan["models"][row["Species"]])
    if len(missing) != 2:
        raise ValueError("expected two missing labels among scoreable holdout records")

    def evaluate(t):
        counts = model.report(test, scores, t)
        known_cost = 2 * counts["fp"] + counts["fn"]
        scenarios = []
        for labels in product((0, 1), repeat=len(missing)):
            extra = sum(loss(p, y, t) for p, y in zip(missing.values(), labels, strict=True))
            scenarios.append(known_cost + extra + len(rejected) * 0.5)
        return {"threshold": t, "fp": counts["fp"], "fn": counts["fn"],
                "known_cost": known_cost, "costs_00_01_10_11": scenarios}

    return {"validation_costs": costs, "changed_holdout_lines": changed, "known": len(test),
            "missing_probabilities": {line: round(p, 7) for line, p in missing.items()},
            "rejected": rejected, "baseline": evaluate(baseline), "alternative": evaluate(chosen)}


def main():
    raw = model.read_raw()  # Reject any change to the pinned bytes before analysis.
    report = {"python": platform.python_version(), "csv_sha256": model.DATA_SHA256,
              "features": model.FEATURES, "paper_doi": "10.1371/journal.pone.0090081",
              "sdi_partial_replication": table2(raw), "course_reanalysis": decision_experiment(raw)}
    print(json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False))


if __name__ == "__main__":
    main()
