"""Independent original-CSV totals and multi-process fault/replay checks."""

import csv
import hashlib
import json
import sqlite3
import subprocess
import sys
import tempfile
from collections import defaultdict
from contextlib import closing
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PROGRAM = ROOT / "examples/research_penguins/versioned_corrections.py"
CSV = ROOT / "examples/research_penguins/penguins_raw.csv"
V2 = ROOT / "examples/research_penguins/teaching_correction_v2.json"
V3 = ROOT / "examples/research_penguins/teaching_correction_v3.json"


def call(db, command, *args, code=0):
    p = subprocess.run([sys.executable, str(PROGRAM), command, "--db", str(db),
                        *map(str, args)], capture_output=True, text=True, cwd=ROOT)
    assert p.returncode == code, (command, p.returncode, p.stderr, p.stdout)
    return json.loads(p.stdout) if code == 0 else p.stderr


def table_counts(db):
    with closing(sqlite3.connect(db)) as conn:
        return {table: conn.execute(f"SELECT count(*) FROM {table}").fetchone()[0]
                for table in ("snapshots", "raw_rows", "typed_rows", "report",
                              "correction_revisions", "correction_events", "revision_rows",
                              "revision_report")}


def original_groups():
    with CSV.open(newline="", encoding="utf-8-sig") as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == 344
    assert rows[4]["Species"].startswith("Adelie") and rows[4]["Sex"] == "FEMALE"
    assert rows[4]["Body Mass (g)"] == "3450"
    assert rows[153]["Species"].startswith("Gentoo") and rows[153]["Sex"] == "MALE"
    assert rows[153]["Body Mass (g)"] == "5700"
    groups = defaultdict(lambda: [0, 0])
    for row in rows:
        if row["Clutch Completion"] == "Yes" and row["Sex"] in ("MALE", "FEMALE") and row["Body Mass (g)"] != "NA":
            group = (row["Species"].split()[0], row["Sex"])
            groups[group][0] += 1
            groups[group][1] += int(row["Body Mass (g)"])
    return {k: tuple(v) for k, v in groups.items()}


def assert_group(view, expected):
    assert len(view["report"]) == 3
    for (species, sex), (n, total) in expected.items():
        assert view["report"][species][sex] == {"n": n, "mass_sum_g": total}


def main():
    sha = hashlib.sha256(CSV.read_bytes()).hexdigest()
    assert sha == "144f623143c9360fd77322a4f86acb06dc198814dbd2669724c63e6457b907bd"
    v1_groups = original_groups()
    v2_groups = dict(v1_groups)
    n, total = v2_groups[("Adelie", "FEMALE")]
    v2_groups[("Adelie", "FEMALE")] = (n, total + 100)
    v3_groups = dict(v2_groups)
    n, total = v3_groups[("Gentoo", "MALE")]
    v3_groups[("Gentoo", "MALE")] = (n - 1, total - 5700)
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        db = folder / "revisions.sqlite"
        base = call(db, "init")
        assert base["status"] == "created" and base["head"] == "v1"
        assert_group(base, v1_groups)
        expected_base_tables = {"snapshots": 1, "raw_rows": 344, "typed_rows": 344,
                                "report": 6, "correction_revisions": 1,
                                "correction_events": 0, "revision_rows": 344,
                                "revision_report": 6}
        assert table_counts(db) == expected_base_tables
        assert "parent revision unavailable" in call(db, "apply", "--events", V3, code=1)
        for failure in ("after_100_rows", "after_report"):
            assert "injected interruption" in call(db, "apply", "--events", V2,
                                                     "--fail-at", failure, code=1)
            assert table_counts(db) == expected_base_tables
            assert call(db, "show", "--revision", "v1")["head"] == "v1"
        v2 = call(db, "apply", "--events", V2)
        assert v2["status"] == "created" and v2["head"] == "v2"
        assert v2["retained_source_rows"] == v2["active_rows"] == 344
        assert_group(v2, v2_groups)
        assert table_counts(db) == {**expected_base_tables, "correction_revisions": 2,
                                    "correction_events": 1, "revision_rows": 688,
                                    "revision_report": 12}
        assert call(db, "apply", "--events", V2)["status"] == "existing"
        v3 = call(db, "apply", "--events", V3)
        assert v3["status"] == "created" and v3["head"] == "v3"
        assert v3["retained_source_rows"] == 344 and v3["active_rows"] == 343
        assert_group(v3, v3_groups)
        assert table_counts(db) == {**expected_base_tables, "correction_revisions": 3,
                                    "correction_events": 2, "revision_rows": 1032,
                                    "revision_report": 18}
        old = call(db, "show", "--revision", "v1")
        middle = call(db, "show", "--revision", "v2")
        assert old["head"] == middle["head"] == "v3"
        assert_group(old, v1_groups)
        assert_group(middle, v2_groups)
        assert call(db, "apply", "--events", V2)["status"] == "existing"
        assert call(db, "init")["head"] == "v3"  # Reopen/reinitialize cannot reset publication.
        with closing(sqlite3.connect(db)) as conn:
            assert conn.execute("SELECT correction_bytes FROM correction_revisions WHERE revision='v2'").fetchone()[0] == V2.read_bytes()
            assert conn.execute("SELECT correction_bytes FROM correction_revisions WHERE revision='v3'").fetchone()[0] == V3.read_bytes()
            assert conn.execute("SELECT active,mass_g FROM revision_rows WHERE revision='v1' AND row_no=154").fetchone() == (1, 5700)
            assert conn.execute("SELECT active,mass_g FROM revision_rows WHERE revision='v3' AND row_no=154").fetchone() == (0, 5700)
        altered = json.loads(V2.read_text())
        altered["events"][0]["new_mass_g"] = 3600
        different_v2 = folder / "changed-v2.json"
        different_v2.write_text(json.dumps(altered))
        assert "different contents" in call(db, "apply", "--events", different_v2, code=1)
        reused = json.loads(V3.read_text())
        reused["revision"] = "v4"
        reused["parent"] = "v3"
        reused["events"] = [{"event_id": "teach-mass-fix-row-5", "operation": "replace_mass",
                             "row_no": 5, "expected_mass_g": 3550, "new_mass_g": 3600}]
        reused_path = folder / "reused-event.json"
        reused_path.write_text(json.dumps(reused))
        assert "event id reused" in call(db, "apply", "--events", reused_path, code=1)
        reused["events"][0]["event_id"] = "new-id-wrong-old"
        reused["events"][0]["expected_mass_g"] = 3450
        reused_path.write_text(json.dumps(reused))
        assert "old mass mismatched" in call(db, "apply", "--events", reused_path, code=1)
        assert call(db, "show", "--revision", "v3")["head"] == "v3"
        # Commit the deliberate change before the next process checks it.
        with closing(sqlite3.connect(db)) as conn, conn:
            assert conn.execute("SELECT count(*) FROM correction_revisions WHERE revision='v4'").fetchone()[0] == 0
            assert conn.execute("SELECT count(*) FROM revision_rows WHERE revision='v4'").fetchone()[0] == 0
            assert [conn.execute(f"SELECT count(*) FROM {t}").fetchone()[0]
                    for t in ("snapshots", "raw_rows", "typed_rows", "report")] == [1, 344, 344, 6]
            conn.execute("UPDATE revision_report SET mass_sum_g=mass_sum_g+1 WHERE revision='v2' AND species='Adelie' AND sex='FEMALE'")
        assert "report differs from replay" in call(db, "apply", "--events", V2, code=1)
    result = {"base_sha256": sha, "synthetic_correction_sha256": {
                  "v2": hashlib.sha256(V2.read_bytes()).hexdigest(),
                  "v3": hashlib.sha256(V3.read_bytes()).hexdigest()},
              "v1": old, "v2": middle, "v3": v3,
              "checks": "two failure points rollback all revision artifacts; sequential independent processes; same-revision retry; conflict/old-value/event-ID rejection; original four tables retained; stored-report tamper detected"}
    if "--trace" in sys.argv:
        print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
    print("PASS versioned corrections: original CSV oracle, v1/v2/v3 totals, two rollback points, restart/retry, conflicts and immutable old reports")


if __name__ == "__main__":
    main()
