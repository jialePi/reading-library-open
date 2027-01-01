"""Bounded process-level checks for lock, request retry, and staged publication."""

import errno
import fcntl
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import time
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
PROGRAM = ROOT / "examples" / "concurrent_snapshot.py"
spec = importlib.util.spec_from_file_location("concurrent_snapshot", PROGRAM)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def run(path, request_id, delta, *extra):
    return subprocess.run([sys.executable, str(PROGRAM), str(path), request_id,
                           str(delta), *extra], capture_output=True, text=True, timeout=10)


def result(process, code):
    assert process.returncode == code, (process.returncode, process.stdout, process.stderr)
    return json.loads(process.stdout) if code == 0 else None


with TemporaryDirectory() as directory:
    root = Path(directory)
    path = root / "ledger.json"
    initial = result(run(path, "seed", 10), 0)
    assert initial["total"] == 10 and initial["version"] == 1
    assert result(run(path, "seed", 10), 0)["applied_now"] is False
    conflicting = run(path, "seed", 11)
    assert conflicting.returncode == 1 and not conflicting.stdout
    assert module.read_state(path) == {"version": 1, "total": 10, "applied": {"seed": 10}}
    invalid_id = run(path, "bad/id", 2)
    invalid_delta = run(path, "new", 0)
    assert invalid_id.returncode == invalid_delta.returncode == 1
    assert module.read_state(path)["total"] == 10
    damaged = root / "damaged.json"
    damaged.write_text('{"version":1,"total":5,"applied":{"seed":6}}')
    refused = run(damaged, "new", 2)
    assert refused.returncode == 1 and not refused.stdout
    assert damaged.read_text() == '{"version":1,"total":5,"applied":{"seed":6}}'

    gate = root / "gate"
    gate.mkdir()
    writer_a = subprocess.Popen([sys.executable, str(PROGRAM), str(path), "A", "2",
                                 "--gate", str(gate)], stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE, text=True)
    deadline = time.monotonic() + 8
    while not (gate / "ready").exists():
        assert writer_a.poll() is None
        assert time.monotonic() < deadline
        time.sleep(0.01)
    assert module.read_state(path)["total"] == 10
    with open(str(path) + ".lock", "rb") as lock_file:
        try:
            fcntl.flock(lock_file, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            assert exc.errno in (errno.EAGAIN, errno.EACCES)
        else:
            raise AssertionError("writer A did not hold the stable lock")
    writer_b = subprocess.Popen([sys.executable, str(PROGRAM), str(path), "B", "3"],
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    assert writer_b.poll() is None
    (gate / "release").write_text("go")
    out_a, err_a = writer_a.communicate(timeout=8)
    out_b, err_b = writer_b.communicate(timeout=8)
    assert writer_a.returncode == writer_b.returncode == 0, (err_a, err_b)
    assert json.loads(out_a)["total"] == 12
    assert json.loads(out_b)["total"] == 15
    final = module.read_state(path)
    assert final == {"version": 3, "total": 15,
                     "applied": {"seed": 10, "A": 2, "B": 3}}

    crash_results = {}
    for checkpoint in module.CRASH_POINTS:
        subdir = root / checkpoint
        subdir.mkdir()
        target = subdir / "ledger.json"
        result(run(target, "seed", 5), 0)
        crashed = run(target, "X", 7, "--crash", checkpoint)
        assert crashed.returncode == 73 and not crashed.stdout
        observed = module.read_state(target)
        expected_visible = checkpoint in ("replace", "dirsync")
        assert observed["total"] == (12 if expected_visible else 5)
        if checkpoint in ("partial", "temp"):
            assert any(subdir.glob(".ledger.json.*"))
        retry = result(run(target, "X", 7), 0)
        assert retry["applied_now"] is (not expected_visible)
        assert module.read_state(target) == {
            "version": 2, "total": 12, "applied": {"seed": 5, "X": 7}}
        crash_results[checkpoint] = {"visible_after_process_exit": observed["total"],
                                     "retry_applied": retry["applied_now"]}

    # The independent stale-snapshot candidates expose why replace alone
    # cannot protect a read-modify-write: the later publish omits A.
    stale = {"version": 0, "total": 0, "applied": {}}
    unsafe_a = {"version": 1, "total": 2, "applied": {"A": 2}}
    unsafe_b = {"version": 1, "total": 3, "applied": {"B": 3}}
    assert stale["version"] == 0 and unsafe_a["version"] == unsafe_b["version"]
    assert "A" not in unsafe_b["applied"]

    print(json.dumps({"two_writer_final": final, "crash_points": crash_results,
                      "conflicting_retry": "rejected",
                      "invalid_input_and_corrupt_snapshot": "rejected_without_reset",
                      "stale_snapshot_lost_update": "A omitted by later B publish"},
                     sort_keys=True))
