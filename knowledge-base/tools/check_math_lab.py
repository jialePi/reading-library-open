"""数学合练自测。默认检查库内示例。带路径时会执行该文件，只运行自己信任的代码。"""

import argparse
from copy import deepcopy
from fractions import Fraction
from math import isclose
from pathlib import Path
import runpy
import subprocess
import sys


REFERENCE = Path(__file__).resolve().parents[1] / "examples" / "math_lab.py"
POSTER = [[4, 8, 8], [7, 5, 7], [5, 5, 5]]
CARD = [[2, 6, 3], [8, 6, 7]]
POINT = [[2, 2, 1], [2, 2, 3]]
BAD_ROWS = [[], [[]], [[1, 3, 2], [4, 6]], [[1, 2, 3, 4]]]


def measure_directly(rows, x):
    """从起点与全程变化量复核两列。"""
    levels = [a + (b - a) * x for a, b, _ in rows]
    return levels, [y - row[2] for y, row in zip(levels, rows, strict=True)]


def cases_b1():
    for rows in (POSTER, CARD, [[4, -2, 2]], [[2, 2, 1], [2, 2, 1]]):
        for x in (0, 0.25, 0.5, 1):
            expected = measure_directly(rows, x)
            yield "measure", (rows, x), expected
            reverse = [[b, a, g] for a, b, g in rows]
            yield "measure", (reverse, 1 - x), expected
    for bad in BAD_ROWS:
        yield "measure", (bad, 0), ValueError
    for x in (-0.1, 1.1):
        yield "measure", (POSTER, x), ValueError


def curve_from_three_points(rows):
    """用三个位置的实际平方误差确定二次式 ax²+bx+c，不沿用学生的梯度公式。"""
    def loss(x):
        _, differences = measure_directly(rows, x)
        return sum(d**2 for d in differences) / len(differences)

    c = loss(Fraction(0))
    half = loss(Fraction(1, 2))
    end = loss(Fraction(1))
    a = 2 * (c + end - 2 * half)
    b = end - c - a
    candidates = [Fraction(0), Fraction(1)]
    if a > 0 and 0 < -b / (2 * a) < 1:
        candidates.append(-b / (2 * a))
    best = min(candidates, key=loss)
    return float(a), float(b), (float(best), float(loss(best)))


def cases_b2():
    for rows in (
        POSTER, CARD, POINT, [[4, 6, 2]], [[4, 6, 7]], [[3, 0, 2]],
        [[0, 1, 1], [0, 1, 0], [0, 1, 1]], [[0, 8, 3], [4, 4, 7]],
        [[1, -3, -2], [0, 2, 1], [3, 10, 6], [2, 0, 2]],
        [[0.25, 1.75, 0.5], [3, 2.5, 2.75]],
    ):
        a, b, best = curve_from_three_points(rows)
        for x in (0, 0.5, 0.75, 1):
            yield "slope", (rows, x), 2 * a * x + b
        yield "fit", (rows,), best
    for bad in BAD_ROWS:
        yield "slope", (bad, 0.5), ValueError
        yield "fit", (bad,), ValueError
    for x in (-0.25, 1.01):
        yield "slope", (CARD, x), ValueError


def risk_by_pieces(rows, x, lo, hi, tol):
    """用端点和中点核算期望，用所有合格边界切段核算概率。"""
    _, differences = measure_directly(rows, x)

    def loss(u):
        return sum((d + u) ** 2 for d in differences) / len(differences)

    def ok(u):
        return all(abs(d + u) <= tol for d in differences)

    if lo == hi:
        return loss(lo), int(ok(lo))

    # 对任意二次多项式，区间平均等于左端、中点、右端值按 1:4:1 加权。
    # 对 1、u、u² 分别展开即可验证。
    expected = (loss(lo) + 4 * loss((lo + hi) / 2) + loss(hi)) / 6

    # 两个相邻分界点之间，每一行的合格情况都不变。
    cuts = {lo, hi}
    for d in differences:
        cuts.update(u for u in (-tol - d, tol - d) if lo < u < hi)
    positions = sorted(cuts)
    length = sum(b - a for a, b in zip(positions, positions[1:]) if ok((a + b) / 2))
    return expected, length / (hi - lo)


def cases_b3():
    for rows in (POSTER, CARD, POINT, [[1, 1, 1]], [[-2, 3, 4], [4, 4, 2]]):
        for x in (0, 0.5, 1):
            for lo, hi, tol in (
                (-1, 3, 2), (-2, 1, 1), (0, 0, 1), (0.5, 0.5, 0),
                (-2, 2, 0), (-1, 1, 20), (1.25, 3.75, 0.5),
            ):
                args = rows, x, lo, hi, tol
                yield "risk", args, risk_by_pieces(*args)
    for x in (0.7, 2 / 3):
        args = POSTER, x, -1, 3, 2
        yield "risk", args, risk_by_pieces(*args)
    for bad in BAD_ROWS:
        yield "risk", (bad, 0, -1, 1, 1), ValueError
    for args in ((1.1, 0, 0, 0), (-0.1, -1, 1, 2), (0, 3, 1, 2), (0, 0, 0, -1)):
        yield "risk", (POSTER, *args), ValueError


STAGES = {"B1": cases_b1, "B2": cases_b2, "B3": cases_b3}
TIPS = {
    "measure": "检查 A、B 的权重、残差方向和两列的返回顺序。",
    "slope": "检查每行的亮度变化量、平方带出的 2 和分母。",
    "fit": "检查常量行、两端限制，以及选定位置后的实际误差。",
    "risk": "检查先平方再平均，所有行取交集，固定偏移另行判断。",
}


def matches(value, expected):
    if isinstance(expected, (list, tuple)):
        return (
            type(value) is type(expected)
            and len(value) == len(expected)
            and all(matches(x, y) for x, y in zip(value, expected))
        )
    return type(value) in (int, float) and isclose(value, expected, abs_tol=1e-7, rel_tol=1e-7)


def check_one(functions, name, inputs, expected):
    fn = functions.get(name)
    if not callable(fn):
        raise SystemExit(f"请先定义 {name} 函数。")
    args = deepcopy(inputs)
    label = name + repr(inputs)
    try:
        actual = fn(*args)
    except EOFError:
        raise
    except Exception as exc:
        if expected is not ValueError or not isinstance(exc, ValueError):
            raise SystemExit(f"{label} 意外抛出 {type(exc).__name__}（{exc}）。")
    else:
        if expected is ValueError:
            raise SystemExit(f"{label} 应抛出 ValueError。请复查程序约定。")
        if not matches(actual, expected):
            raise SystemExit(f"{label} 期望 {expected!r}，实际返回 {actual!r}。{TIPS[name]}")
    if args != inputs:
        raise SystemExit(f"{label} 改动了输入。请在新列表中保存结果。")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("practice", nargs="?", type=Path, help="自己的作答文件，如 my_math_lab.py")
    parser.add_argument("--stage", choices=[*STAGES, "all"], default="all", help="只检查指定关卡")
    parser.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    practice = args.practice if args.practice is not None else REFERENCE
    if not practice.is_file():
        parser.error(f"找不到 {practice}，请核对文件名和当前目录。")
    if not args.worker:
        command = [sys.executable, "-I", "-X", "utf8", "-B", __file__, "--worker", *sys.argv[1:]]
        try:
            return subprocess.run(command, stdin=subprocess.DEVNULL, timeout=5).returncode
        except subprocess.TimeoutExpired:
            raise SystemExit("检查超时，请排查循环和文件顶层代码。")

    print("自检库内参考实现。" if args.practice is None else f"检查作答文件 {practice}")
    try:
        functions = runpy.run_path(str(practice))
        for stage, cases in STAGES.items():
            if args.stage not in (stage, "all"):
                continue
            count = 0
            for name, inputs, expected in cases():
                check_one(functions, name, inputs, expected)
                count += 1
            print(f"PASS {stage} 通过 {count} 组调用。")
    except EOFError:
        raise SystemExit("请从函数参数读取输入，移除顶层 input()。")
    except SystemExit as error:
        if error.code in (None, 0):
            raise SystemExit("程序提前退出，请用 return 返回函数结果。")
        raise
    print("另请核对手算、反例、最优性证明与给委托人的建议。")


if __name__ == "__main__":
    sys.exit(main())
