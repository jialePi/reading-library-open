"""Real whitespace/newline filenames and a multi-failure Bash batch-publish matrix."""

import os
from pathlib import Path
import subprocess
import tempfile


SCRIPT = Path(__file__).resolve().parents[1] / "examples" / "score_batch.sh"


def execute(source, result, path_prefix=None):
    env = {"PATH": str(path_prefix) + ":/usr/bin:/bin" if path_prefix else "/usr/bin:/bin",
           "LC_ALL": "C"}
    return subprocess.run(["/bin/bash", "--noprofile", "--norc", str(SCRIPT),
                           str(source), str(result)], env=env, capture_output=True,
                          text=True, timeout=10)


def no_staging(folder):
    assert not list(folder.glob(".score-manifest.*"))
    assert not list(folder.glob(".score-summary.*"))


def wrapper(folder, name, body):
    folder.mkdir(exist_ok=True)
    path = folder / name
    path.write_text("#!/bin/sh\n" + body, encoding="utf-8")
    path.chmod(0o755)


def check():
    with tempfile.TemporaryDirectory() as root:
        top = Path(root)
        source = top / "source directory"
        target = top / "output directory"
        source.mkdir()
        target.mkdir()
        output = target / "summary.txt"
        fixtures = {"plain.score": "10\n", "two words.score": "20\n",
                    "line\nbreak.score": "30\n", "-dash.score": "40\n"}
        for name, content in fixtures.items():
            (source / name).write_text(content, encoding="ascii")
        output.write_text("previous-result\n")
        good = execute(source, output)
        assert good.returncode == 0 and good.stdout == "processed=4\n"
        assert output.read_text() == "count=4\ntotal=100\n"
        no_staging(target)

        output.write_text("previous-result\n")
        (source / "bad.score").write_text("101\n")
        bad = execute(source, output)
        assert bad.returncode == 30 and output.read_text() == "previous-result\n"
        (source / "bad.score").write_text("10\n20\n")
        extra = execute(source, output)
        assert extra.returncode == 30 and output.read_text() == "previous-result\n"
        (source / "bad.score").unlink()
        no_staging(target)

        wrappers = top / "wrappers"
        wrapper(wrappers, "find", "printf '%s\\0' \"$1/plain.score\"\nexit 7\n")
        scan = execute(source, output, wrappers)
        assert scan.returncode == 20 and output.read_text() == "previous-result\n"
        wrapper(wrappers, "find", "printf '%s\\0' \"$1/missing.score\"\n")
        missing = execute(source, output, wrappers)
        assert missing.returncode == 31 and output.read_text() == "previous-result\n"
        (wrappers / "find").unlink()
        wrapper(wrappers, "mv", "exit 9\n")
        publish = execute(source, output, wrappers)
        assert publish.returncode == 40 and output.read_text() == "previous-result\n"
        no_staging(target)

        assert execute(source, source / "inside.txt").returncode == 12
        assert execute(top / "absent", output).returncode == 11
        empty = top / "empty"
        empty.mkdir()
        assert execute(empty, output).returncode == 32
        assert output.read_text() == "previous-result\n"

        recovered = execute(source, output)
        assert recovered.returncode == 0 and output.read_text() == "count=4\ntotal=100\n"
        no_staging(target)
    print("PASS: 4 real filenames (space/newline/leading dash), validated total100; "
          "bad content30, partial scan20, missing31, publish40, empty32, nested12, "
          "unavailable11, prior result preserved and recovery")


if __name__ == "__main__":
    check()
