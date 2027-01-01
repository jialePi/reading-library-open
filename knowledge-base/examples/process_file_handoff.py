"""A small process-to-file handoff, bounded to a caller-provided directory.

The file-sync and rename steps are observable API calls, not a power-loss test.
"""

from pathlib import Path
import os
import subprocess
import sys
import tempfile


CHILD_CODE = (
    "import os,sys; "
    "print(f'pid={os.getpid()}'); "
    "print('value=42'); "
    "raise SystemExit(int(sys.argv[1]))"
)


def replace_text(target: Path, text: str, *, fail_before_replace: bool = False) -> None:
    target = Path(target)
    temporary: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", newline="\n",
            dir=target.parent, prefix=".handoff-", delete=False,
        ) as stream:
            temporary = Path(stream.name)
            stream.write(text)
            stream.flush()  # Python's user-space buffer -> operating-system file handle.
            os.fsync(stream.fileno())
        if fail_before_replace:
            raise RuntimeError("controlled failure before name replacement")
        os.replace(temporary, target)
        temporary = None
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def run_job(target: Path, *, child_exit: int, fail_before_replace: bool = False) -> subprocess.CompletedProcess:
    completed = subprocess.run(
        [sys.executable, "-c", CHILD_CODE, str(child_exit)],
        capture_output=True, text=True, timeout=5, check=False,
    )
    if completed.returncode == 0:
        replace_text(target, completed.stdout, fail_before_replace=fail_before_replace)
    return completed


def read_from_new_process(target: Path) -> str:
    completed = subprocess.run(
        [sys.executable, "-c", "import pathlib,sys;print(pathlib.Path(sys.argv[1]).read_text())", str(target)],
        capture_output=True, text=True, timeout=5, check=True,
    )
    return completed.stdout.rstrip("\n")
