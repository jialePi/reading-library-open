"""Contract checks for the beginner input-to-result example."""

import importlib.util
import itertools
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PROGRAM = ROOT / "examples/study_minutes.py"
spec = importlib.util.spec_from_file_location("study_minutes", PROGRAM)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def main():
    cases = 0
    for length in range(1, 5):
        for values in itertools.product(range(3), repeat=length):
            raw = ", ".join(map(str, values))
            assert module.summarize_minutes(raw) == (length, sum(values))
            cases += 1
    for raw in ("", " ", ",", "1,", ",1", "1,,2", "-1", "2,-1", "1.5", "abc",
                "2,1_0", "+3", "２", "1 0", "0000000000", "9" * 5000):
        try:
            module.summarize_minutes(raw)
        except ValueError:
            pass
        else:
            raise AssertionError(f"accepted invalid input: {raw!r}")
        cases += 1
    assert module.summarize_minutes("10, 0, 25") == (3, 35)
    assert module.summarize_minutes(" 000, 999999999 , 1 ") == (3, 1000000000)
    cases += 2

    good = subprocess.run([sys.executable, str(PROGRAM)], input="10, 0, 25\n",
                          text=True, capture_output=True, check=True, timeout=5)
    assert good.stdout.endswith("3 records; 35 minutes\n") and not good.stderr
    invalid = ("", "\n", "10,,25\n", "1_0\n")
    for raw in invalid:
        bad = subprocess.run([sys.executable, str(PROGRAM)], input=raw,
                             text=True, capture_output=True, timeout=5)
        assert bad.returncode == 2 and bad.stderr.startswith("Invalid input:"), bad
        assert "records;" not in bad.stdout
    print(f"PASS: {cases} function cases, {1 + len(invalid)} CLI cases")


if __name__ == "__main__":
    main()
