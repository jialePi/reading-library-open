"""M06 与 M08 拟合练习。仅运行自己信任的本地作答。"""

import argparse
from fractions import Fraction
from itertools import combinations
from pathlib import Path
import re
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory

TOOLS = Path(__file__).resolve().parent


def oracle(rows, cap=None):
    # 用每对样本的差计算斜率。分子分母分别是 n*Sxy 和 n*Sxx。
    data = [(Fraction(str(x)), Fraction(str(y))) for x, y in rows]
    pairs = [(x - u, y - v) for (x, y), (u, v) in combinations(data, 2)]
    denom = sum(dx * dx for dx, dy in pairs)
    if not denom or (cap is not None and cap <= 0):
        return ValueError
    w = sum(dx * dy for dx, dy in pairs) / denom
    if cap is not None:
        w = min(Fraction(str(cap)), max(Fraction(0), w))
    b = sum(y - w * x for x, y in data) / len(data)
    if cap is None:
        return float(w), float(b)
    # 精确有理数运算下，二次目标的单位步长中心差分就是偏导。
    def loss(slope, intercept):
        return sum((slope * x + intercept - y) ** 2 for x, y in data) / 2

    dw = (loss(w + 1, b) - loss(w - 1, b)) / 2
    db = (loss(w, b + 1) - loss(w, b - 1)) / 2
    return float(w), float(b), float(dw), float(db)


def grade(path):
    sys.path.insert(0, str(TOOLS))
    from check_math import check

    samples = [
        [(1, 4), (2, 5), (4, 12), (5, 11)],
        [(1, 11), (2, 12), (4, 5), (5, 4)],
        [(10, 12), (10.001, 12.001)],
        [(10, 12), (10.001, 12.003)],
        [(2, 9), (0, 3), (2, 6), (1, 4)],
        [(2, 1), (4, 1)],
        [(1, 1), (3, 4)],
        [], [(0, 3)], [(0.1, 1), (0.1, 2), (0.1, 3)],
    ]
    try:
        functions = runpy.run_path(str(path))
        for rows in samples:
            check(functions, "fit", (rows,), oracle(rows))
        print(f"PASS M06 fit 通过 {len(samples)} 组。")
        caps = (0.25, 1.5, 3, 5)
        for rows in samples:
            for cap in caps:
                check(functions, "bounded", (rows, cap), oracle(rows, cap))
        for cap in (-1, 0):
            check(functions, "bounded", (samples[0], cap), ValueError)
        print(f"PASS M08 bounded 通过 {len(samples) * len(caps) + 2} 组。")
    except EOFError:
        raise SystemExit("请从函数参数读取数据，移除顶层 input()。")
    except SystemExit as exc:
        if exc.code in (None, 0):
            raise SystemExit("程序提前退出，请用 return 返回函数结果。")
        raise


def run(path, capture=False):
    command = [sys.executable, "-I", "-X", "utf8", "-B", __file__, "--worker", str(path)]
    try:
        return subprocess.run(command, stdin=subprocess.DEVNULL, timeout=5,
                              encoding="utf-8", capture_output=capture)
    except subprocess.TimeoutExpired:
        raise SystemExit("自测超时，请检查循环和文件顶层代码。")


def self_test():
    page = TOOLS.parent / "answers" / "P2-fit.md"
    blocks = re.findall(r"^```python\n(.*?)^```", page.read_text(encoding="utf-8"), re.M | re.S)
    if len(blocks) != 1:
        raise SystemExit("P2-fit 答案页需要一个独立 Python 代码块。")
    mistakes = [
        ("fit", "def fit(rows): return original(rows)[0], 0"),
        ("fit", "def fit(rows): return original(rows) if len(rows) >= 2 else (0, 0)"),
        ("bounded", "def bounded(rows, cap): return original(rows, cap)[:2] + (0, 0)"),
        ("bounded", "def bounded(rows, cap):\n    w, b, dw, db = original(rows, cap)\n"
                    "    return w, fit(rows)[1], dw, db"),
    ]
    with TemporaryDirectory() as folder:
        path = Path(folder) / "fit.py"
        path.write_text(blocks[0], encoding="utf-8")
        result = run(path, capture=True)
        if result.returncode or "PASS M08" not in result.stdout:
            raise SystemExit(f"参考实现未通过。{result.stdout}{result.stderr}")
        print(result.stdout.strip())
        for name, change in mistakes:
            path.write_text(blocks[0] + f"\noriginal = {name}\n{change}\n", encoding="utf-8")
            result = run(path, capture=True)
            if not result.returncode or name not in result.stderr:
                raise SystemExit(f"未识别 {name} 错例。{result.stderr}")
    print(f"PASS 检出 {len(mistakes)} 个错例。")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    choice = parser.add_mutually_exclusive_group(required=True)
    choice.add_argument("practice", nargs="?", type=Path, help="作答文件，如 fit.py")
    choice.add_argument("--self-test", action="store_true", help="核对参考实现与错例")
    parser.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.self_test:
        self_test()
    elif not args.practice.is_file():
        parser.error(f"找不到 {args.practice}，请核对当前目录。")
    elif args.worker:
        grade(args.practice)
    else:
        return run(args.practice).returncode


if __name__ == "__main__":
    sys.exit(main())
