"""Check source boundary and independent arithmetic for the penguin sensitivity case."""

import csv
import hashlib
import importlib.util
import json
import subprocess
import sys
import tempfile
from decimal import Decimal, ROUND_HALF_UP
from fractions import Fraction
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CSV = ROOT / "examples/research_penguins/penguins_raw.csv"
PROGRAM = ROOT / "examples/research_penguins/sensitivity.py"
SAVED = ROOT / "index/penguin-sensitivity-results.json"
PIN = "144f623143c9360fd77322a4f86acb06dc198814dbd2669724c63e6457b907bd"


def main() -> None:
    raw = CSV.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == PIN
    rows = list(csv.DictReader(raw.decode("utf-8-sig").splitlines()))
    assert len(rows) == 344
    result = json.loads(subprocess.check_output([sys.executable, str(PROGRAM)], cwd=ROOT))
    if SAVED.exists():
        assert result == json.loads(SAVED.read_text(encoding="utf-8"))
        print("PASS local reference", SAVED.name)
    assert result["kind"] == "finite_record_sensitivity_not_population_inference"
    assert "confidence" not in json.dumps(result).lower().replace("no sampling interval", "")
    expected = {
        "Adelie": (138, 137, 132, 5, 1, 32, "604.05", "659.78"),
        "Chinstrap": (54, 54, 54, 0, 0, 1, "358.33", "358.33"),
        "Gentoo": (116, 116, 112, 4, 0, 16, "725.64", "790.95"),
    }
    for species, values in expected.items():
        item = result["species"][species]
        keys = (
            "clutch_yes_n", "measured_clutch_yes_n", "known_sex_measured_n",
            "unknown_sex_measured_n", "missing_mass_n", "all_binary_assignments_n",
            "assignment_min_difference_g", "assignment_max_difference_g",
        )
        assert tuple(item[key] for key in keys) == values
        groups = [r for r in rows if r["Species"].startswith(species)
                  and r["Clutch Completion"] == "Yes" and r["Sex"] in ("MALE", "FEMALE")]
        assert len(groups) == item["known_sex_measured_n"]
        for year, detail in item["years"].items():
            current = [r for r in groups if r["Date Egg"].startswith(year)]
            remaining = [r for r in groups if not r["Date Egg"].startswith(year)]
            assert len(current) == detail["male_n"] + detail["female_n"]
            assert 0 < len(current) < len(groups)
            for subset, output_key in ((current, "within_year_difference_g"), (remaining, "leave_year_out_difference_g")):
                males = [int(r["Body Mass (g)"]) for r in subset if r["Sex"] == "MALE"]
                females = [int(r["Body Mass (g)"]) for r in subset if r["Sex"] == "FEMALE"]
                delta = Fraction(sum(males), len(males)) - Fraction(sum(females), len(females))
                rounded = (Decimal(delta.numerator) / Decimal(delta.denominator)).quantize(
                    Decimal("0.01"), rounding=ROUND_HALF_UP
                )
                assert str(rounded) == detail[output_key]
    gentoo = [r for r in rows if r["Species"].startswith("Gentoo")
              and r["Clutch Completion"] == "Yes"]
    male = [int(r["Body Mass (g)"]) for r in gentoo if r["Sex"] == "MALE"]
    female = [int(r["Body Mass (g)"]) for r in gentoo if r["Sex"] == "FEMALE"]
    missing_sex = [int(r["Body Mass (g)"]) for r in gentoo if r["Sex"] == "NA"]
    assert (len(male), sum(male), len(female), sum(female), missing_sex) == (
        58, 317925, 54, 253700, [4100, 4650, 4725, 4875]
    )
    low = Fraction(sum(male) + sum(missing_sex), len(male) + len(missing_sex)) - Fraction(sum(female), len(female))
    high = Fraction(sum(male), len(male)) - Fraction(sum(female) + sum(missing_sex), len(female) + len(missing_sex))
    assert round(float(low), 2) == float(result["species"]["Gentoo"]["assignment_min_difference_g"])
    assert round(float(high), 2) == float(result["species"]["Gentoo"]["assignment_max_difference_g"])
    with tempfile.TemporaryDirectory() as directory:
        sys.path.insert(0, str(PROGRAM.parent))
        spec = importlib.util.spec_from_file_location("penguin_sensitivity", PROGRAM)
        module = importlib.util.module_from_spec(spec)
        assert spec and spec.loader
        spec.loader.exec_module(module)
        corrupt = Path(directory) / "penguins_raw.csv"
        corrupt.write_bytes(raw.replace(b"MALE", b"FEMALE", 1))
        module.DATA = corrupt
        try:
            module.main()
        except ValueError as error:
            assert "Pinned CSV changed" in str(error)
        else:
            raise AssertionError("Modified source was accepted")
    print("PASS: pinned 344 rows, finite-record counts and Gentoo extremes, year partitions and tamper refusal")


if __name__ == "__main__":
    main()
