"""Independent brute-force oracle and process checks for the contest solution."""

from itertools import product
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "examples"))
from count_target_subarrays import count_target_subarrays, solve  # noqa: E402


def brute(values: tuple[int, ...], target: int) -> int:
    answer = 0
    for left in range(len(values)):
        total = 0
        for right in range(left, len(values)):
            total += values[right]
            if total == target:
                answer += 1
    return answer


cases = 0
for size in range(7):
    for values in product(range(-2, 3), repeat=size):
        for target in range(-3, 4):
            assert count_target_subarrays(list(values), target) == brute(values, target), (values, target)
            cases += 1

assert solve(b"3 1\n1 -1 1\n") == "3"
assert solve(b"2 0\n0 0\n") == "3"
assert solve(b"0 0\n") == "0"
assert solve(b"3 1\n1\n-1 1\n") == "3"
for invalid in (b"", b"x 1\n", b"2 1\n1\n", b"1 1\n2 3\n", b"-1 0\n", b"1 0\n1000000001\n", b"1 0\n1_0\n"):
    try:
        solve(invalid)
    except ValueError:
        pass
    else:
        raise AssertionError(invalid)

script = ROOT / "examples" / "count_target_subarrays.py"
for data, expected in [(b"3 1\n1 -1 1\n", "3\n"), (b"2 0\n0 0\n", "3\n"), (b"0 0\n", "0\n")]:
    run = subprocess.run([sys.executable, str(script)], input=data, capture_output=True, check=False)
    assert (run.returncode, run.stdout.decode(), run.stderr) == (0, expected, b""), run
bad = subprocess.run([sys.executable, str(script)], input=b"1 0\nnope\n", capture_output=True, check=False)
assert bad.returncode == 2 and bad.stdout == b"" and b"input error" in bad.stderr
print(f"PASS: {cases} brute-force cases, boundary inputs and subprocess stdout/stderr/exit")
