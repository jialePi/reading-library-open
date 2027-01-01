"""File-level contract checks for the beginner subject aggregation exercise."""

from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
PROGRAM = ROOT / "examples" / "study_minutes_file.py"
SAMPLE = ROOT / "examples" / "study_minutes_by_subject.tsv"
sys.path.insert(0, str(ROOT / "examples"))
import study_minutes_file as module


def command(path):
    return subprocess.run([sys.executable, str(PROGRAM), str(path)], text=True,
                          capture_output=True, timeout=5, check=False)


expected = "4 records; 60 minutes\nCoding: 25\nMath: 35\nReading: 0\n"
result = command(SAMPLE)
assert result.returncode == 0 and result.stdout == expected and result.stderr == ""
assert module.parse_minutes(["subject\tminutes\n", "X\t0\n", "X\t2\n"]) == (2, 2, {"X": 2})
assert module.format_summary((2, 2, {"X": 2})) == "2 records; 2 minutes\nX: 2"

assert module.parse_minutes(["subject\tminutes", "A\t 000 ", "A\t999999999", "A\t1"]) == (
    3, 1000000000, {"A": 1000000000}
)

with TemporaryDirectory() as directory:
    folder = Path(directory)
    failures = [
        ("empty", b"", "line 1"),
        ("header", b"name\tminutes\nX\t1\n", "line 1"),
        ("no-records", b"subject\tminutes\n", "line 2"),
        ("blank", b"subject\tminutes\nX\t2\n\n", "line 3"),
        ("extra-column", b"subject\tminutes\nX\t2\t3\n", "line 2"),
        ("empty-subject", b"subject\tminutes\n \t2\n", "line 2"),
        ("negative", b"subject\tminutes\nX\t-2\n", "line 2"),
        ("fraction", b"subject\tminutes\nX\t2.5\n", "line 2"),
        ("bad-later", b"subject\tminutes\nX\t2\nY\tbad\n", "line 3"),
        ("bad-utf8", b"subject\tminutes\nX\t\xff\n", "decode"),
    ]
    for index, token in enumerate(("", " ", "1_0", "+3", "２", "1 0", "0000000000", "9" * 5000)):
        content = f"subject\tminutes\nX\t2\nY\t{token}\n".encode("utf-8")
        failures.append((f"invalid-minutes-{index}", content, "line 3:"))
    for name, content, clue in failures:
        path = folder / f"{name}.tsv"
        path.write_bytes(content)
        result = command(path)
        assert result.returncode == 2, (name, result)
        assert result.stdout == "", (name, result.stdout)
        assert clue in result.stderr, (name, result.stderr)
    missing = command(folder / "missing.tsv")
    assert missing.returncode == 2 and missing.stdout == "" and "No such file" in missing.stderr
    crlf = folder / "crlf.tsv"
    crlf.write_bytes(b"subject\tminutes\r\nX\t0\r\nX\t3\r\n")
    assert command(crlf).stdout == "2 records; 3 minutes\nX: 3\n"

print(f"PASS: sample, duplicate-key/zero totals, {len(failures)} malformed files, "
      "missing file, CRLF, no partial success output")
