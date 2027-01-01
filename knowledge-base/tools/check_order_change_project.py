"""Contract, database compatibility, failure, and release-gate checks for one change."""

import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "examples"))
import order_change_project as project
from check_delivery_pipeline import build, gate


def outcome(fn, raw):
    try:
        return ("return", fn(raw))
    except Exception as exc:
        return ("raise", type(exc).__name__, str(exc))


def check():
    inputs = [str(i) for i in range(-2, 103)] + ["", "abc", " 10 ", "+10", "010", "1.0", None]
    for raw in inputs:
        assert outcome(project.legacy_amount, raw) == outcome(project.refactored_amount, raw)
    assert project.refactored_amount("11") == 1237
    assert project.price(11, "SAVE5") == 1175  # whole-order second discount, then floor
    assert 11 * (125 * 9 // 10) * 95 // 100 != 1175  # wrong per-item rounding

    db = project.database()
    try:
        assert project.submit_v1(db, "A", "10") == 1125
        try:
            project.submit_v2(db, "premature", "11", "SAVE5")
            raise AssertionError("new code worked before schema expansion")
        except sqlite3.OperationalError:
            pass
        assert project.read_v1(db, "premature") is None
        project.expand_schema(db)
        assert project.read_v2(db, "A") == (10, 1125, None)
        assert project.submit_v2(db, "B", "11", "SAVE5") == 1175
        assert project.read_v1(db, "B") == (11, 1175)
        assert project.read_v2(db, "B") == (11, 1175, "SAVE5")
        assert project.submit_v1(db, "C", "9") == 1125
        assert project.read_v2(db, "C") == (9, 1125, None)
        for order_id, qty, promo in (("bad-qty", "0", None), ("bad-promo", "2", "UNKNOWN")):
            try:
                project.submit_v2(db, order_id, qty, promo)
                raise AssertionError("invalid input accepted")
            except ValueError:
                assert project.read_v1(db, order_id) is None
        try:
            project.submit_v2(db, "interrupted", "2", "SAVE5", fail_after_insert=True)
            raise AssertionError("injected failure not raised")
        except RuntimeError:
            assert project.read_v1(db, "interrupted") is None
        assert db.execute("SELECT count(*) FROM orders").fetchone()[0] == 3
    finally:
        db.close()

    source = (Path(__file__).resolve().parents[1] / "examples" / "order_change_project.py").read_text()
    candidate = build(source, "stdlib-only", sys.version)
    assert candidate == build(source, "stdlib-only", sys.version)
    assert candidate != build(source + "# changed", "stdlib-only", sys.version)
    baseline = {"requests": 1000, "error_rate": .01, "p95_ms": 100}
    assert gate(baseline, {"requests": 50, "error_rate": 0, "p95_ms": 90}).startswith("hold")
    assert gate(baseline, {"requests": 500, "error_rate": .03, "p95_ms": 90}) == "stop: errors"
    assert gate(baseline, {"requests": 500, "error_rate": .012, "p95_ms": 110}) == "advance"
    print("PASS: 112 behavior cases, promo oracle, old/new readers and writers, rollback, source fingerprint, staged gates")


if __name__ == "__main__":
    check()
