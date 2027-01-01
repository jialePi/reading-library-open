"""Load one pinned penguin CSV into a traceable SQLite analysis snapshot.

The row ordinal identifies a row *within this file*, not a biological individual.
This is a batch teaching example, not the original paper's model or an ETL service.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sqlite3
from collections import defaultdict
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

from describe import DATA, PINNED_SHA256, SOURCE, SPECIES


RULE = "clutch_yes_known_sex_measured_mass_v1"
REQUIRED = [
    "studyName", "Sample Number", "Species", "Region", "Island", "Stage",
    "Individual ID", "Clutch Completion", "Date Egg", "Culmen Length (mm)",
    "Culmen Depth (mm)", "Flipper Length (mm)", "Body Mass (g)", "Sex",
    "Delta 15 N (o/oo)", "Delta 13 C (o/oo)", "Comments",
]


def read_pinned(path: Path = DATA) -> tuple[str, bytes, list[dict[str, str]]]:
    raw = path.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if digest != PINNED_SHA256:
        raise ValueError("Pinned CSV changed; source and rule require review")
    rows = list(csv.DictReader(raw.decode("utf-8-sig").splitlines()))
    if len(rows) != 344 or list(rows[0]) != REQUIRED or any(None in row for row in rows):
        raise ValueError("Unexpected CSV shape")
    return digest, raw, rows


def typed_row(row: dict[str, str]) -> tuple[str, int, int, str | None, int | None]:
    if row["Species"] not in SPECIES or row["Clutch Completion"] not in ("Yes", "No"):
        raise ValueError("Unexpected species or clutch value")
    if row["Sex"] not in ("MALE", "FEMALE", "NA"):
        raise ValueError("Unexpected sex value")
    try:
        year = date.fromisoformat(row["Date Egg"]).year
    except ValueError as error:
        raise ValueError("Invalid egg date") from error
    mass_text = row["Body Mass (g)"]
    if mass_text == "NA":
        mass = None
    elif mass_text.isdecimal() and int(mass_text) > 0:
        mass = int(mass_text)
    else:
        raise ValueError("Invalid body mass")
    return SPECIES[row["Species"]], year, row["Clutch Completion"] == "Yes", (
        None if row["Sex"] == "NA" else row["Sex"]
    ), mass


def initialize(conn: sqlite3.Connection) -> None:
    conn.execute("PRAGMA foreign_keys=ON")
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS snapshots (
            sha TEXT PRIMARY KEY, source_uri TEXT NOT NULL,
            rule TEXT NOT NULL, row_count INTEGER NOT NULL CHECK(row_count > 0),
            raw_bytes BLOB NOT NULL
        );
        CREATE TABLE IF NOT EXISTS raw_rows (
            sha TEXT NOT NULL REFERENCES snapshots(sha),
            row_no INTEGER NOT NULL CHECK(row_no > 0),
            raw_json TEXT NOT NULL,
            PRIMARY KEY (sha, row_no)
        );
        CREATE TABLE IF NOT EXISTS typed_rows (
            sha TEXT NOT NULL, row_no INTEGER NOT NULL,
            species TEXT NOT NULL CHECK(species IN ('Adelie','Chinstrap','Gentoo')),
            egg_year INTEGER NOT NULL,
            clutch_yes INTEGER NOT NULL CHECK(clutch_yes IN (0,1)),
            sex TEXT CHECK(sex IN ('MALE','FEMALE')),
            mass_g INTEGER CHECK(mass_g > 0),
            PRIMARY KEY (sha, row_no),
            FOREIGN KEY (sha,row_no) REFERENCES raw_rows(sha,row_no)
        );
        CREATE TABLE IF NOT EXISTS report (
            sha TEXT NOT NULL REFERENCES snapshots(sha),
            rule TEXT NOT NULL,
            species TEXT NOT NULL,
            sex TEXT NOT NULL,
            n INTEGER NOT NULL CHECK(n > 0),
            mass_sum_g INTEGER NOT NULL CHECK(mass_sum_g > 0),
            PRIMARY KEY (sha, rule, species, sex)
        );
    """)


def expected(rows: list[dict[str, str]]) -> tuple[list[tuple], list[tuple], dict]:
    raw_records = []
    typed_records = []
    groups = defaultdict(lambda: [0, 0])
    for ordinal, row in enumerate(rows, 1):
        raw_records.append((ordinal, json.dumps(row, sort_keys=True, ensure_ascii=False)))
        species, year, clutch, sex, mass = typed_row(row)
        typed_records.append((ordinal, species, year, int(clutch), sex, mass))
        if clutch and sex is not None and mass is not None:
            groups[(species, sex)][0] += 1
            groups[(species, sex)][1] += mass
    return raw_records, typed_records, dict(groups)


def verify(conn: sqlite3.Connection, sha: str, raw: bytes, raw_records: list[tuple], typed_records: list[tuple], groups: dict) -> None:
    snapshot = conn.execute("SELECT source_uri,rule,row_count,raw_bytes FROM snapshots WHERE sha=?", (sha,)).fetchone()
    if snapshot != (SOURCE, RULE, len(raw_records), raw):
        raise ValueError("Snapshot metadata mismatch")
    actual_raw = conn.execute("SELECT row_no,raw_json FROM raw_rows WHERE sha=? ORDER BY row_no", (sha,)).fetchall()
    actual_typed = conn.execute(
        "SELECT row_no,species,egg_year,clutch_yes,sex,mass_g FROM typed_rows WHERE sha=? ORDER BY row_no", (sha,)
    ).fetchall()
    actual_report = conn.execute(
        "SELECT species,sex,n,mass_sum_g FROM report WHERE sha=? AND rule=? ORDER BY species,sex", (sha, RULE)
    ).fetchall()
    expected_report = [(s, x, *counts) for (s, x), counts in sorted(groups.items())]
    if actual_raw != raw_records or actual_typed != typed_records or actual_report != expected_report:
        raise ValueError("Stored source, typed records, or report differs from pinned input")


def load(conn: sqlite3.Connection, path: Path = DATA, fail_after_rows: int | None = None) -> dict:
    sha, raw, rows = read_pinned(path)
    raw_records, typed_records, groups = expected(rows)
    initialize(conn)
    conn.execute("BEGIN IMMEDIATE")
    try:
        exists = conn.execute("SELECT 1 FROM snapshots WHERE sha=?", (sha,)).fetchone() is not None
        if not exists:
            conn.execute("INSERT INTO snapshots VALUES (?,?,?,?,?)", (sha, SOURCE, RULE, len(rows), raw))
            for (ordinal, raw_json), typed in zip(raw_records, typed_records):
                conn.execute("INSERT INTO raw_rows VALUES (?,?,?)", (sha, ordinal, raw_json))
                conn.execute("INSERT INTO typed_rows VALUES (?,?,?,?,?,?,?)", (sha, *typed))
                if fail_after_rows == ordinal:
                    raise RuntimeError("injected load interruption")
            conn.execute("""
                INSERT INTO report (sha,rule,species,sex,n,mass_sum_g)
                SELECT ?,?,species,sex,COUNT(*),SUM(mass_g)
                FROM typed_rows
                WHERE sha=? AND clutch_yes=1 AND sex IS NOT NULL AND mass_g IS NOT NULL
                GROUP BY species,sex
            """, (sha, RULE, sha))
        verify(conn, sha, raw, raw_records, typed_records, groups)
        conn.execute("COMMIT")
    except Exception:
        conn.execute("ROLLBACK")
        raise
    report_rows = conn.execute(
        "SELECT species,sex,n,mass_sum_g FROM report WHERE sha=? AND rule=? ORDER BY species,sex", (sha, RULE)
    ).fetchall()
    summary = {}
    for species, sex, n, mass_sum in report_rows:
        summary.setdefault(species, {})[sex] = {"n": n, "mass_sum_g": mass_sum}
    for species, pair in summary.items():
        male, female = pair["MALE"], pair["FEMALE"]
        delta = Decimal(male["mass_sum_g"]) / male["n"] - Decimal(female["mass_sum_g"]) / female["n"]
        pair["male_minus_female_mean_g"] = str(delta.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))
    return {
        "kind": "pinned_source_batch_snapshot_not_population_inference",
        "source_sha256": sha, "source_uri": SOURCE, "rule": RULE,
        "load_status": "existing" if exists else "created",
        "raw_rows": len(raw_records), "typed_rows": len(typed_records),
        "unknown_sex_rows": sum(row[4] is None for row in typed_records),
        "missing_mass_rows": sum(row[5] is None for row in typed_records),
        "report": summary,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, required=True, help="SQLite output path")
    args = parser.parse_args()
    with sqlite3.connect(args.db, isolation_level=None) as conn:
        print(json.dumps(load(conn), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
