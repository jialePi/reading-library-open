"""Contest-style end-to-end solution for nonempty subarray sums, with signed values."""

import sys
import re

MAX_N = 200_000
MAX_VALUE = 1_000_000_000
MAX_TARGET = MAX_N * MAX_VALUE


def _decimal(token: bytes) -> int:
    if re.fullmatch(rb"[+-]?[0-9]+", token) is None:
        raise ValueError("invalid decimal integer")
    return int(token)


def count_target_subarrays(values: list[int], target: int) -> int:
    prefix = 0
    frequency = {0: 1}
    answer = 0
    for value in values:
        prefix += value
        answer += frequency.get(prefix - target, 0)
        frequency[prefix] = frequency.get(prefix, 0) + 1
    return answer


def solve(data: bytes) -> str:
    tokens = data.split()
    if len(tokens) < 2:
        raise ValueError("expected n and target")
    try:
        n, target = _decimal(tokens[0]), _decimal(tokens[1])
    except ValueError as exc:
        raise ValueError("invalid n or target") from exc
    if not 0 <= n <= MAX_N or not -MAX_TARGET <= target <= MAX_TARGET:
        raise ValueError("n or target outside stated bounds")
    if len(tokens) != n + 2:
        raise ValueError("expected exactly n values")
    try:
        values = [_decimal(token) for token in tokens[2:]]
    except ValueError as exc:
        raise ValueError("invalid array value") from exc
    if any(abs(value) > MAX_VALUE for value in values):
        raise ValueError("array value outside stated bounds")
    return str(count_target_subarrays(values, target))


def main() -> int:
    sys.stdout.reconfigure(newline="\n")
    try:
        result = solve(sys.stdin.buffer.read())
    except ValueError as error:
        print(f"input error: {error}", file=sys.stderr)
        return 2
    print(result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
