"""核对 P2 两种 MAE。将执行给定的作答文件，只运行可信代码。"""

import argparse
from copy import deepcopy
import math
from pathlib import Path
import re
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory

ANSWER = Path(__file__).resolve().parents[1] / "answers" / "P2-report.md"


def cases():
    rows = [("s1", "A", 2, 4), ("s2", "A", 7, 14),
            ("s3", "A", 8, 16), ("s4", "B", 10, 10)]
    yield "v0", rows + [("s5", "C", 10, None)], (4, 2, (2.5, 4), (5, 8/3))
    yield "v10", rows + [("s5", "C", 10, 10)], (5, 3, (4, 16/5), (20/3, 16/9))
    yield "v20", rows + [("s5", "C", 10, 20)], (5, 3, (2, 26/5), (10/3, 46/9))
    yield "换序", rows[::-1], (4, 2, (2.5, 4), (5, 8/3))
    yield "零分钟", [("a", "Y", 3, 0)], (1, 1, (6, 10), (6, 10))
    yield "同人多次", [("a", "Y", 2, 7), ("b", "Y", 6, 10)], (2, 1, (2.5, 1.5), (2.5, 1.5))
    yield "重复号含缺失", [("a", "Y", 2, None), ("a", "X", 0, 0)], ValueError
    yield "重复号", rows + [rows[0]], ValueError
    yield "空数据", [], ValueError
    yield "全部缺失", [("a", "X", 1, None)], ValueError


def matches(got, expected):
    if type(got) is not tuple or len(got) != 4:
        return False
    if any(type(n) is not int for n in got[:2]) or got[:2] != expected[:2]:
        return False
    for pair, target in zip(got[2:], expected[2:]):
        if type(pair) is not tuple or len(pair) != 2:
            return False
        for value, want in zip(pair, target):
            if type(value) not in (int, float) or not math.isclose(value, want, abs_tol=1e-9):
                return False
    return True


def check(path):
    report = runpy.run_path(str(path)).get("report")
    if not callable(report):
        raise SystemExit("请先定义 report(rows)。")
    for name, rows, expected in cases():
        before = deepcopy(rows)
        try:
            got = report(rows)
        except ValueError as exc:
            if expected is not ValueError:
                raise SystemExit(f"{name} 意外拒绝有效输入：{exc}")
        else:
            if expected is ValueError:
                raise SystemExit(f"{name} 应抛出 ValueError。")
            if not matches(got, expected):
                raise SystemExit(f"{name} 请核对分母与权重，预期 {expected!r}，实际 {got!r}")
        if rows != before:
            raise SystemExit(f"{name} 修改了原始数据。")
    print("PASS P2 报告计算。请另行核对英文结论和版本说明。")


def run(path):
    command = [sys.executable, "-I", "-X", "utf8", __file__, "--worker", str(path)]
    try:
        return subprocess.run(command, stdin=subprocess.DEVNULL, capture_output=True,
                              timeout=5, encoding="utf-8")
    except subprocess.TimeoutExpired:
        raise SystemExit("检查超时，请检查循环和顶层调用。")


def self_test():
    blocks = re.findall(r"^```python\n(.*?)^```", ANSWER.read_text(encoding="utf-8"),
                        re.MULTILINE | re.DOTALL)
    if len(blocks) != 1:
        raise SystemExit("答案页应有一个独立的 Python 代码块。")
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / "report_ref.py"
        path.write_text(blocks[0], encoding="utf-8")
        result = run(path)
        if result.returncode or "PASS P2" not in result.stdout:
            raise SystemExit(f"参考实现未通过：{result.stderr}")
        for old, new, case in [
            ("mean(readers)", "mean(sessions)", "v0"),
            ("if minutes is None:", "if not minutes:", "零分钟"),
            ("if session in seen:", "if False:", "重复号含缺失"),
        ]:
            path.write_text(blocks[0].replace(old, new), encoding="utf-8")
            result = run(path)
            if not result.returncode or case not in result.stderr:
                raise SystemExit(f"未识别预期错例 {case}：{result.stderr}")
    print(f"PASS P2 参考实现通过 {len(list(cases()))} 项，识别 3 个错例。")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path, nargs="?")
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.self_test:
        if args.file is not None:
            parser.error("--self-test 不接受作答文件。")
        return self_test()
    if not args.file or not args.file.is_file():
        parser.error("请输入作答文件路径，例如 report.py。")
    if not args.worker:
        result = run(args.file)
        if result.returncode:
            raise SystemExit(result.stderr or "请检查报告函数。")
        print(result.stdout, end="")
        return
    try:
        check(args.file)
    except SystemExit as exc:
        if exc.code in (None, 0):
            raise SystemExit("作答程序提前退出。请直接返回结果。")
        raise
    except EOFError:
        raise SystemExit("请使用 report(rows) 的参数读取输入。")


if __name__ == "__main__":
    main()
