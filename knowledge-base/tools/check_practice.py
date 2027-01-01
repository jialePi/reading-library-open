"""第 2–4 周自测。会在本机执行指定的 Python 文件，只检查自己信任的作答。"""

import argparse
from bisect import bisect_left, bisect_right
from copy import deepcopy
from itertools import combinations_with_replacement, product
from pathlib import Path
import runpy
import subprocess
import sys


def matches(actual, expected):
    """Check the shape as well as the value (False and 0 compare equal)."""
    if type(actual) is not type(expected):
        return False
    if isinstance(expected, (tuple, list)):
        return len(actual) == len(expected) and all(
            matches(a, b) for a, b in zip(actual, expected)
        )
    return actual == expected


def check(functions, name, args, expected):
    func = functions.get(name)
    if not callable(func):
        raise SystemExit(f"请先定义 {name} 函数。")
    before = deepcopy(args)
    label = f"{name}({', '.join(map(repr, before))})"
    raised = False
    try:
        actual = func(*args)
    except EOFError:
        raise
    except Exception as error:
        if expected is not ValueError or not isinstance(error, ValueError):
            raise SystemExit(f"{label} 意外抛出 {type(error).__name__}（{error}）。")
        raised = True
        actual = None
    if not matches(args, before):
        raise SystemExit(f"{label} 修改了传入的数据，请保留原输入。")
    if expected is ValueError:
        if not raised:
            raise SystemExit(f"{label} 应抛出 ValueError。")
    elif not matches(actual, expected):
        raise SystemExit(f"{label} 应返回 {expected!r}，实际返回 {actual!r}。")
    return actual


def week2(functions):
    for rows in ([], [[]], [[1], [2, 3]], [[]] * 3, [[4]] * 2, [[0], [0]]):
        originals = rows.copy()
        result = check(functions, "snapshot", (rows,), deepcopy(rows))
        if any(a is not b for a, b in zip(rows, originals)):
            raise SystemExit("snapshot 替换了原列表中的行。")
        seen = {id(rows), *map(id, rows)}
        for part in [result, *result]:
            if id(part) in seen:
                raise SystemExit(f"snapshot({rows!r}) 仍共享列表。请检查外层和每一行。")
            seen.add(id(part))
    for n in (*range(10), 16, 17, 33):
        # The previous capacities copied are precisely the powers of two below n.
        moved = sum(2**k for k in range(n.bit_length()) if 2**k < n)
        check(functions, "counts", (n,), (n, n * n, moved))


def week3(functions):
    for name in ("brute_nonempty", "max_nonempty"):
        check(functions, name, ([],), ValueError)
        for size in range(1, 6):
            for values in product((-3, 0, 2), repeat=size):
                best = max(sum(values[i:j]) for i in range(size) for j in range(i + 1, size + 1))
                check(functions, name, (list(values),), best)
        check(functions, name, ([-3, -1, -2],), -1)
        check(functions, name, ([2, -5, 4, 3],), 7)


def week4(functions):
    for size in range(6):
        for values in combinations_with_replacement((-1, 0, 2), size):
            for x in range(-2, 4):
                bounds = bisect_left(values, x), bisect_right(values, x)
                check(functions, "equal_range", (list(values), x), bounds)
    for capacity, quota in product(range(1, 4), range(5)):
        for initial in ([], ["A"], ["A", "B"], ["B", "A", "B"]):
            for arrivals in ([], ["D"], ["C", "D", "C", "E"]):
                expected = ValueError
                if len(initial) <= capacity:
                    free = capacity - max(0, len(initial) - quota)
                    expected = initial + arrivals[:free], arrivals[free:]
                check(functions, "batch", (initial, arrivals, capacity, quota), expected)
    for capacity, quota in ((0, 1), (-1, 0), (2, -1)):
        check(functions, "batch", ([], [], capacity, quota), ValueError)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    checks = {"2": week2, "3": week3, "4": week4}
    parser.add_argument("week", choices=checks, help="周次")
    parser.add_argument("practice", type=Path, help="作答文件，例如 week2.py")
    parser.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if not args.practice.is_file():
        parser.error(f"找不到 {args.practice}，请检查文件名和当前目录。")
    if not args.worker:
        command = [sys.executable, "-I", "-X", "utf8", __file__, "--worker", *sys.argv[1:]]
        try:
            return subprocess.run(command, stdin=subprocess.DEVNULL, timeout=5).returncode
        except subprocess.TimeoutExpired:
            raise SystemExit("自测超时，请检查循环的退出条件。")
    try:
        checks[args.week](runpy.run_path(str(args.practice)))
    except EOFError:
        raise SystemExit("请移除顶层 input()，函数从参数读取输入。")
    except SystemExit as error:
        if error.code in (None, 0):
            raise SystemExit("练习提前退出。请用 return 返回结果。")
        raise
    print(f"PASS 第 {args.week} 周固定用例通过。请另交自己的测试、推理和成本分析。")


if __name__ == "__main__":
    sys.exit(main())
