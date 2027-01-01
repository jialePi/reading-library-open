"""Synthetic correction/withdrawal revisions over one pinned CSV snapshot.

SQLite teaching model: no real Palmer data correction, stream processor or power-loss test.
"""

import argparse
import hashlib
import json
import re
import sqlite3
from pathlib import Path
import sys

import load_snapshot as base


SOURCE_SHA = base.PINNED_SHA256
KIND = "library-authored-synthetic-correction-not-source-data"


def schema(conn):
    conn.execute("PRAGMA foreign_keys=ON")
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS correction_revisions (
            revision TEXT PRIMARY KEY, parent TEXT REFERENCES correction_revisions(revision),
            base_sha TEXT NOT NULL REFERENCES snapshots(sha),
            correction_sha TEXT, correction_bytes BLOB
        );
        CREATE TABLE IF NOT EXISTS correction_events (
            event_id TEXT PRIMARY KEY, revision TEXT NOT NULL REFERENCES correction_revisions(revision),
            row_no INTEGER NOT NULL, operation TEXT NOT NULL,
            expected_mass_g INTEGER NOT NULL, new_mass_g INTEGER
        );
        CREATE TABLE IF NOT EXISTS revision_rows (
            revision TEXT NOT NULL REFERENCES correction_revisions(revision),
            row_no INTEGER NOT NULL, active INTEGER NOT NULL CHECK(active IN (0,1)),
            species TEXT NOT NULL, egg_year INTEGER NOT NULL,
            clutch_yes INTEGER NOT NULL, sex TEXT, mass_g INTEGER,
            PRIMARY KEY (revision,row_no)
        );
        CREATE TABLE IF NOT EXISTS revision_report (
            revision TEXT NOT NULL REFERENCES correction_revisions(revision),
            species TEXT NOT NULL, sex TEXT NOT NULL,
            n INTEGER NOT NULL CHECK(n>0), mass_sum_g INTEGER NOT NULL CHECK(mass_sum_g>0),
            PRIMARY KEY (revision,species,sex)
        );
        CREATE TABLE IF NOT EXISTS revision_head (
            singleton INTEGER PRIMARY KEY CHECK(singleton=1),
            revision TEXT NOT NULL REFERENCES correction_revisions(revision)
        );
    """)


def rows_for(conn, revision):
    return [tuple(r) for r in conn.execute("""
        SELECT row_no,active,species,egg_year,clutch_yes,sex,mass_g
        FROM revision_rows WHERE revision=? ORDER BY row_no
    """, (revision,))]


def report_for_rows(rows):
    groups = {}
    for _, active, species, _, clutch, sex, mass in rows:
        if active and clutch and sex is not None and mass is not None:
            n, total = groups.get((species, sex), (0, 0))
            groups[(species, sex)] = (n + 1, total + mass)
    return [(species, sex, n, total) for (species, sex), (n, total) in sorted(groups.items())]


def check_materialized(conn, revision, expected_rows):
    if rows_for(conn, revision) != expected_rows:
        raise ValueError("stored revision rows differ from replay")
    expected_report = report_for_rows(expected_rows)
    saved_report = conn.execute("""
        SELECT species,sex,n,mass_sum_g FROM revision_report
        WHERE revision=? ORDER BY species,sex
    """, (revision,)).fetchall()
    if saved_report != expected_report:
        raise ValueError("stored revision report differs from replay")


def initialize(conn):
    base.load(conn)  # Independently verifies the pinned original source and original four tables.
    schema(conn)
    original = [tuple(r) for r in conn.execute("""
        SELECT row_no,1,species,egg_year,clutch_yes,sex,mass_g
        FROM typed_rows WHERE sha=? ORDER BY row_no
    """, (SOURCE_SHA,))]
    if len(original) != 344:
        raise ValueError("unexpected original typed cohort")
    conn.execute("BEGIN IMMEDIATE")
    try:
        exists = conn.execute("SELECT 1 FROM correction_revisions WHERE revision='v1'").fetchone()
        if not exists:
            conn.execute("INSERT INTO correction_revisions VALUES ('v1',NULL,?,NULL,NULL)", (SOURCE_SHA,))
            conn.executemany("INSERT INTO revision_rows VALUES (?,?,?,?,?,?,?,?)",
                             [("v1", *r) for r in original])
            conn.executemany("INSERT INTO revision_report VALUES (?,?,?,?,?)",
                             [("v1", *r) for r in report_for_rows(original)])
            conn.execute("INSERT INTO revision_head VALUES (1,'v1')")
        else:
            row = conn.execute("SELECT parent,base_sha,correction_sha,correction_bytes FROM correction_revisions WHERE revision='v1'").fetchone()
            if row != (None, SOURCE_SHA, None, None):
                raise ValueError("base revision metadata changed")
            check_materialized(conn, "v1", original)
            if conn.execute("SELECT count(*) FROM revision_head").fetchone()[0] != 1:
                raise ValueError("missing/duplicate head")
        conn.execute("COMMIT")
    except Exception:
        conn.execute("ROLLBACK")
        raise
    return "existing" if exists else "created"


def parse_correction(raw):
    item = json.loads(raw)
    if type(item) is not dict or set(item) != {"kind", "base_sha256", "revision", "parent", "events"}:
        raise ValueError("invalid correction envelope")
    rev, parent = item["revision"], item["parent"]
    if item["kind"] != KIND or item["base_sha256"] != SOURCE_SHA or \
            type(rev) is not str or type(parent) is not str or \
            not re.fullmatch(r"v[1-9][0-9]*", rev) or int(rev[1:]) < 2 or \
            not re.fullmatch(r"v[1-9][0-9]*", parent) or \
            int(rev[1:]) != int(parent[1:]) + 1:
        raise ValueError("invalid source or consecutive revision")
    events = item["events"]
    if type(events) is not list or not events:
        raise ValueError("nonempty event list required")
    seen_ids, seen_rows = set(), set()
    for event in events:
        if type(event) is not dict or event.get("operation") not in ("replace_mass", "withdraw"):
            raise ValueError("unknown correction operation")
        keys = {"event_id", "operation", "row_no", "expected_mass_g"}
        if event["operation"] == "replace_mass":
            keys.add("new_mass_g")
        if set(event) != keys or type(event["event_id"]) is not str or not event["event_id"] or \
                type(event["row_no"]) is not int or not 1 <= event["row_no"] <= 344 or \
                type(event["expected_mass_g"]) is not int or event["expected_mass_g"] <= 0:
            raise ValueError("invalid correction fields")
        if event["operation"] == "replace_mass" and (type(event["new_mass_g"]) is not int or
                event["new_mass_g"] <= 0 or event["new_mass_g"] == event["expected_mass_g"]):
            raise ValueError("invalid replacement mass")
        if event["event_id"] in seen_ids or event["row_no"] in seen_rows:
            raise ValueError("duplicate event id or corrected row in revision")
        seen_ids.add(event["event_id"])
        seen_rows.add(event["row_no"])
    return item


def replay(parent_rows, events):
    by_row = {r[0]: list(r) for r in parent_rows}
    for event in events:
        row = by_row.get(event["row_no"])
        if row is None or row[1] != 1 or row[6] != event["expected_mass_g"]:
            raise ValueError("corrected row missing, withdrawn or old mass mismatched")
        if event["operation"] == "replace_mass":
            row[6] = event["new_mass_g"]
        else:
            row[1] = 0  # Keep the source row and old value as historical evidence.
    return [tuple(by_row[k]) for k in sorted(by_row)]


def apply(conn, path, fail_at=None):
    if fail_at not in (None, "after_100_rows", "after_report"):
        raise ValueError("unknown failure point")
    raw = Path(path).read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    item = parse_correction(raw)
    revision, parent = item["revision"], item["parent"]
    conn.execute("BEGIN IMMEDIATE")
    try:
        parent_record = conn.execute("SELECT base_sha FROM correction_revisions WHERE revision=?", (parent,)).fetchone()
        if parent_record != (SOURCE_SHA,):
            raise ValueError("parent revision unavailable or wrong source")
        candidate = replay(rows_for(conn, parent), item["events"])
        existing = conn.execute("SELECT parent,base_sha,correction_sha,correction_bytes FROM correction_revisions WHERE revision=?", (revision,)).fetchone()
        if existing:
            if existing != (parent, SOURCE_SHA, digest, raw):
                raise ValueError("revision identifier has different contents")
            actual_events = conn.execute("SELECT event_id,row_no,operation,expected_mass_g,new_mass_g FROM correction_events WHERE revision=? ORDER BY event_id", (revision,)).fetchall()
            wanted_events = sorted((e["event_id"], e["row_no"], e["operation"],
                                    e["expected_mass_g"], e.get("new_mass_g")) for e in item["events"])
            if actual_events != wanted_events:
                raise ValueError("stored correction events differ")
            check_materialized(conn, revision, candidate)
            status = "existing"
        else:
            head = conn.execute("SELECT revision FROM revision_head WHERE singleton=1").fetchone()
            if head != (parent,):
                raise ValueError("stale parent: current head differs")
            for event in item["events"]:
                if conn.execute("SELECT 1 FROM correction_events WHERE event_id=?", (event["event_id"],)).fetchone():
                    raise ValueError("event id reused in another revision")
            conn.execute("INSERT INTO correction_revisions VALUES (?,?,?,?,?)",
                         (revision, parent, SOURCE_SHA, digest, raw))
            conn.executemany("INSERT INTO correction_events VALUES (?,?,?,?,?,?)",
                             [(e["event_id"], revision, e["row_no"], e["operation"],
                               e["expected_mass_g"], e.get("new_mass_g")) for e in item["events"]])
            for ordinal, row in enumerate(candidate, 1):
                conn.execute("INSERT INTO revision_rows VALUES (?,?,?,?,?,?,?,?)", (revision, *row))
                if fail_at == "after_100_rows" and ordinal == 100:
                    raise RuntimeError("injected interruption after 100 revision rows")
            conn.executemany("INSERT INTO revision_report VALUES (?,?,?,?,?)",
                             [(revision, *r) for r in report_for_rows(candidate)])
            if fail_at == "after_report":
                raise RuntimeError("injected interruption before head publish")
            changed = conn.execute("UPDATE revision_head SET revision=? WHERE singleton=1 AND revision=?",
                                   (revision, parent)).rowcount
            if changed != 1:
                raise ValueError("head compare-and-swap failed")
            check_materialized(conn, revision, candidate)
            status = "created"
        conn.execute("COMMIT")
    except Exception:
        conn.execute("ROLLBACK")
        raise
    return status


def view(conn, revision):
    metadata = conn.execute("SELECT parent,base_sha,correction_sha FROM correction_revisions WHERE revision=?",
                            (revision,)).fetchone()
    if metadata is None:
        raise ValueError("unknown revision")
    rows = rows_for(conn, revision)
    check_materialized(conn, revision, rows)
    groups = {}
    for species, sex, n, total in report_for_rows(rows):
        groups.setdefault(species, {})[sex] = {"n": n, "mass_sum_g": total}
    return {"revision": revision, "parent": metadata[0], "base_sha256": metadata[1],
            "correction_sha256": metadata[2],
            "head": conn.execute("SELECT revision FROM revision_head WHERE singleton=1").fetchone()[0],
            "retained_source_rows": len(rows), "active_rows": sum(r[1] for r in rows),
            "report": groups}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for command in ("init", "apply", "show"):
        p = sub.add_parser(command)
        p.add_argument("--db", type=Path, required=True)
        if command == "apply":
            p.add_argument("--events", type=Path, required=True)
            p.add_argument("--fail-at", choices=("after_100_rows", "after_report"))
        if command == "show":
            p.add_argument("--revision", required=True)
    args = parser.parse_args()
    try:
        with sqlite3.connect(args.db, isolation_level=None) as conn:
            if args.command == "init":
                status = initialize(conn)
                output = {"status": status, **view(conn, "v1")}
            elif args.command == "apply":
                status = apply(conn, args.events, args.fail_at)
                revision = parse_correction(args.events.read_bytes())["revision"]
                output = {"status": status, **view(conn, revision)}
            else:
                output = view(conn, args.revision)
        print(json.dumps(output, ensure_ascii=False, indent=2, sort_keys=True))
    except (OSError, ValueError, RuntimeError, sqlite3.Error) as error:
        print(f"versioned correction failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
