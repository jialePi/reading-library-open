"""Check child status, staged-file failure, and independent-process reread."""

from pathlib import Path
import os
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "examples"))
from process_file_handoff import read_from_new_process, run_job


with TemporaryDirectory() as directory:
    target = Path(directory) / "result.txt"
    target.write_text("old\n", encoding="utf-8")

    failed_child = run_job(target, child_exit=7)
    assert failed_child.returncode == 7
    assert target.read_text(encoding="utf-8") == "old\n"
    assert read_from_new_process(target) == "old"

    try:
        run_job(target, child_exit=0, fail_before_replace=True)
    except RuntimeError as exc:
        assert "controlled failure" in str(exc)
    else:
        raise AssertionError("failure injection did not trigger")
    assert target.read_text(encoding="utf-8") == "old\n"
    assert not list(Path(directory).glob(".handoff-*"))

    successful = run_job(target, child_exit=0)
    assert successful.returncode == 0
    lines = target.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 2 and lines[0].startswith("pid=") and lines[1] == "value=42"
    child_pid = int(lines[0].removeprefix("pid="))
    assert child_pid != os.getpid()
    assert read_from_new_process(target) == "\n".join(lines)
    assert not list(Path(directory).glob(".handoff-*"))

print("process/file handoff passed: child exit 7 preserved old file; pre-rename failure preserved old file")
print("exit 0 published a new file; a separate process read the result; no crash or power loss was simulated")
