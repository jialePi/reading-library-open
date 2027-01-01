"""Guarded, repeatable edit of self-owned temporary teaching files."""

import difflib
import os
import re
import stat
import tempfile
from pathlib import Path


OLD = b"timeout=30\n"
NEW = b"timeout=45\n"


def plan(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError("regular file required")
    raw = path.read_bytes()
    if b"\r" in raw:
        raise ValueError("expected LF line endings")
    lines = raw.splitlines(keepends=True)
    keys = [i for i, line in enumerate(lines) if re.match(rb"^[ \t]*timeout\b", line)]
    if len(keys) != 1 or lines[keys[0]] not in (OLD, NEW):
        raise ValueError("expected one complete line timeout=30 or timeout=45")
    if lines[keys[0]] == NEW:
        return raw, raw, "unchanged"
    lines[keys[0]] = NEW
    return raw, b"".join(lines), "changed"


def apply(path):
    before, after, status = plan(path)
    if status == "unchanged":
        return status
    # Recheck immediately before replace; this is not a lock against races.
    if path.read_bytes() != before:
        raise RuntimeError("source changed after preview")
    mode = stat.S_IMODE(path.stat().st_mode)
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix=".edit-", delete=False) as temp:
        temp.write(after)
        tmp = Path(temp.name)
    try:
        os.chmod(tmp, mode)
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)
    return status


with tempfile.TemporaryDirectory(prefix="kb-edit-") as td:
    root = Path(td)
    path = root / "config"
    original = b"# retry policy\ntimeout=30\nretries=2\n"
    path.write_bytes(original)
    before, after, status = plan(path)
    diff = "".join(difflib.unified_diff(before.decode().splitlines(True), after.decode().splitlines(True)))
    assert status == "changed" and "-timeout=30" in diff and "+timeout=45" in diff
    assert apply(path) == "changed"
    expected = b"# retry policy\ntimeout=45\nretries=2\n"
    assert path.read_bytes() == expected
    assert apply(path) == "unchanged" and path.read_bytes() == expected
    comment = b"# timeout=30\n# timeout=45\n"
    path.write_bytes(comment + OLD)
    assert apply(path) == "changed" and path.read_bytes() == comment + NEW
    assert apply(path) == "unchanged"
    for invalid in (b"", OLD + OLD, OLD + NEW, comment, OLD + b"timeout=31\n",
                    NEW + b"timeout=42\n", b" timeout=30\n", b"timeout=30",
                    b"timeout=30\r\n", b"timeout = 45\n", b"x_timeout=45\n"):
        path.write_bytes(invalid)
        try:
            apply(path)
        except ValueError:
            pass
        else:
            raise AssertionError(f"invalid setting accepted: {invalid!r}")
        assert path.read_bytes() == invalid
    link = root / "link"
    link.symlink_to(path)
    try:
        apply(link)
    except ValueError:
        pass
    else:
        raise AssertionError("symlink accepted")
print("TOOL-EDIT: preview, idempotence, duplicate and symlink guards passed")
