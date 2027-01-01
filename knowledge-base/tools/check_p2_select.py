"""检查 M10 小实验。会执行指定的 Python 文件，请只检查自己的可信作答。"""

import argparse
from fractions import Fraction
from pathlib import Path
import re
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory


def cases():
    train = [(1, "A", 1, 5), (2, "B", 2, 7), (3, "A", 3, 9)]
    valid = [(4, "C", 1, 5), (5, "C", 4, 11), (6, "D", 5, 8)]
    line = ("line", Fraction(7, 3), Fraction(5, 3), 2, 3)
    yield "会话等权", train, valid, line
    yield "行序无关", train[::-1], valid[::-1], line
    yield "均值胜出", train, [(4, "C", 1, 7), (5, "D", 4, 7)], ("mean", 0, 3, 0, 7)
    yield "同分", train, [(4, "C", 3, 8)], ("mean", 1, 1, 0, 7)
    yield "负斜率", [(1, "A", 1, 4), (2, "B", 3, 0)], [
        (3, "C", 4, 0), (4, "D", 1, 4)
    ], ("line", 2, 1, -2, 6)
    yield "精确分数", [(1, "A", 1, 1), (2, "A", 2, 2), (3, "B", 4, 2)], [
        (4, "C", 1, 1), (5, "C", 7, 3)
    ], ("line", 1, Fraction(1, 7), Fraction(2, 7), 1)
    yield "读者交叉", train, [*valid, (7, "B", 2, 6)], ValueError
    yield "同日", train, [(3, "D", 2, 6)], ValueError
    yield "日期倒置", train[::-1], [*valid, (2, "D", 2, 6)], ValueError
    yield "空训练", [], valid, ValueError
    yield "空验证", train, [], ValueError
    yield "页数恒定", [(1, "A", 2, 5), (2, "B", 2, 7)], valid, ValueError


def grade(path):
    select = runpy.run_path(str(path)).get("select_model")
    if not callable(select):
        raise SystemExit("请先定义 select_model(train, valid)。")
    for count, (name, train, valid, expected) in enumerate(cases(), 1):
        before = train.copy(), valid.copy()
        try:
            result = select(train, valid)
        except ValueError as error:
            if expected is not ValueError:
                raise SystemExit(f"{name} 用例不应被拒绝（{error}）。")
        except Exception as error:
            raise SystemExit(f"{name} 用例意外抛出 {type(error).__name__}（{error}）。")
        else:
            if expected is ValueError:
                raise SystemExit(f"{name} 用例应抛出 ValueError。")
            if (type(result) is not tuple or len(result) != 5
                    or any(type(x) not in (int, Fraction) for x in result[1:])):
                raise SystemExit(f"{name} 用例需要五元组，四个数值须为整数或 Fraction。")
            if result != expected:
                raise SystemExit(f"{name} 用例应返回 {expected!r}，实际返回 {result!r}。")
        if (train, valid) != before:
            raise SystemExit(f"{name} 用例修改了输入。")
    print(f"PASS M10 选型实验通过 {count} 组检查。请另核对冻结记录与迁移题。")


def run(path, *, capture=False):
    try:
        return subprocess.run([sys.executable, "-I", "-X", "utf8", "-B", __file__, "--worker", str(path)],
                              stdin=subprocess.DEVNULL, timeout=5, encoding="utf-8", capture_output=capture)
    except subprocess.TimeoutExpired:
        raise SystemExit("自测超时，请检查循环和顶层代码。")


def self_test():
    answer = Path(__file__).resolve().parents[1] / "answers" / "P2-select.md"
    blocks = re.findall(r"^```python\n(.*?)^```", answer.read_text(encoding="utf-8"), re.M | re.S)
    if len(blocks) != 1:
        raise SystemExit("P2-select.md 应有一个独立 Python 代码块。")
    variants = [
        ("同分", "if base <= line:", "if base < line:"),
        ("读者交叉", "if {row[1]", "if False and {row[1]"),
        ("同日", ">= min(row[0]", "> min(row[0]"),
        ("会话等权", "x_bar =", "train = train + valid\n    x_bar ="),
    ]
    with TemporaryDirectory() as folder:
        path = Path(folder) / "select_model.py"
        path.write_text(blocks[0], encoding="utf-8")
        result = run(path, capture=True)
        if result.returncode or "PASS M10" not in result.stdout:
            raise SystemExit(f"参考实现未通过。{result.stdout}{result.stderr}")
        for case, old, new in variants:
            if blocks[0].count(old) != 1:
                raise SystemExit(f"请同步更新{case}错例的替换位置。")
            path.write_text(blocks[0].replace(old, new), encoding="utf-8")
            result = run(path, capture=True)
            if not result.returncode or case not in result.stderr:
                raise SystemExit(f"未按预期识别{case}错例。{result.stdout}{result.stderr}")
    print(f"PASS M10 参考实现通过，识别 {len(variants)} 个错例。")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("practice", nargs="?", type=Path, help="如 select_model.py")
    group.add_argument("--self-test", action="store_true", help="核对参考实现与故意写错的版本")
    parser.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.self_test:
        self_test()
    elif not args.practice.is_file():
        parser.error(f"找不到 {args.practice}，请核对文件名及当前目录。")
    elif args.worker:
        try:
            grade(args.practice)
        except EOFError:
            raise SystemExit("请把数据作为函数参数传入，避免顶层 input()。")
        except SystemExit as error:
            if error.code in (None, 0):
                raise SystemExit("作答提前退出，请用 return 返回结果。")
            raise
    else:
        return run(args.practice).returncode


if __name__ == "__main__":
    sys.exit(main())
