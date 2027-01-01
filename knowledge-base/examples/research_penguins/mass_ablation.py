"""Retrospective, paired comparison of four mass predictors on one pinned season."""
from collections import defaultdict
from fractions import Fraction
import json

from describe import SPECIES
from load_snapshot import read_pinned


def fit(train, by_species, flipper):
    """One intercept per group. Estimate the shared slope from within-group variation."""
    groups = defaultdict(list)
    for _, species, length, mass in train:
        groups[species if by_species else "all"].append((length, mass))
    if not groups:
        raise ValueError("empty training set")
    centers = {}
    xx = xy = 0
    for key, pairs in groups.items():
        x = Fraction(sum(length for length, _ in pairs), len(pairs))
        y = Fraction(sum(mass for _, mass in pairs), len(pairs))
        centers[key] = x, y
        for length, mass in pairs:
            xx += (length - x) ** 2
            xy += (length - x) * (mass - y)
    if flipper and xx == 0:
        raise ValueError("no within-group variation in flipper length")
    slope = xy / xx if flipper else 0
    intercepts = {key: y - slope * x for key, (x, y) in centers.items()}
    return slope, intercepts


def score(errors):
    line, worst = max(errors, key=lambda pair: abs(pair[1]))
    return {
        "n": len(errors),
        "mae_g": float(round(sum(abs(e) for _, e in errors) / len(errors), 6)),
        "bias_g": float(round(sum(e for _, e in errors) / len(errors), 6)),
        "worst_line": line,
        "worst_signed_g": float(round(worst, 6)),
    }


def experiment(rows):
    seasons = {"PAL0708": [], "PAL0809": [], "PAL0910": []}
    skipped = []
    for line, row in enumerate(rows, 2):
        length, mass = row["Flipper Length (mm)"], row["Body Mass (g)"]
        if length in ("NA", "") or mass in ("NA", ""):
            skipped.append(line)
            continue
        seasons[row["studyName"]].append((line, SPECIES[row["Species"]], int(length), int(mass)))
    train = seasons["PAL0708"] + seasons["PAL0809"]
    test = seasons["PAL0910"]
    models = {}
    for name, by_species, flipper in (("mean", False, False), ("species", True, False),
                                      ("flipper", False, True), ("both", True, True)):
        slope, intercepts = fit(train, by_species, flipper)
        errors = defaultdict(list)
        for line, species, length, mass in test:
            estimate = intercepts[species if by_species else "all"] + slope * length
            for group in ("all", species):
                errors[group].append((line, estimate - mass))
        models[name] = {
            "slope": str(slope),
            "intercepts": {key: str(value) for key, value in intercepts.items()},
            "test": {key: score(values) for key, values in errors.items()},
        }
    return {"included": {key: len(value) for key, value in seasons.items()},
            "excluded_lines": skipped, "models": models}


if __name__ == "__main__":
    digest, _, rows = read_pinned()
    print(json.dumps({"source_sha256": digest, **experiment(rows)}, indent=2))
