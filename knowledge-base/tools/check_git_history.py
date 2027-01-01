"""Owned temporary Git graph; never edits the user's repository."""

import subprocess
import tempfile
from pathlib import Path


with tempfile.TemporaryDirectory(prefix="kb-git-graph-") as td:
    root = Path(td)

    def git(*args):
        return subprocess.check_output(["git", *args], cwd=root, text=True, stderr=subprocess.STDOUT).strip()

    def commit(name, filename):
        (root / filename).write_text(name + "\n")
        git("add", filename)
        git("commit", "-m", name)
        return git("rev-parse", "HEAD")

    git("init", "-q", "-b", "main")
    git("config", "user.name", "Teaching Example")
    git("config", "user.email", "example@invalid.test")
    a = commit("A", "base.txt")
    git("branch", "feature", a)
    git("switch", "-q", "feature")
    c = commit("C", "feature.txt")
    git("switch", "-q", "main")
    d = commit("D", "main.txt")
    git("merge", "--no-ff", "-m", "M", "feature")
    m = git("rev-parse", "HEAD")
    assert git("rev-list", "--parents", "-n", "1", m).split() == [m, d, c]
    git("merge-base", "--is-ancestor", c, m)
    git("branch", "topic", a)
    git("switch", "-q", "topic")
    e = commit("E", "topic.txt")
    git("rebase", "main")
    e2 = git("rev-parse", "HEAD")
    assert e2 != e
    assert git("rev-parse", "HEAD^") == m
    assert e in git("reflog", "show", "topic", "--format=%H").splitlines()
    git("branch", "recovered-old-topic", e)
    assert git("rev-parse", "recovered-old-topic") == e
    assert git("status", "--porcelain") == ""
print("GIT-HISTORY: merge parents, ancestry, rebase new ID and reflog recovery passed")
