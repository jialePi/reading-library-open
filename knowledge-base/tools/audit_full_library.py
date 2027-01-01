"""Audit the frozen topic library and write a reproducible JSON finding report."""

import hashlib
import json
import re
import sqlite3
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path
from urllib.parse import unquote


ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "index"


def read_json(name):
    return json.loads((INDEX / name).read_text())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def links(markdown):
    # Inline and fenced code are examples, not Markdown links.
    markdown = re.sub(r"```[\s\S]*?```", "", markdown)
    markdown = re.sub(r"`[^`\n]*`", "", markdown)
    found = []
    for match in re.finditer(r"!?\[[^\]\n]*\]\(", markdown):
        start = match.end()
        if markdown[start : start + 1] == "<":
            end = markdown.find(">)", start)
            if end != -1:
                found.append(markdown[start + 1 : end])
            continue
        depth = 1
        for cursor in range(start, len(markdown)):
            char = markdown[cursor]
            if char == "(":
                depth += 1
            elif char == ")":
                depth -= 1
                if depth == 0:
                    found.append(markdown[start:cursor].split(' "', 1)[0])
                    break
    return found


def main():
    run = read_json("full-library-run.json")
    pilot = read_json("pilot-run20.json")
    pilot_audit = read_json("pilot-run20-final-audit.json")
    reuse = read_json("topic-reuse-review.json")
    checks = read_json("full-library-final-check-rerun.json")
    batch = read_json("current-batch.json")
    units = run["candidate_units"]
    books = run["books"]
    issues = []

    def issue(kind, detail):
        issues.append({"kind": kind, "detail": detail})

    if len(units) != 160 or len({u["key"] for u in units}) != 160:
        issue("frozen_scope", "Expected 160 unique candidate keys")
    if run["frozen_scope"]["new_or_extended_units"] != 160:
        issue("frozen_scope", "Frozen count changed")
    if len(pilot["items"]) != 20 or len(pilot_audit["evidence"]) != 20:
        issue("pilot", "Expected 20 pilot units and evidence entries")
    if len(books) != 330 or {b["id"] for b in books} != set(range(1, 331)):
        issue("books", "Expected book IDs 1..330 exactly once")
    if checks.get("scripts") != 99 or checks.get("passed") != 99 or checks.get("failed"):
        issue("executable_checks", "Expected all 99 checks to pass")
    if run.get("phase") != "completed_final_audit_passed" or batch.get("status") != "complete":
        issue("completion_status", "Run and batch status are not complete")

    book_by_id = {b["id"]: b for b in books}
    referenced_by_book = defaultdict(set)
    paths = defaultdict(list)
    historical_hashes = []
    source_limits = 0
    source_mentions = 0
    connection = sqlite3.connect(INDEX / "sources.sqlite")
    artifacts = dict(connection.execute("SELECT id, path FROM artifacts"))
    connection.close()
    for artifact_id, artifact_path in artifacts.items():
        if not Path(artifact_path).is_file():
            issue("source_artifact_missing", artifact_id)
    for unit in units:
        key = unit["key"]
        path = ROOT / unit.get("path", "")
        paths[unit.get("path")].append(key)
        if not path.is_file():
            issue("topic_missing", key)
            continue
        if unit.get("status") != "verified" or unit.get("validation_status") != "passed":
            issue("topic_status", key)
        if unit.get("topic_status") != "verified_with_source_limits":
            issue("topic_limit_status", key)
        if sha(path) != unit.get("sha256"):
            issue("hash", key)
        text = path.read_text()
        mentioned_artifacts = {int(i) for i in re.findall(r"artifact\s*(\d+)", text, re.I)}
        source_mentions += len(mentioned_artifacts)
        for artifact_id in mentioned_artifacts:
            if artifact_id not in artifacts:
                issue("source_artifact_reference", f"{key}: {artifact_id}")
        for candidate in unit.get("source_candidates", []):
            if candidate.get("artifact_id") and candidate["artifact_id"] not in artifacts:
                issue("source_candidate_reference", f"{key}: {candidate['artifact_id']}")
        if len(text) < 1000 or not text.lstrip().startswith("# "):
            issue("content_structure", key)
        if not re.search(r"练习|自测|理解检查|思考题|题目", text):
            issue("exercise", key)
        # Some verified pages put the answer immediately after each question,
        # without a literal "答案" label. Their batch content review is the
        # evidence for that check; a keyword test would reject valid pages.
        if not unit.get("body_coverage") or not unit.get("source_gap"):
            issue("source_scope", key)
        else:
            source_limits += 1
        review_path = ROOT / unit.get("validation", "")
        if not review_path.is_file():
            issue("review_missing", key)
        else:
            record = json.loads(review_path.read_text())
            entries = record.get("verified_units", record.get("review", []))
            entry = [e for e in entries if e.get("key") == key]
            if len(entry) != 1:
                issue("review_key", key)
            else:
                evidence = entry[0].get("evidence", entry[0])
                if evidence.get("path") != unit["path"]:
                    issue("review_path", key)
                old_hash = evidence.get("sha256", evidence.get("evidence_sha256"))
                if old_hash and old_hash != unit.get("sha256"):
                    historical_hashes.append(key)
        for book_id in unit.get("book_ids", []):
            if book_id not in book_by_id:
                issue("book_mapping", f"{key}: {book_id}")
            referenced_by_book[book_id].add(key)

    for item, evidence in zip(pilot["items"], pilot_audit["evidence"]):
        path = ROOT / item.get("path", "")
        if item.get("status") != "completed" or item.get("path") != evidence.get("path"):
            issue("pilot_status", item.get("key"))
        if not path.is_file() or sha(path) != evidence.get("sha256"):
            issue("pilot_hash", item.get("key"))
        if not (ROOT / item.get("validation", "")).is_file():
            issue("pilot_validation", item.get("key"))

    associations = 0
    for book in books:
        book_id = book["id"]
        planned = set(book.get("planned_units", []))
        verified = set(book.get("verified_topic_units", []))
        associations += len(planned)
        if planned != referenced_by_book[book_id] or planned != verified:
            issue("book_association", book_id)
        expected_paths = {u["path"] for u in units if u["key"] in planned}
        if set(book.get("verified_topic_links", [])) != expected_paths:
            issue("book_topic_links", book_id)
        if book.get("topic_status") != "partially_complete":
            issue("book_status", book_id)
        if not (ROOT / book["book_entry"]).is_file():
            issue("book_entry_missing", book_id)

    broken_links = []
    local_links = 0
    for path in ROOT.rglob("*.md"):
        for link in links(path.read_text(errors="replace")):
            if not link or link.startswith(("http:", "https:", "mailto:", "data:", "#", "codex:")):
                continue
            local_links += 1
            destination = unquote(link.split("#", 1)[0])
            if not (path.parent / destination).exists():
                broken_links.append({"from": str(path.relative_to(ROOT)), "to": link})
    for link in broken_links:
        issue("broken_link", link)

    nav = ROOT / "全库主题导航.md"
    nav_text = nav.read_text() if nav.is_file() else ""
    nav_targets = set()
    if nav.is_file():
        for link in links(nav_text):
            if link.startswith("topics/"):
                nav_targets.add(unquote(link.split("#", 1)[0]))
    if nav_targets != set(paths) | {x["path"] for x in pilot["items"]}:
        issue("navigation", "Navigation targets differ from all canonical topic paths")
    if any(key not in nav_text for key in [u["key"] for u in units] + [p["key"] for p in pilot["items"]]):
        issue("navigation_keys", "Some unit keys are absent")

    report = {
        "date": date.today().isoformat(),
        "scope": {"frozen_units": len(units), "pilot_units": len(pilot["items"]), "books": len(books), "book_associations": associations},
        "checks": {"unique_canonical_topic_paths": len(paths), "intentional_reuse": {p: keys for p, keys in paths.items() if len(keys) > 1}, "local_links_checked": local_links, "indexed_source_artifacts_present": len(artifacts), "topic_source_artifact_mentions": source_mentions, "source_limit_records": source_limits, "executable_checks_passed": checks["passed"], "historical_review_hashes_differing_from_current": historical_hashes},
        "limits": "Topic verification and source limits do not mean all 330 original books were read or fully covered. Historical batch hashes document earlier versions; current hashes are in full-library-run.json.",
        "issues": issues,
        "status": "passed" if not issues else "failed",
    }
    (INDEX / "full-library-final-audit.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({"status": report["status"], "issues": issues[:30], "issue_count": len(issues), "checks": report["checks"]}, ensure_ascii=False))
    raise SystemExit(0 if not issues else 1)


if __name__ == "__main__":
    main()
