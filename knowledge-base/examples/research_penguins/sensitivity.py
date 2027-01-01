"""Finite-record sex-label and year sensitivity for the pinned penguin CSV.

No sampling distribution, population confidence interval or causal effect is estimated.
"""

from __future__ import annotations

import csv
import hashlib
import itertools
import json
from fractions import Fraction
from pathlib import Path

from describe import PINNED_SHA256, SPECIES, fixed_two


DATA = Path(__file__).with_name("penguins_raw.csv")
SEXES = ("MALE", "FEMALE")


def difference(rows: list[dict[str, str]]) -> Fraction:
    groups = {
        sex: [int(row["Body Mass (g)"]) for row in rows if row["Sex"] == sex]
        for sex in SEXES
    }
    if not all(groups.values()):
        raise ValueError("A sex group has no measured record")
    return Fraction(sum(groups["MALE"]), len(groups["MALE"])) - Fraction(
        sum(groups["FEMALE"]), len(groups["FEMALE"])
    )


def show(value: Fraction) -> str:
    from decimal import Decimal

    return fixed_two(Decimal(value.numerator) / Decimal(value.denominator))


def analyze_species(rows: list[dict[str, str]]) -> dict[str, object]:
    clutch = [row for row in rows if row["Clutch Completion"] == "Yes"]
    measured = [row for row in clutch if row["Body Mass (g)"] not in ("", "NA", ".")]
    known = [row for row in measured if row["Sex"] in SEXES]
    unknown = [row for row in measured if row["Sex"] not in SEXES]
    if len(unknown) > 20:
        raise ValueError("Too many label assignments to enumerate exhaustively")
    possible: list[Fraction] = []
    for labels in itertools.product(SEXES, repeat=len(unknown)):
        assigned = [dict(row, Sex=label) for row, label in zip(unknown, labels)]
        possible.append(difference(known + assigned))
    years = sorted({row["Date Egg"][:4] for row in known})
    year_table = {}
    for year in years:
        this = [row for row in known if row["Date Egg"].startswith(year)]
        other = [row for row in known if not row["Date Egg"].startswith(year)]
        year_table[year] = {
            "male_n": sum(row["Sex"] == "MALE" for row in this),
            "female_n": sum(row["Sex"] == "FEMALE" for row in this),
            "within_year_difference_g": show(difference(this)),
            "leave_year_out_difference_g": show(difference(other)),
        }
    return {
        "clutch_yes_n": len(clutch),
        "measured_clutch_yes_n": len(measured),
        "known_sex_measured_n": len(known),
        "unknown_sex_measured_n": len(unknown),
        "missing_mass_n": len(clutch) - len(measured),
        "known_only_difference_g": show(difference(known)),
        "all_binary_assignments_n": len(possible),
        "assignment_min_difference_g": show(min(possible)),
        "assignment_max_difference_g": show(max(possible)),
        "years": year_table,
    }


def main() -> None:
    raw = DATA.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if digest != PINNED_SHA256:
        raise ValueError("Pinned CSV changed; review source and calculations")
    rows = list(csv.DictReader(raw.decode("utf-8-sig").splitlines()))
    if len(rows) != 344 or not {"Species", "Sex", "Clutch Completion", "Body Mass (g)", "Date Egg"}.issubset(rows[0]):
        raise ValueError("Unexpected source shape")
    output = {
        "kind": "finite_record_sensitivity_not_population_inference",
        "source_sha256": digest,
        "target": "Clutch Completion=Yes records with measured body mass; missing sex binary-assigned within species",
        "caveat": "Bounds cover measured records only; no sampling interval, unmeasured body-mass bound, or population claim.",
        "species": {
            short: analyze_species([row for row in rows if row["Species"] == original])
            for original, short in SPECIES.items()
        },
    }
    print(json.dumps(output, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
