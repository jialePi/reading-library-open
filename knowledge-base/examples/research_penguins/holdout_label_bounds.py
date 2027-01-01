"""Finite-label sensitivity for the already frozen Palmer holdout model."""

import argparse
from itertools import product
import json
from pathlib import Path

import sex_prediction_year_holdout as model


ROOT = Path(__file__).resolve().parents[2]
PLAN_PATH = ROOT / "index" / "penguin-year-holdout-plan.json"


def score(row, plan):
    x = tuple(float(row[name]) for name in model.FEATURES)
    return model.probability({"species": row["Species"], "x": x},
                             plan["models"][row["Species"]])


def analyze(plan_path=PLAN_PATH):
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    unsigned = {k: v for k, v in plan.items() if k != "plan_sha256"}
    if plan.get("plan_sha256") != model.digest(unsigned):
        raise ValueError("frozen plan changed")
    if plan.get("source_sha256") != model.DATA_SHA256 or plan.get("holdout_season") != "PAL0910":
        raise ValueError("unsupported source or holdout")
    raw = model.read_raw()
    known, unknown, unscorable = [], [], []
    for physical_row, row in enumerate(raw, 2):
        if row["studyName"] != "PAL0910":
            continue
        if any(row[name] in ("NA", "") for name in model.FEATURES):
            unscorable.append(physical_row)
            continue
        p = score(row, plan)
        item = {"source_row": physical_row, "species": row["Species"],
                "male_probability": p, "predicted_male": int(p >= plan["threshold"])}
        if row["Sex"] == "MALE":
            known.append((item, 1))
        elif row["Sex"] == "FEMALE":
            known.append((item, 0))
        else:
            unknown.append(item)
    if len(known) != 117 or len(unknown) != 2 or len(unscorable) != 1:
        raise ValueError("unexpected fixed-cohort pattern")
    known_errors = sum(item["predicted_male"] != label for item, label in known)
    known_loss = sum((item["male_probability"] - label) ** 2 for item, label in known)
    cases = []
    for labels in product((0, 1), repeat=len(unknown)):
        errors = known_errors + sum(item["predicted_male"] != label
                                    for item, label in zip(unknown, labels, strict=True))
        loss = known_loss + sum((item["male_probability"] - label) ** 2
                                for item, label in zip(unknown, labels, strict=True))
        gentoo_known = [(item, label) for item, label in known
                        if item["species"].startswith("Gentoo")]
        gentoo_errors = sum(item["predicted_male"] != label for item, label in gentoo_known)
        gentoo_errors += sum(item["predicted_male"] != label for item, label
                             in zip(unknown, labels, strict=True)
                             if item["species"].startswith("Gentoo"))
        cases.append({"unknown_labels_male_by_row": {str(item["source_row"]): label
                                                       for item, label in zip(unknown, labels, strict=True)},
                      "errors": errors, "error_rate": errors / 119,
                      "brier": loss / 119, "gentoo_errors": gentoo_errors,
                      "gentoo_error_rate": gentoo_errors / 43})
    return {"source_sha256": model.DATA_SHA256, "plan_sha256": plan["plan_sha256"],
            "holdout_rows": 120, "scoreable": 119, "feature_coverage": 119 / 120,
            "known_label_scored": 117, "known_errors": known_errors,
            "known_label_error_rate": known_errors / 117,
            "known_label_brier": known_loss / 117,
            "unknown_label_scored": unknown,
            "unscorable_source_rows": unscorable,
            "cases": cases,
            "scoreable_error_rate_bounds": [min(c["error_rate"] for c in cases),
                                            max(c["error_rate"] for c in cases)],
            "scoreable_brier_bounds": [min(c["brier"] for c in cases),
                                       max(c["brier"] for c in cases)],
            "gentoo_scoreable_error_rate_bounds": [min(c["gentoo_error_rate"] for c in cases),
                                                    max(c["gentoo_error_rate"] for c in cases)],
            "scope": "Four attainable binary-label assignments for two scoreable unlabeled rows; one featureless row abstains. Finite-record sensitivity, not a confidence interval or future-population result."}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", type=Path, default=PLAN_PATH, help="Plan from sex_prediction_year_holdout.py freeze")
    args = parser.parse_args()
    if not args.plan.is_file():
        parser.error("请先运行 sex_prediction_year_holdout.py freeze plan.json，再使用 --plan plan.json")
    print(json.dumps(analyze(args.plan), ensure_ascii=False, indent=2, sort_keys=True))
