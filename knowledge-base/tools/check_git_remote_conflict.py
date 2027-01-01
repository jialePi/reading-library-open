"""Inspect the actual three repositories produced by the Git collaboration lab."""

import sys
from pathlib import Path
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "examples"))
from git_remote_conflict_lab import git, run_lab  # noqa: E402


def check():
    with tempfile.TemporaryDirectory(prefix="check-git-remote-") as tmp:
        t = run_lab(tmp)
        remote, alice, bob = (Path(t[k]) for k in ("remote", "alice", "bob"))
        assert git(remote, "rev-parse", "refs/heads/main").stdout.strip() == t["revert"]
        assert git(alice, "rev-parse", "HEAD").stdout.strip() == t["revert"]
        assert git(bob, "rev-parse", "HEAD").stdout.strip() == t["revert"]
        assert git(remote, "show", "main:service.conf").stdout == "timeout=45\n"
        assert git(remote, "show", t["bad"] + ":service.conf").stdout == "timeout=90\n"
        assert git(remote, "show", t["merge"] + ":service.conf").stdout == "timeout=45\n"
        assert git(remote, "merge-base", "--is-ancestor", t["bad"], "main").returncode == 0
        assert git(remote, "rev-parse", t["revert"] + "^").stdout.strip() == t["bad"]
        assert git(remote, "rev-list", "--parents", "-n", "1", t["merge"]).stdout.split() == [
            t["merge"], t["bob_local"], t["alice_good"]]
        assert not git(alice, "status", "--porcelain").stdout
        assert not git(bob, "status", "--porcelain").stdout
        assert t["conflict_stages"] == {1: "timeout=30", 2: "timeout=60", 3: "timeout=45"}
    print("PASS: 2 clones, stale push rejected, fetch preserves local work, "
          "3 conflict stages, abort and retry, 2-parent merge, shared revert and clean recovery")


if __name__ == "__main__":
    check()
