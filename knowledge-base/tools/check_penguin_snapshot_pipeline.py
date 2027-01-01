"""Check file-to-SQLite provenance, grain, rollback, replay and query arithmetic."""

import csv
import json
import sqlite3
import subprocess
import sys
import tempfile
from collections import defaultdict
from contextlib import closing
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "examples/research_penguins"))
import load_snapshot as pipeline  # noqa: E402


def main() -> None:
    csv_path = ROOT / "examples/research_penguins/penguins_raw.csv"
    with csv_path.open(encoding="utf-8-sig", newline="") as stream:
        original = list(csv.DictReader(stream))
    described = json.loads(subprocess.check_output(
        [sys.executable, str(csv_path.with_name("describe.py"))], cwd=ROOT))
    with tempfile.TemporaryDirectory() as directory:
        db = Path(directory) / "snapshot.sqlite"
        with closing(sqlite3.connect(db, isolation_level=None)) as conn:
            try:
                pipeline.load(conn, fail_after_rows=100)
            except RuntimeError as error:
                assert "injected load interruption" in str(error)
            else:
                raise AssertionError("interrupted load unexpectedly committed")
        with closing(sqlite3.connect(db)) as conn:
            for table in ("snapshots", "raw_rows", "typed_rows", "report"):
                assert conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] == 0

        command = [sys.executable, str(ROOT / "examples/research_penguins/load_snapshot.py"), "--db", str(db)]
        created = json.loads(subprocess.check_output(command, cwd=ROOT))
        # Local archived reports are optional. Always verify against two live calculations.
        for stem, output in (("real-study", described), ("snapshot-pipeline", created)):
            archive = ROOT / "index" / f"penguin-{stem}-results.json"
            if archive.exists():
                assert output == json.loads(archive.read_text(encoding="utf-8"))
                print("PASS local reference", archive.name)
        assert set(created["report"]) == set(described["species"]) == {"Adelie", "Chinstrap", "Gentoo"}
        assert created["raw_rows"] == created["typed_rows"] == len(original) == 344
        assert created["unknown_sex_rows"] == 11 and created["missing_mass_rows"] == 2
        independent = defaultdict(lambda: [0, 0])
        for row in original:
            if row["Clutch Completion"] == "Yes" and row["Sex"] in ("MALE", "FEMALE") and row["Body Mass (g)"] != "NA":
                species = row["Species"].split()[0]
                independent[(species, row["Sex"])][0] += 1
                independent[(species, row["Sex"])][1] += int(row["Body Mass (g)"])
        for species, group in created["report"].items():
            previous = described["species"][species]["primary_clutch_yes"]
            for sex in ("MALE", "FEMALE"):
                assert group[sex] == {
                    "n": previous["measured_n"][sex],
                    "mass_sum_g": previous["mass_sum_g"][sex],
                }
                assert (group[sex]["n"], group[sex]["mass_sum_g"]) == tuple(independent[(species, sex)])
            assert group["male_minus_female_mean_g"] == previous["male_minus_female_mean_g"]

        again = json.loads(subprocess.check_output(command, cwd=ROOT))
        assert {**again, "load_status": "created"} == created
        assert again["load_status"] == "existing"
        with closing(sqlite3.connect(db)) as conn:
            assert [conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
                    for table in ("snapshots", "raw_rows", "typed_rows", "report")] == [1, 344, 344, 6]
            assert conn.execute("SELECT SUM(n) FROM report").fetchone()[0] == 298
            assert conn.execute("SELECT COUNT(*) FROM typed_rows WHERE sex IS NULL").fetchone()[0] == 11
            assert conn.execute("SELECT COUNT(*) FROM typed_rows WHERE mass_g IS NULL").fetchone()[0] == 2
            # Row ordinal identifies a physical CSV record; retain all 344 regardless of NULLs.
            assert conn.execute("SELECT MIN(row_no), MAX(row_no) FROM raw_rows").fetchone() == (1, 344)
            assert conn.execute("SELECT raw_bytes FROM snapshots").fetchone()[0] == csv_path.read_bytes()
            assert json.loads(conn.execute("SELECT raw_json FROM raw_rows WHERE row_no=1").fetchone()[0]) == original[0]
            assert json.loads(conn.execute("SELECT raw_json FROM raw_rows WHERE row_no=344").fetchone()[0]) == original[-1]

        corrupt = Path(directory) / "changed.csv"
        corrupt.write_bytes(csv_path.read_bytes().replace(b"MALE", b"FEMALE", 1))
        with closing(sqlite3.connect(db, isolation_level=None)) as conn:
            try:
                pipeline.load(conn, path=corrupt)
            except ValueError as error:
                assert "Pinned CSV changed" in str(error)
            else:
                raise AssertionError("Changed source was accepted")
            assert conn.execute("SELECT COUNT(*) FROM raw_rows").fetchone()[0] == 344
            conn.execute("UPDATE report SET mass_sum_g=mass_sum_g+1 WHERE species='Adelie' AND sex='MALE'")
            try:
                pipeline.load(conn)
            except ValueError as error:
                assert "differs from pinned input" in str(error)
            else:
                raise AssertionError("Tampered stored report was accepted")
    print("PASS: pinned 344 rows, six group sums versus independent CSV result, rollback, process restart/replay, changed source and stored-report tamper refusal")


if __name__ == "__main__":
    main()
