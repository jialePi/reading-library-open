"""A bounded descriptive reanalysis of the pinned Palmer penguin raw CSV.

This is not a reproduction of Gorman et al.'s fitted models or Table 1/2.
"""

from __future__ import annotations

import csv
import hashlib
import json
from collections import Counter
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path


DATA = Path(__file__).with_name("penguins_raw.csv")
PINNED_SHA256 = "144f623143c9360fd77322a4f86acb06dc198814dbd2669724c63e6457b907bd"
SOURCE = (
    "https://github.com/allisonhorst/palmerpenguins/blob/"
    "8957207b78d6ccd1b4654a9dd9c9041b657478ab/inst/extdata/penguins_raw.csv"
)
SPECIES = {
    "Adelie Penguin (Pygoscelis adeliae)": "Adelie",
    "Chinstrap penguin (Pygoscelis antarctica)": "Chinstrap",
    "Gentoo penguin (Pygoscelis papua)": "Gentoo",
}


def fixed_two(value: Decimal) -> str:
    return str(value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def mass_summary(rows: list[dict[str, str]]) -> dict[str, object]:
    measured = {
        sex: [int(row["Body Mass (g)"]) for row in rows
              if row["Sex"] == sex and row["Body Mass (g)"] not in ("", "NA", ".")]
        for sex in ("MALE", "FEMALE")
    }
    if not measured["MALE"] or not measured["FEMALE"]:
        raise ValueError("Both sex groups need measured body masses")
    means = {sex: Decimal(sum(values)) / len(values) for sex, values in measured.items()}
    return {
        "eligible_records": len(rows),
        "measured_n": {sex: len(values) for sex, values in measured.items()},
        "mass_sum_g": {sex: sum(values) for sex, values in measured.items()},
        "mean_mass_g": {sex: fixed_two(means[sex]) for sex in means},
        "male_minus_female_mean_g": fixed_two(means["MALE"] - means["FEMALE"]),
    }


def main() -> None:
    data = DATA.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    if digest != PINNED_SHA256:
        raise ValueError("Pinned CSV changed; source and analysis must be reviewed again")
    rows = list(csv.DictReader(data.decode("utf-8-sig").splitlines()))
    required = {"Species", "Sex", "Clutch Completion", "Body Mass (g)", "Date Egg"}
    if not rows or not required.issubset(rows[0]):
        raise ValueError("Unexpected source columns")
    if any(row["Species"] not in SPECIES for row in rows):
        raise ValueError("Unexpected species")
    result: dict[str, object] = {
        "kind": "descriptive_reanalysis_not_original_model_reproduction",
        "source": SOURCE,
        "source_sha256": digest,
        "raw_records": len(rows),
        "inclusion_rule": "known MALE/FEMALE and Clutch Completion=Yes; body-mass means omit NA mass",
        "species": {},
    }
    by_species = result["species"]
    assert isinstance(by_species, dict)
    for original_name, short_name in SPECIES.items():
        source_rows = [row for row in rows if row["Species"] == original_name]
        known = [row for row in source_rows if row["Sex"] in ("MALE", "FEMALE")]
        eligible = [row for row in known if row["Clutch Completion"] == "Yes"]
        by_species[short_name] = {
            "raw_n": len(source_rows),
            "unknown_sex_n": sum(row["Sex"] not in ("MALE", "FEMALE") for row in source_rows),
            "clutch_no_n": sum(row["Clutch Completion"] != "Yes" for row in source_rows),
            "known_sex_n": len(known),
            "eligible_year_counts": dict(sorted(Counter(row["Date Egg"][:4] for row in eligible).items())),
            "primary_clutch_yes": mass_summary(eligible),
            "sensitivity_all_known_sex": mass_summary(known),
        }
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
