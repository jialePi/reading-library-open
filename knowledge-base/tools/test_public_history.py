"""Exercise the release history scan on a synthetic, disposable repository."""
import os
from pathlib import Path
from unittest.mock import patch
from tempfile import TemporaryDirectory

from check_public_history import git, scan


def check():
    with TemporaryDirectory() as work, patch.dict(os.environ):
        for key in tuple(os.environ):
            if key.startswith("GIT_"):
                del os.environ[key]
        root = Path(work)
        git(root, "init", "-q", "-b", "main")
        git(root, "config", "user.name", "Example Contributor")
        git(root, "config", "user.email", "reader@users.noreply.github.com")
        git(root, "config", "commit.gpgsign", "false")
        git(root, "config", "tag.gpgsign", "false")
        git(root, "config", "core.autocrlf", "false")
        note = root / "note.md"
        note.write_bytes(b"Example")
        git(root, "add", "note.md")
        git(root, "commit", "-qm", "start")
        assert scan(root, [b"main"]) == (1, 1, {})

        # Reuse the same bytes under a restricted filename on a tag-only branch.
        git(root, "switch", "-qc", "archive")
        git(root, "mv", "note.md", "example.pdf")
        git(root, "commit", "-qm", "rename")
        git(root, "tag", "-a", "snapshot", "-m", "snapshot")
        git(root, "switch", "-q", "main")
        git(root, "config", "user.email", "reader@example.invalid")
        note.write_bytes(b"ghp" + b"_" + b"x" * 32)
        git(root, "commit", "-qam", "example")
        note.write_bytes(b"Example")
        git(root, "commit", "-qam", "remove")
        count, versions, found = scan(root, [b"main", b"snapshot"])
        assert (count, versions) == (4, 2)
        assert found == {"commits with non-relay email": 2,
                         "private or unreviewed artifact": 1, "credential": 1}, found
    print("PASS renamed and deleted files, tag history and commit metadata")


if __name__ == "__main__":
    check()
