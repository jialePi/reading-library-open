"""Independent CSV counts and prediction arithmetic for the retrospective lesson."""

import copy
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
PROGRAM = ROOT / "examples" / "research_penguins" / "sex_prediction_year_holdout.py"
DATA = ROOT / "examples" / "research_penguins" / "penguins_raw.csv"
spec = importlib.util.spec_from_file_location("penguin_year_holdout", PROGRAM)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def call(*args, code=0):
    p = subprocess.run([sys.executable, str(PROGRAM), *map(str, args)],
                       capture_output=True, text=True)
    assert p.returncode == code, (p.returncode, p.stdout, p.stderr)
    return p


def main():
    assert hashlib.sha256(DATA.read_bytes()).hexdigest() == module.DATA_SHA256
    with DATA.open(newline="", encoding="utf-8-sig") as stream:
        raw = list(csv.DictReader(stream))
    assert len(raw) == 344
    expected = {}
    for season in module.SEASONS:
        group = [r for r in raw if r["studyName"] == season]
        unknown = sum(r["Sex"] not in ("FEMALE", "MALE") for r in group)
        missing_with_known_sex = sum(r["Sex"] in ("FEMALE", "MALE") and
                                     any(r[f] in ("NA", "") for f in module.FEATURES)
                                     for r in group)
        expected[season] = (len(group), unknown, missing_with_known_sex,
                            len(group) - unknown - missing_with_known_sex)
    assert expected == {"PAL0708": (110, 7, 0, 103),
                        "PAL0809": (114, 1, 0, 113),
                        "PAL0910": (120, 3, 0, 117)}
    with tempfile.TemporaryDirectory() as tmp:
        plan_path, result_path = Path(tmp) / "plan.json", Path(tmp) / "result.json"
        call("freeze", plan_path)
        plan = json.loads(plan_path.read_text())
        call("evaluate", plan_path, result_path)
        result = json.loads(result_path.read_text())
        assert plan["training"]["included"] == 103
        assert plan["validation"]["included"] == 113
        assert result["included"] == 117
        assert plan["threshold"] == .5
        assert (plan["validation"]["model"]["tp"], plan["validation"]["model"]["tn"],
                plan["validation"]["model"]["fp"], plan["validation"]["model"]["fn"]) == (56, 52, 4, 1)
        assert (result["overall"]["tp"], result["overall"]["tn"],
                result["overall"]["fp"], result["overall"]["fn"]) == (52, 49, 9, 7)
        # Recompute the fixed model's holdout scores without calling its prediction/report helpers.
        counts = {"tp": 0, "tn": 0, "fp": 0, "fn": 0}
        brier_total = 0.0
        baseline_total = 0.0
        group_counts = {species: {k: 0 for k in counts} for species in plan["models"]}
        for csv_row in raw:
            if csv_row["studyName"] != "PAL0910" or csv_row["Sex"] not in ("MALE", "FEMALE"):
                continue
            if any(csv_row[f] in ("", "NA") for f in module.FEATURES):
                continue
            model = plan["models"][csv_row["Species"]]
            x = [float(csv_row[f]) for f in module.FEATURES]
            z = model["weights"][0] + sum(
                model["weights"][j + 1] * (x[j] - model["means"][j]) / model["scales"][j]
                for j in range(4))
            p = 1 / (1 + math.exp(-z))
            truth = int(csv_row["Sex"] == "MALE")
            positive = p >= plan["threshold"]
            key = ("t" if positive == bool(truth) else "f") + ("p" if positive else "n")
            counts[key] += 1
            group_counts[csv_row["Species"]][key] += 1
            brier_total += (p - truth) ** 2
            baseline = model["male"] / model["n"]
            baseline_total += (baseline - truth) ** 2
        assert counts == {k: result["overall"][k] for k in counts}
        assert abs(brier_total / 117 - result["overall"]["brier"]) < 1e-13
        assert abs(baseline_total / 117 - result["species_prevalence_baseline_brier"]) < 1e-13
        assert all(group_counts[s] == {k: result["by_species"][s][k] for k in counts}
                   for s in group_counts)
        assert len(result["errors"]) == 16
        assert sum(x["type"] == "FP" for x in result["errors"]) == 9
        # Mutating the entire holdout season cannot alter a training/validation freeze.
        altered = copy.deepcopy(raw)
        for row in altered:
            if row["studyName"] == "PAL0910":
                row["Sex"] = "NA"
                row["Body Mass (g)"] = "99999"
        original_reader = module.read_raw
        module.read_raw = lambda: altered
        try:
            assert module.freeze() == plan
        finally:
            module.read_raw = original_reader
        tampered = dict(plan)
        tampered["threshold"] = .35
        plan_path.write_text(json.dumps(tampered))
        assert "fingerprint" in call("evaluate", plan_path, Path(tmp) / "bad.json", code=1).stderr
        call("freeze", Path(tmp) / "plan2.json")
        assert "exists" in call("evaluate", Path(tmp) / "plan2.json", result_path, code=1).stderr
    print("PASS penguin year holdout: raw cohort/attrition, validation freeze isolation, independent holdout arithmetic, plan tamper and output overwrite")


if __name__ == "__main__":
    main()
