"""Check the boundary cases in 实例复核-C.md. --run requires a trusted checkout."""
import argparse
import re
import subprocess
from typing import NamedTuple

from check_case_programs import SOLUTIONS, test_program


class Probe(NamedTuple):
    # Stop before the worked example so its own assertions do not detect our fault.
    stop: str
    change: tuple[str, str]
    exercise: str
    expected: object
    incorrect: object


PROBES = {
    "M21": Probe(
        "left, ledger = 8, {}",
        ("count > left - 2", "count >= left - 2"),
        """before = {"X": 3}
decision, left, after = book(5, before, "Y", 3)
observed = decision, left, before, after""",
        ("接受", 2, {"X": 3}, {"X": 3, "Y": 3}),
        ("拒绝", 5, {"X": 3}, {"X": 3}),
    ),
    "M22": Probe(
        "assert run({0, 1})",
        ("streak = 0", "pass"),
        "observed = run({0, 1, 5})",
        ([0, 1, 4, 5, 6, 7, 8], list("ABDE"), ["F"]),
        ([0, 1, 4, 5, 8], list("AB"), list("DEF")),
    ),
    "M23": Probe(
        "requests = {",
        ("seen[key].add(result)", "seen[key] = {result}"),
        """requests = {"A": (3, 15, 12, 3, 1, 1, 1, 1)}
observed = audit(requests, [("A", 1), ("A", 0)])""",
        ([], ["A"], (0, 1)),
        (["A"], [], (1, 1)),
    ),
    "M24": Probe(
        "old = (",
        ("count > capacity - len(draft)", "count >= capacity - len(draft)"),
        'observed = publish((10, "蓝"), [1, 0, 2, 1, 1, 2], 3)',
        ((1, "蓝蓝金"), [(2, 2), (4, 3)]),
        ((10, "蓝"), (4, "容量不足")),
    ),
    "M25": Probe(
        "old = [",
        ("start <= day < end", "start < day < end"),
        """card = ["new", "东室", 1, "纸舟"]
observed = accept(card, tag(card), 5), sorted(received)""",
        (True, [1]),
        (False, []),
    ),
    "M26": Probe(
        "stock = {",
        ("if x is not None]", "if x]"),
        """report = plan({"07": None}, [("07", 1, None), ("07", 2, 0), ("07", 3, None)])
observed = report, score(report, {"07": 2})""",
        ({"07": (0, None)}, (1, 2)),
        ({"07": (None, None)}, (0, None)),
    ),
    "M27": Probe(
        "spec = (",
        ("bool(report) and all(", "all("),
        "observed = inspect([], (5, 16, 17))",
        ({}, False),
        ({}, True),
    ),
    "M28": Probe(
        "old = [",
        ("tip-h+1 >= 2", "tip-h+1 > 2"),
        'observed = shipping([("A", 1), ("B", 1)], set())[1:]',
        (["A"], []),
        ([], []),
    ),
    "M29": Probe(
        "result = report()",
        ("price > limit", "price >= limit"),
        "observed = report(limit=13, cash=115)",
        ([(10, 3), (11, 4), (13, 3)], (0, 10, 120, 15)),
        ([(10, 3), (11, 4)], (39, 7, 123, 12)),
    ),
    "M30": Probe(
        "data = audit(rows)",
        ('if a == "T":', 'if a == "T" and b != "T":'),
        """items = rows[:-1] + [(8, "手写", "T", "T")]
observed = audit(items)[3:]""",
        ([4, 8], [8]),
        ([4], [8]),
    ),
}


def check(code, probe, run):
    text = (SOLUTIONS / f"{code}.md").read_text(encoding="utf-8")
    blocks = re.findall(r"^\x60{3}python\n(.*?)^\x60{3}$", text, re.M | re.S)
    if len(blocks) != 1:
        raise ValueError("需要单独一段 Python 实现")
    full = blocks[0]
    base, marker, _ = full.partition("\n" + probe.stop)
    old, new = probe.change
    if not marker or base.count(old) != 1 or probe.expected == probe.incorrect:
        raise ValueError("请重新核对示例、变更位置和预期值")
    versions = [
        ("题面示例", full),
        ("边界", base + "\n" + probe.exercise + f"\nassert observed == {probe.expected!r}, observed\n"),
        ("错例", base.replace(old, new) + "\n" + probe.exercise
         + f"\nassert observed == {probe.incorrect!r}, observed\n"
         + f"assert observed != {probe.expected!r}, observed\n"),
    ]
    for label, program in versions:
        try:
            compile(program, code, "exec")
            if run:
                test_program("python", program)
        except (SyntaxError, RuntimeError, OSError, subprocess.TimeoutExpired) as err:
            raise ValueError(f"{label}检查失败，{err}") from err


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", action="store_true", help="运行已审阅的参考代码和测试副本")
    args = parser.parse_args()
    for code, probe in PROBES.items():
        try:
            check(code, probe, args.run)
        except ValueError as err:
            raise SystemExit(f"{code} {err}") from err
        if args.run:
            print(code, "通过，正确结果", probe.expected, "错例结果", probe.incorrect)
    print("运行通过" if args.run else "仅清点和语法检查，未运行", len(PROBES), "组项目、边界和错例")


if __name__ == "__main__":
    main()
