"""Check the pinned real-data lesson against source rows and published sample sizes."""

import csv
import hashlib
import json
import subprocess
import sys
import tempfile
from collections import Counter
from fractions import Fraction
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CSV = ROOT / "examples/research_penguins/penguins_raw.csv"
PROGRAM = ROOT / "examples/research_penguins/describe.py"
SAVED = ROOT / "index/penguin-real-study-results.json"
EXPECTED = {
    "Adelie": (152, 132, 88, 44),
    "Chinstrap": (68, 54, 36, 18),
    "Gentoo": (124, 112, 74, 38),
}


def main() -> None:
    data = CSV.read_bytes()
    assert hashlib.sha256(data).hexdigest() == (
        "144f623143c9360fd77322a4f86acb06dc198814dbd2669724c63e6457b907bd"
    )
    rows = list(csv.DictReader(data.decode("utf-8-sig").splitlines()))
    assert len(rows) == 344
    fresh = json.loads(subprocess.check_output([sys.executable, str(PROGRAM)], cwd=ROOT))
    if SAVED.exists():
        assert fresh == json.loads(SAVED.read_text(encoding="utf-8"))
        print("PASS local reference", SAVED.name)
    for species, (raw_n, eligible_n, train_n, test_n) in EXPECTED.items():
        original_rows = [row for row in rows if row["Species"].startswith(species)]
        assert len(original_rows) == raw_n
        valid = [row for row in original_rows if row["Sex"] in ("MALE", "FEMALE")
                 and row["Clutch Completion"] == "Yes"]
        assert len(valid) == eligible_n == train_n + test_n
        reported = fresh["species"][species]
        assert reported["raw_n"] == raw_n
        assert reported["primary_clutch_yes"]["eligible_records"] == eligible_n
        for sex in ("MALE", "FEMALE"):
            values = [int(row["Body Mass (g)"]) for row in valid
                      if row["Sex"] == sex and row["Body Mass (g)"] not in ("", "NA", ".")]
            assert reported["primary_clutch_yes"]["measured_n"][sex] == len(values)
            assert reported["primary_clutch_yes"]["mass_sum_g"][sex] == sum(values)
        sums = reported["primary_clutch_yes"]["mass_sum_g"]
        ns = reported["primary_clutch_yes"]["measured_n"]
        difference = Fraction(sums["MALE"], ns["MALE"]) - Fraction(sums["FEMALE"], ns["FEMALE"])
        assert abs(float(difference) - float(reported["primary_clutch_yes"]["male_minus_female_mean_g"])) < 0.0051
    gentoo = [row for row in rows if row["Species"].startswith("Gentoo")]
    counts = Counter((row["Sex"], row["Clutch Completion"]) for row in gentoo)
    assert sum(n for (sex, _), n in counts.items() if sex == "NA") == 5
    assert sum(n for (_, clutch), n in counts.items() if clutch == "No") == 8
    assert counts[("NA", "No")] == 1  # avoids double-counting exclusion reasons
    with tempfile.TemporaryDirectory() as directory:
        import importlib.util
        spec = importlib.util.spec_from_file_location("penguin_describe", PROGRAM)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        corrupt = Path(directory) / "penguins_raw.csv"
        corrupt.write_bytes(data.replace(b"MALE", b"FEMALE", 1))
        module.DATA = corrupt
        try:
            module.main()
        except ValueError as error:
            assert "Pinned CSV changed" in str(error)
        else:
            raise AssertionError("Modified source was accepted")
    print("PASS: original 344 rows; three published sample-count chains; independent sums; exclusion overlap; tamper refusal")


if __name__ == "__main__":
    main()
