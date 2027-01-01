"""Check a second optional rule across file-DB version interleavings and fixed gates."""

import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from check_delivery_pipeline import build, gate

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "examples" / "order_change_release.py"


def call(path, action, order_id=None, qty=None, promo=None, fail=False):
    command = [sys.executable, str(SCRIPT), "--db", str(path), "--action", action]
    if order_id is not None:
        command += ["--order-id", order_id]
    if qty is not None:
        command += ["--raw-qty", qty]
    if promo is not None:
        command += ["--promo-code", promo]
    if fail:
        command.append("--fail-after-insert")
    proc = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, timeout=8)
    return proc.returncode, json.loads(proc.stdout)


def check():
    with tempfile.TemporaryDirectory() as folder:
        db = Path(folder) / "orders.sqlite3"
        assert call(db, "create_v1_schema") == (0, {"status": "created_v1_schema"})
        assert call(db, "v1_write", "A", "10")[1]["amount_cents"] == 1125
        early = call(db, "v3_write", "premature", "9", "EARLY50")
        assert early[0] == 2 and early[1]["error"] == "OperationalError"
        assert call(db, "v1_read", "premature") == (0, {"row": None})
        assert call(db, "expand") == (0, {"status": "expanded"})

        # Each invocation is a new interpreter; old and new versions share one file DB.
        assert call(db, "v1_write", "B", "9")[1]["amount_cents"] == 1125
        assert call(db, "v2_write", "C", "11", "SAVE5")[1]["amount_cents"] == 1175
        assert call(db, "v3_write", "D", "9", "EARLY50")[1]["amount_cents"] == 1075
        assert call(db, "v1_read", "D") == (0, {"row": [9, 1075]})
        assert call(db, "v2_read", "D") == (0, {"row": [9, 1075, "EARLY50"]})
        assert call(db, "v3_read", "A") == (0, {"row": [10, 1125, None]})
        assert call(db, "v3_read", "C") == (0, {"row": [11, 1175, "SAVE5"]})

        assert call(db, "v2_write", "old-cannot-price", "9", "EARLY50")[1]["error"] == "ValueError"
        assert call(db, "v3_write", "bad-range", "10", "EARLY50")[1]["error"] == "ValueError"
        assert call(db, "v3_write", "bad-code", "9", "UNKNOWN")[1]["error"] == "ValueError"
        failure = call(db, "v3_write", "rolled-back", "8", "EARLY50", True)
        assert failure[0] == 2 and failure[1]["error"] == "RuntimeError"
        for name in ("old-cannot-price", "bad-range", "bad-code", "rolled-back"):
            assert call(db, "v1_read", name) == (0, {"row": None})

        # Simulated stop/route-back: v3 no longer writes, old processes still read and write.
        assert call(db, "v1_write", "E", "2")[1]["amount_cents"] == 250
        assert call(db, "v1_read", "D") == (0, {"row": [9, 1075]})
        assert call(db, "v2_read", "E") == (0, {"row": [2, 250, None]})
        assert call(db, "v3_read", "E") == (0, {"row": [2, 250, None]})
        import sqlite3
        with sqlite3.connect(db) as connection:
            assert connection.execute("SELECT COUNT(*) FROM orders").fetchone()[0] == 5

    baseline = {"requests": 1000, "error_rate": .01, "p95_ms": 100}
    assert gate(baseline, {"requests": 50, "error_rate": 0, "p95_ms": 90}).startswith("hold")
    assert gate(baseline, {"requests": 500, "error_rate": .03, "p95_ms": 90}) == "stop: errors"
    assert gate(baseline, {"requests": 500, "error_rate": .012, "p95_ms": 110}) == "advance"
    sources = [ROOT / "examples" / "order_change_project.py", SCRIPT]
    source_hashes = [hashlib.sha256(p.read_bytes()).hexdigest() for p in sources]
    candidate = build("".join(p.read_text() for p in sources), "stdlib-only", sys.version)
    assert candidate != build("".join(p.read_text() for p in sources) + "#changed",
                              "stdlib-only", sys.version)
    print(json.dumps({"file_db_order_count": 5, "v1_read_v3_early50_amount": 1075,
                      "v2_can_read_unknown_promo_but_not_price_it": True,
                      "schema_before_v3": "rejected", "v3_invalid_or_rollback_rows": 0,
                      "gates": ["hold", "stop", "advance"],
                      "source_files_hashed": len(source_hashes),
                      "reviewer_observed": False}, sort_keys=True))


if __name__ == "__main__":
    check()
