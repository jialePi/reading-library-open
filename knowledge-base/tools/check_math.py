"""数学桥接作答自测。会执行本地文件，只检查自己信任的代码。"""

import argparse
from copy import deepcopy
import math
from pathlib import Path
import runpy
import subprocess
import sys


def matches(got, expected):
    if isinstance(expected, (tuple, list)):
        return type(got) is type(expected) and len(got) == len(expected) and all(
            matches(a, b) for a, b in zip(got, expected)
        )
    return type(got) in (float, int) and math.isclose(
        got, expected, rel_tol=1e-7, abs_tol=1e-7
    )


def cases_b1():
    yield "predict", ([[1, 3], [2, 0]], [2, 4], 1), [15, 5]
    yield "predict", ([[3, 1], [0, 2]], [4, 2], 1), [15, 5]
    yield "predict", ([[2, 0, -1]], [0.5, 2, 3], -1), [-3]
    yield "predict", ([], [1], 4), []
    yield "predict", ([], [], 1), ValueError
    yield "predict", ([[1], []], [2], 1), ValueError
    yield "predict", ([[1, 2]], [1], 0), ValueError
    for p in (1, 0.5, 0.125, 0.0625, 0.3):
        yield "bits", (p,), -math.log(p, 2)
    for p in (-0.5, 0, 1.01):
        yield "bits", (p,), ValueError


def cases_b2():
    # Cross-check the analytical gradient by perturbing each parameter separately.
    for x, y in ((3, 5), (0, 4), (-2, 1), (0.5, -1.25)):
        def loss(w, b):
            return (w * x + b - y) ** 2 / 2

        for w, b in ((2, 1), (0, y), (-0.5, 0.75)):
            h = 1e-4
            dw = (loss(w + h, b) - loss(w - h, b)) / (2 * h)
            db = (loss(w, b + h) - loss(w, b - h)) / (2 * h)
            yield "gradient", (w, b, x, y), (dw, db)


def cases_b3():
    # Area of the trapezoid for the probability, triangle centroid for the mean.
    for length in (0.25, 3, 180):
        for left, right in ((-2, -1), (-1, 2), (0.5, 0.5), (1, 2),
                            (-0.5, 0.5), (1 / 3, 4 / 3), (0.25, 0.75)):
            mass = max(0, min(right, 1) - max(left, 0)) * (min(right, 1) + max(left, 0))
            yield "wait", (length, left * length, right * length), (mass, 2 * length / 3)
    for args in ((0, 0, 0), (-2, 0, 1), (3, 1, 0)):
        yield "wait", args, ValueError


def check(functions, name, args, expected):
    fn = functions.get(name)
    if not callable(fn):
        raise SystemExit(f"请先定义函数 {name}。")
    before = deepcopy(args)
    label = name + repr(args)
    try:
        result = fn(*args)
    except EOFError:
        raise
    except Exception as exc:
        if expected is not ValueError or not isinstance(exc, ValueError):
            raise SystemExit(f"{label} 意外抛出 {type(exc).__name__}（{exc}）。")
    else:
        if expected is ValueError:
            raise SystemExit(f"{label} 应抛出 ValueError。")
        if not matches(result, expected):
            raise SystemExit(f"{label} 期望 {expected!r}，实际返回 {result!r}。")
    if args != before:
        raise SystemExit(f"{label} 改动了输入。")


def main():
    groups = {"B1": cases_b1, "B2": cases_b2, "B3": cases_b3}
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("level", choices=[*groups, "all"])
    parser.add_argument("practice", type=Path, help="作答文件，如 bridge.py")
    parser.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if not args.practice.is_file():
        parser.error(f"找不到 {args.practice}，请核对文件名和当前目录。")
    if not args.worker:
        command = [sys.executable, "-I", "-X", "utf8", __file__, "--worker", *sys.argv[1:]]
        try:
            return subprocess.run(command, stdin=subprocess.DEVNULL, timeout=5).returncode
        except subprocess.TimeoutExpired:
            raise SystemExit("检查超时，请先排查循环和文件顶层代码。")

    try:
        functions = runpy.run_path(str(args.practice))
        for level, cases in groups.items():
            if args.level in (level, "all"):
                count = 0
                for name, inputs, expected in cases():
                    check(functions, name, inputs, expected)
                    count += 1
                print(f"PASS {level} 通过 {count} 组固定用例。")
    except EOFError:
        raise SystemExit("请从函数参数读取输入，移除顶层 input()。")
    except SystemExit as error:
        if error.code in (None, 0):
            raise SystemExit("程序提前退出，请用 return 返回函数结果。")
        raise
    print("另交手算推导、独立测试与变式解释。")


if __name__ == "__main__":
    sys.exit(main())
