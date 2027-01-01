"""Reproduce Git working tree, index and commit behavior in a new temp repository."""

from pathlib import Path
import subprocess
import tempfile


def git(repo: Path, *args: str) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(["git", *args], cwd=repo, text=True, capture_output=True, check=False)
    assert result.returncode == 0, (args, result.returncode, result.stderr)
    return result


with tempfile.TemporaryDirectory(prefix="git-first-workflow-") as temp:
    repo = Path(temp)
    git(repo, "init", "-q")
    git(repo, "config", "user.name", "Teaching Example")
    git(repo, "config", "user.email", "example.invalid@local")
    tracked = repo / "story.txt"
    tracked.write_text("v1\n")
    git(repo, "add", "--", "story.txt")
    git(repo, "commit", "-q", "-m", "baseline")
    assert git(repo, "show", "HEAD:story.txt").stdout == "v1\n"

    tracked.write_text("v2\n")
    assert git(repo, "status", "--short").stdout == " M story.txt\n"
    assert git(repo, "show", ":story.txt").stdout == "v1\n"
    git(repo, "add", "--", "story.txt")
    assert git(repo, "status", "--short").stdout == "M  story.txt\n"
    assert git(repo, "show", ":story.txt").stdout == "v2\n"

    tracked.write_text("v3\n")
    (repo / "scratch.txt").write_text("private draft\n")
    status = git(repo, "status", "--short").stdout.splitlines()
    assert status == ["MM story.txt", "?? scratch.txt"], status
    assert git(repo, "show", "HEAD:story.txt").stdout == "v1\n"
    assert git(repo, "show", ":story.txt").stdout == "v2\n"
    assert tracked.read_text() == "v3\n"
    assert "+v2" in git(repo, "diff", "--cached", "--", "story.txt").stdout
    assert "+v3" in git(repo, "diff", "--", "story.txt").stdout

    git(repo, "restore", "--staged", "--", "story.txt")
    assert git(repo, "status", "--short").stdout.splitlines() == [" M story.txt", "?? scratch.txt"]
    assert git(repo, "show", ":story.txt").stdout == "v1\n"
    assert tracked.read_text() == "v3\n"
    git(repo, "add", "--", "story.txt")
    git(repo, "commit", "-q", "-m", "complete story")
    assert git(repo, "show", "HEAD:story.txt").stdout == "v3\n"
    assert git(repo, "status", "--short").stdout == "?? scratch.txt\n"
    assert git(repo, "log", "--format=%s", "-1").stdout == "complete story\n"

print("PASS: isolated Git status, index snapshot, staged/unstaged diff, unstage, commit isolation")
