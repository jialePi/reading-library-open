"""A temporary bare repository, two local clones, and a one-shot display job."""

from contextlib import contextmanager
import os
from pathlib import Path
import shlex
import subprocess
import sys
from tempfile import TemporaryDirectory


DISPLAY_JOB = r"""
from pathlib import Path
import os
import sys

path = Path(sys.argv[1])
print(f"pid={os.getpid()} cwd={Path.cwd()} input={path.resolve()}", file=sys.stderr)
try:
    line = path.read_text(encoding="ascii").strip()
except FileNotFoundError:
    print("MISSING_TITLE", file=sys.stderr)
    raise SystemExit(2)
if not line.startswith("title=") or not line[6:]:
    print("BAD_TITLE", file=sys.stderr)
    raise SystemExit(3)
print(line[6:])
"""


class Lab:
    def __init__(self, root):
        self.root = root
        self.a = root / "north"
        self.b = root / "event"
        self.shared = root / "shared.git"
        self.runtime = root / "runtime"
        self.runtime.mkdir()
        self.report = self.runtime / "display.txt"
        self.report.write_text("Yesterday\n")
        # Use only the temporary repository and local file transport.
        self.env = {
            "PATH": os.environ["PATH"], "HOME": str(root), "LC_ALL": "C",
            "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull,
            "GIT_CEILING_DIRECTORIES": str(root), "GIT_ALLOW_PROTOCOL": "file",
            "GIT_TERMINAL_PROMPT": "0",
            "GIT_AUTHOR_NAME": "Lab", "GIT_AUTHOR_EMAIL": "lab@example.invalid",
            "GIT_COMMITTER_NAME": "Lab", "GIT_COMMITTER_EMAIL": "lab@example.invalid",
        }

    def git(self, repo, *args, expected=0):
        print(f"[{repo.name}] git {shlex.join(args)}")
        result = subprocess.run(
            ["git", *args], cwd=repo, env=self.env, text=True,
            capture_output=True, timeout=15,
        )
        if result.returncode != expected:
            raise RuntimeError(f"exit={result.returncode}\n{result.stdout}\n{result.stderr}")
        if result.stdout:
            print(result.stdout.rstrip())
        return result.stdout.strip()

    def prepare(self):
        seed = self.root / "seed"
        self.git(self.root, "init", "--bare", "-b", "main", "shared.git")
        self.git(self.root, "init", "-b", "main", "seed")
        (seed / "title.txt").write_text("title=Week\n")
        self.git(seed, "add", "--", "title.txt")
        self.git(seed, "commit", "-m", "Week")
        self.G = self.git(seed, "rev-parse", "HEAD")
        self.git(seed, "push", str(self.shared), "main")
        for repo in (self.a, self.b):
            self.git(self.root, "clone", "shared.git", repo.name)

        (self.a / "title.txt").write_text("title=North\n")
        (self.a / "map.txt").write_text("Room 4\n")
        self.git(self.a, "add", "--", "title.txt", "map.txt")
        self.git(self.a, "commit", "-m", "North branch")
        self.A = self.git(self.a, "rev-parse", "HEAD")
        self.git(self.a, "push", "origin", "main")

        self.git(self.b, "switch", "-c", "events")
        (self.b / "title.txt").write_text("title=Evening\n")
        (self.b / "hours.txt").write_text("18:00\n")
        self.git(self.b, "add", "--", "title.txt", "hours.txt")
        self.git(self.b, "commit", "-m", "Evening hours")
        self.B = self.git(self.b, "rev-parse", "HEAD")
        self.git(self.b, "push", "origin", "events")
        self.git(self.a, "fetch", "origin")

    def service(self, config):
        # A Windows venv launcher has its own PID. This stdlib-only worker
        # can run directly under the base interpreter that logs the PID.
        interpreter = sys.executable
        if os.name == "nt" and sys.prefix != sys.base_prefix:
            interpreter = getattr(sys, "_base_executable", None) or sys.executable
        job = subprocess.Popen(
            [interpreter, "-I", "-X", "utf8", "-c", DISPLAY_JOB, str(config)],
            cwd=self.runtime, encoding="utf-8", stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        )
        with job:
            output, log = job.communicate(timeout=5)
        assert f"pid={job.pid} " in log
        if job.returncode == 0:
            stage = self.runtime / "display.tmp"
            stage.write_text(output)
            stage.replace(self.report)
        print(log.strip(), f"exit={job.returncode} report={self.report.read_text()!r}")
        return job.returncode, log


@contextmanager
def prepared():
    with TemporaryDirectory(prefix="library-git-") as folder:
        lab = Lab(Path(folder).resolve())
        lab.prepare()
        yield lab


if __name__ == "__main__":
    with prepared() as lab:
        lab.git(lab.a, "log", "--graph", "--oneline", "--all")
        lab.service("title.txt")
