"""Refit the published penguin split with NumPy, independently of R.

Test sample numbers and candidate definitions adapted from Kaye et al. (2025),
Preparing the Palmer Penguins Data for the datasets Package in R, v0.1.0,
https://doi.org/10.5281/zenodo.14902740 (CC BY 4.0, https://creativecommons.org/licenses/by/4.0/).
Source actually checked: https://github.com/EllaKaye/penguins-datasets-r/blob/42932103400ae0bdf0a3fd7422345c815d247f62/analysis/Gorman_2014_reproduction.Rmd#L82-L116
The paper is Gorman et al. (2014), https://doi.org/10.1371/journal.pone.0090081.
"""
import argparse
import json
from itertools import combinations

import numpy as np

from describe import SPECIES
from load_snapshot import read_pinned
from sex_prediction_year_holdout import FEATURES

# Sample Number is local to a species. The eligible complement matches the
# notebook's training lists. No individual is assigned by file position.
TEST_IDS = {
    "Adelie": (6, 13, 15, 28, 35, 36, 37, 38, 44, 51, 53, 54, 55, 58, 59, 60,
               65, 68, 72, 75, 77, 79, 80, 82, 83, 86, 87, 90, 97, 100, 101, 103,
               106, 109, 110, 111, 114, 126, 127, 134, 135, 137, 141, 146),
    "Chinstrap": (4, 10, 11, 12, 14, 20, 21, 31, 36, 38, 44, 46, 49, 51, 59, 60, 62, 64),
    "Gentoo": (1, 3, 6, 8, 16, 17, 18, 19, 23, 29, 43, 45, 46, 51, 56, 57, 58,
               59, 61, 68, 71, 72, 74, 80, 81, 83, 87, 88, 92, 96, 100, 104, 107, 108,
               111, 113, 116, 122),
}
# Lines 200–217 list 15 models, including the null. L = bill length,
# D = bill depth, F = flipper length, M = mass. LFM is absent.
CANDIDATES = [indices for k in range(5) for indices in combinations(range(4), k)
              if indices != (0, 2, 3)]


def split(rows, species, test_ids):
    eligible = {}
    for row in rows:
        if (SPECIES[row["Species"]] != species or row["Clutch Completion"] != "Yes"
                or row["Sex"] not in ("FEMALE", "MALE")):
            continue
        key = int(row["Sample Number"])
        if key in eligible:
            raise ValueError("duplicate sample within species")
        eligible[key] = row
    if len(set(test_ids)) != len(test_ids) or not set(test_ids) <= eligible.keys():
        raise ValueError("duplicate or ineligible holdout sample")
    return ([eligible[i] for i in sorted(eligible.keys() - set(test_ids))],
            [eligible[i] for i in test_ids])


def fit(x, y):
    """Newton steps for these fixed, full-rank binomial GLMs with an intercept."""
    beta = np.zeros(x.shape[1])
    for _ in range(50):
        p = np.exp(-np.logaddexp(0, -(x @ beta)))
        info = x.T @ ((p * (1 - p))[:, None] * x)
        step = np.linalg.solve(info, x.T @ (y - p))
        beta += step
        if np.max(np.abs(step)) < 1e-10:
            loss = np.logaddexp(0, (1 - 2 * y) * (x @ beta)).sum()
            return beta, float(loss)
    raise ArithmeticError("no convergence")


def analyse(train, test):
    def design(rows):
        return np.array([[float(row[field]) for field in FEATURES] for row in rows])

    raw = design(train)
    center, scale = raw.mean(axis=0), raw.std(axis=0)
    n = len(train)
    x = np.column_stack((np.ones(n), (raw - center) / scale))
    y = np.array([int(row["Sex"] == "FEMALE") for row in train])
    fits = []
    for features in CANDIDATES:
        cols = [0] + [j + 1 for j in features]
        k = len(cols)
        beta, loss = fit(x[:, cols], y)
        intercept = beta[0] - beta[1:] @ (center / scale)[list(features)]
        fits.append({
            "model": "".join("LDFM"[j] for j in features) or "null",
            "k": k, "loss": loss, "aicc": 2 * loss + 2 * k + 2 * k * (k + 1) / (n - k - 1),
            "intercept": float(intercept), "cols": cols, "beta": beta,
        })

    # As in the R notebook, round deltas to three significant digits before
    # computing weights. Weight all 15 fits, even those omitted from Table 1.
    fits.sort(key=lambda f: f["aicc"])
    delta = np.array([float(f'{f["aicc"] - fits[0]["aicc"]:.3g}') for f in fits])
    weights = np.exp(-0.5 * delta)
    weights /= weights.sum()
    null_loss = next(f["loss"] for f in fits if f["model"] == "null")
    xt = np.column_stack((np.ones(len(test)), (design(test) - center) / scale))
    correct_label = np.array([row["Sex"] == "FEMALE" for row in test])
    selected = []
    for model, gap, weight in zip(fits, delta, weights, strict=True):
        if gap > 2:
            continue
        predicted = xt[:, model["cols"]] @ model["beta"] > 0  # p(female) > 0.5
        selected.append({
            "model": model["model"], "k": model["k"], "delta": float(gap),
            "delta_raw": model["aicc"] - fits[0]["aicc"],
            "weight": float(weight), "r2_mcfadden": 1 - model["loss"] / null_loss,
            "correct": int((predicted == correct_label).sum()),
            "errors": [int(row["Sample Number"]) for row, wrong in
                       zip(test, predicted != correct_label, strict=True) if wrong],
        })
    return {
        "train": n, "test": len(test), "candidates": len(fits), "selected": selected,
        "averaged_intercept": float(weights @ [f["intercept"] for f in fits]),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--swap", action="store_true", help="only the course variant, swap Chinstrap 3 and 20")
    args = parser.parse_args()
    digest, _, source_rows = read_pinned()
    if args.swap:
        holdout = {"Chinstrap": tuple(3 if i == 20 else i for i in TEST_IDS["Chinstrap"])}
    else:
        holdout = TEST_IDS
    result = {name: analyse(*split(source_rows, name, ids)) for name, ids in holdout.items()}
    print(json.dumps({"source_sha256": digest, "split": "course_swap" if args.swap else "author",
                      "species": result}, indent=2, allow_nan=False))
