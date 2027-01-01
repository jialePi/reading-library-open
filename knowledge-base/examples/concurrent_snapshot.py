"""POSIX-only teaching ledger: cooperating process lock plus staged file replacement.

Process death at named checkpoints is an observation experiment, not power loss.
"""

import argparse
import fcntl
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import time

REQUEST_ID = re.compile(r"[A-Za-z0-9_-]{1,32}\Z")
CRASH_POINTS = ("partial", "temp", "replace", "dirsync")


def validate_state(state):
    if not isinstance(state, dict) or set(state) != {"version", "total", "applied"}:
        raise ValueError("invalid snapshot shape")
    version, total, applied = state["version"], state["total"], state["applied"]
    if not isinstance(version, int) or isinstance(version, bool) or not isinstance(total, int) \
            or isinstance(total, bool) or not isinstance(applied, dict):
        raise ValueError("invalid snapshot types")
    if len(applied) > 100 or version != len(applied) or total < 0:
        raise ValueError("invalid snapshot invariant")
    for key, delta in applied.items():
        if not isinstance(key, str) or not REQUEST_ID.fullmatch(key) or \
                not isinstance(delta, int) or isinstance(delta, bool) or not 1 <= delta <= 100:
            raise ValueError("invalid applied request")
    if total != sum(applied.values()):
        raise ValueError("snapshot total mismatch")
    return state


def read_state(path):
    path = Path(path)
    if not path.exists():
        return {"version": 0, "total": 0, "applied": {}}
    if path.stat().st_size > 32768:
        raise ValueError("snapshot too large")
    return validate_state(json.loads(path.read_text(encoding="utf-8")))


def sync_parent(path):
    directory_fd = os.open(Path(path).parent, os.O_RDONLY)
    try:
        os.fsync(directory_fd)
    finally:
        os.close(directory_fd)


def update(path, request_id, delta, *, crash=None, after_read=None):
    """Return (state, applied_now). May raise; callers with unknown result retry ID.

    Every writer must use this same stable lock path and local filesystem.
    """
    if not REQUEST_ID.fullmatch(request_id) or type(delta) is not int or not 1 <= delta <= 100:
        raise ValueError("request ID or delta outside contract")
    if crash not in (None, *CRASH_POINTS):
        raise ValueError("unknown crash checkpoint")
    path = Path(path)
    if not path.parent.is_dir():
        raise ValueError("parent directory does not exist")
    lock_path = path.with_name(path.name + ".lock")
    with open(lock_path, "a+b") as lock_file:
        fcntl.flock(lock_file, fcntl.LOCK_EX)
        old = read_state(path)
        if after_read is not None:
            after_read()
        applied = old["applied"]
        if request_id in applied:
            if applied[request_id] != delta:
                raise ValueError("request ID conflicts with prior delta")
            # A previous process may have exited after replace but before
            # syncing the directory. A retry should finish that boundary.
            sync_parent(path)
            return old, False
        if len(applied) == 100:
            raise ValueError("request limit reached")
        new_applied = dict(applied)
        new_applied[request_id] = delta
        candidate = {"version": old["version"] + 1,
                     "total": old["total"] + delta,
                     "applied": new_applied}
        validate_state(candidate)
        payload = (json.dumps(candidate, sort_keys=True, separators=(",", ":")) + "\n").encode()
        fd, temp_name = tempfile.mkstemp(prefix="." + path.name + ".", dir=path.parent)
        try:
            try:
                remaining = memoryview(payload[:len(payload) // 2] if crash == "partial" else payload)
                while remaining:
                    written = os.write(fd, remaining)
                    if written <= 0:
                        raise OSError("temporary file write made no progress")
                    remaining = remaining[written:]
                os.fsync(fd)
                if crash == "partial":
                    os._exit(73)
            finally:
                os.close(fd)
            if crash == "temp":
                os._exit(73)
            os.replace(temp_name, path)
            temp_name = None
            if crash == "replace":
                os._exit(73)
            sync_parent(path)
            if crash == "dirsync":
                os._exit(73)
            return candidate, True
        finally:
            if temp_name is not None:
                os.unlink(temp_name)


def wait_at_gate(directory):
    directory = Path(directory)
    ready, release = directory / "ready", directory / "release"
    ready.write_text("read under lock\n", encoding="ascii")
    deadline = time.monotonic() + 10
    while not release.exists():
        if time.monotonic() > deadline:
            raise TimeoutError("gate not released")
        time.sleep(0.01)


def main():
    parser = argparse.ArgumentParser(description="Update a bounded teaching ledger")
    parser.add_argument("file")
    parser.add_argument("request_id")
    parser.add_argument("delta", type=int)
    parser.add_argument("--crash", choices=CRASH_POINTS, help=argparse.SUPPRESS)
    parser.add_argument("--gate", help=argparse.SUPPRESS)
    args = parser.parse_args()
    try:
        state, applied_now = update(args.file, args.request_id, args.delta,
                                    crash=args.crash,
                                    after_read=(lambda: wait_at_gate(args.gate)) if args.gate else None)
    except (OSError, ValueError) as exc:
        print(f"update failed: {exc}", file=sys.stderr)
        return 1
    print(json.dumps({"applied_now": applied_now, **state}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
