"""A two-clone, local-only Git conflict and shared-revert teaching lab."""

import json
import os
from pathlib import Path
import subprocess
import tempfile


ENV = {**os.environ, "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull,
       "GIT_TERMINAL_PROMPT": "0"}


def git(cwd, *args, ok=True):
    result = subprocess.run(["git", *args], cwd=cwd, env=ENV, capture_output=True,
                            text=True, timeout=15)
    if ok and result.returncode:
        raise RuntimeError(f"git {' '.join(args)}: {result.stderr}")
    return result


def commit(repo, value, message):
    (repo / "service.conf").write_text(f"timeout={value}\n", encoding="ascii")
    git(repo, "add", "--", "service.conf")
    git(repo, "commit", "-m", message)
    return git(repo, "rev-parse", "HEAD").stdout.strip()


def run_lab(root):
    root = Path(root)
    remote, seed, alice, bob = (root / name for name in
                                ("remote.git", "seed", "alice", "bob"))
    git(root, "init", "--bare", "-b", "main", str(remote))
    git(root, "init", "-b", "main", str(seed))
    for repo, name in ((seed, "Seed"),):
        git(repo, "config", "user.name", name)
        git(repo, "config", "user.email", name.lower() + "@example.invalid")
    base = commit(seed, 30, "Base timeout 30")
    git(seed, "remote", "add", "origin", str(remote))
    git(seed, "push", "-u", "origin", "main")
    git(root, "clone", str(remote), str(alice))
    git(root, "clone", str(remote), str(bob))
    for repo, name in ((alice, "Alice"), (bob, "Bob")):
        git(repo, "config", "user.name", name)
        git(repo, "config", "user.email", name.lower() + "@example.invalid")

    alice_good = commit(alice, 45, "Alice proposes timeout 45")
    git(alice, "push", "origin", "main")
    bob_local = commit(bob, 60, "Bob proposes timeout 60")
    rejected = git(bob, "push", "origin", "main", ok=False)
    assert rejected.returncode != 0
    assert git(remote, "rev-parse", "refs/heads/main").stdout.strip() == alice_good
    git(bob, "fetch", "origin", "main")
    assert git(bob, "rev-parse", "HEAD").stdout.strip() == bob_local
    assert git(bob, "show", "origin/main:service.conf").stdout == "timeout=45\n"
    assert (bob / "service.conf").read_text() == "timeout=60\n"

    first_merge = git(bob, "merge", "--no-edit", "origin/main", ok=False)
    assert first_merge.returncode != 0
    stages = {n: git(bob, "show", f":{n}:service.conf").stdout.strip()
              for n in (1, 2, 3)}
    assert stages == {1: "timeout=30", 2: "timeout=60", 3: "timeout=45"}
    assert "UU service.conf" in git(bob, "status", "--short").stdout
    git(bob, "merge", "--abort")
    assert git(bob, "rev-parse", "HEAD").stdout.strip() == bob_local
    assert (bob / "service.conf").read_text() == "timeout=60\n"
    assert not git(bob, "status", "--porcelain").stdout

    second_merge = git(bob, "merge", "--no-edit", "origin/main", ok=False)
    assert second_merge.returncode != 0
    # The exercise's documented service contract is timeout <= 50.
    (bob / "service.conf").write_text("timeout=45\n", encoding="ascii")
    assert int((bob / "service.conf").read_text().split("=", 1)[1]) <= 50
    git(bob, "add", "--", "service.conf")
    git(bob, "commit", "-m", "Resolve conflict under timeout limit")
    merge = git(bob, "rev-parse", "HEAD").stdout.strip()
    assert git(bob, "rev-list", "--parents", "-n", "1", "HEAD").stdout.split() == [merge, bob_local, alice_good]
    git(bob, "push", "origin", "main")
    git(alice, "fetch", "origin", "main")
    git(alice, "merge", "--ff-only", "origin/main")
    assert (alice / "service.conf").read_text() == "timeout=45\n"

    bad = commit(alice, 90, "Accidental timeout 90")
    git(alice, "push", "origin", "main")
    git(bob, "fetch", "origin", "main")
    git(bob, "merge", "--ff-only", "origin/main")
    assert (bob / "service.conf").read_text() == "timeout=90\n"
    git(bob, "revert", "--no-edit", bad)
    revert = git(bob, "rev-parse", "HEAD").stdout.strip()
    assert (bob / "service.conf").read_text() == "timeout=45\n"
    git(bob, "push", "origin", "main")
    git(alice, "fetch", "origin", "main")
    git(alice, "merge", "--ff-only", "origin/main")
    assert (alice / "service.conf").read_text() == "timeout=45\n"
    return {"base": base, "alice_good": alice_good, "bob_local": bob_local,
            "push_rejected": True, "conflict_stages": stages, "abort_preserved_bob": True,
            "merge": merge, "bad": bad, "revert": revert,
            "final_timeout": 45, "remote": str(remote), "alice": str(alice), "bob": str(bob)}


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="git-remote-lab-") as tmp:
        result = run_lab(tmp)
        print(json.dumps({k: v for k, v in result.items()
                          if k not in ("remote", "alice", "bob")}, sort_keys=True))
