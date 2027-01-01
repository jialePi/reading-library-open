"""Cross-check finite-label bounds against the fixed plan and raw source rows."""

import csv
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "examples" / "research_penguins" / "holdout_label_bounds.py"
MODEL = EXAMPLE.with_name("sex_prediction_year_holdout.py")
CSV = ROOT / "examples" / "research_penguins" / "penguins_raw.csv"


def main():
    with tempfile.TemporaryDirectory() as workspace:
        frozen = Path(workspace) / "plan.json"
        evaluated = Path(workspace) / "result.json"
        subprocess.run([sys.executable, MODEL, "freeze", frozen], check=True)
        subprocess.run([sys.executable, MODEL, "evaluate", frozen, evaluated], check=True)
        result = json.loads(subprocess.check_output([sys.executable, EXAMPLE, "--plan", frozen]))
        plan = json.loads(frozen.read_text(encoding="utf-8"))
        prior = json.loads(evaluated.read_text(encoding="utf-8"))
    assert result["plan_sha256"] == prior["plan_sha256"] == plan["plan_sha256"]
    assert hashlib.sha256(CSV.read_bytes()).hexdigest() == result["source_sha256"]
    with CSV.open(newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    unknown = [(i, r) for i, r in enumerate(rows, 2)
               if r["studyName"] == "PAL0910" and r["Sex"] == "NA"]
    assert [i for i, _ in unknown] == [258, 270, 273]
    assert all(all(r[f] != "NA" for f in plan["features"]) for _, r in unknown[:2])
    assert all(r[f] == "NA" for f in plan["features"] for _, r in unknown[2:])
    assert (result["holdout_rows"], result["scoreable"], result["known_label_scored"],
            result["unscorable_source_rows"]) == (120, 119, 117, [273])
    assert result["known_errors"] == prior["overall"]["fp"] + prior["overall"]["fn"] == 16
    assert math.isclose(result["known_label_brier"], prior["overall"]["brier"], abs_tol=1e-14)
    expected_q = []
    for row_number, row in unknown[:2]:
        model = plan["models"][row["Species"]]
        z = model["weights"][0] + sum(
            model["weights"][j+1] * (float(row[f]) - model["means"][j]) /
            model["scales"][j] for j, f in enumerate(plan["features"]))
        q = 1 / (1 + math.exp(-z))
        expected_q.append(q)
        saved = next(item for item in result["unknown_label_scored"]
                     if item["source_row"] == row_number)
        assert math.isclose(saved["male_probability"], q, abs_tol=1e-14)
    q1, q2 = expected_q
    known_loss = 117 * prior["overall"]["brier"]
    expected = {
        (0, 0): (17, known_loss + q1*q1 + q2*q2),
        (0, 1): (16, known_loss + q1*q1 + (1-q2)**2),
        (1, 0): (18, known_loss + (1-q1)**2 + q2*q2),
        (1, 1): (17, known_loss + (1-q1)**2 + (1-q2)**2),
    }
    assert len(result["cases"]) == 4
    for case in result["cases"]:
        key = tuple(case["unknown_labels_male_by_row"][str(i)] for i, _ in unknown[:2])
        errors, loss = expected[key]
        assert case["errors"] == errors
        assert math.isclose(case["error_rate"], errors / 119, abs_tol=1e-14)
        assert math.isclose(case["brier"], loss / 119, abs_tol=1e-14)
        assert case["gentoo_errors"] == 5 + errors - 16
        assert math.isclose(case["gentoo_error_rate"], case["gentoo_errors"] / 43,
                            abs_tol=1e-14)
    assert result["scoreable_error_rate_bounds"] == [16/119, 18/119]
    assert result["gentoo_scoreable_error_rate_bounds"] == [5/43, 7/43]
    # Reject an altered plan rather than silently constructing different bounds.
    spec = importlib.util.spec_from_file_location("holdout_bounds", EXAMPLE)
    mod = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(EXAMPLE.parent))
    spec.loader.exec_module(mod)
    with tempfile.TemporaryDirectory() as tmp:
        fake = Path(tmp) / "plan.json"
        changed = dict(plan)
        changed["threshold"] = .35
        fake.write_text(json.dumps(changed))
        try:
            mod.analyze(fake)
        except ValueError as exc:
            assert "changed" in str(exc)
        else:
            raise AssertionError("altered plan accepted")
    print("PASS penguin label bounds: raw rows, independent frozen predictions, four label assignments, finite bounds, unscorable row and tampered plan")


if __name__ == "__main__":
    main()
