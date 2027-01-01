"""Probe the M01–10 project answers, then repeat with one fault.

Each probe uses the definitions in the published answer instead of the example
driver. Both variants must compile, exit normally and print the exact result
specified below. A crash is never evidence that a test detects the intended bug.
"""
import argparse
from dataclasses import dataclass
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

SOLUTIONS = Path(__file__).resolve().parents[1] / "answers" / "实例课"


@dataclass(frozen=True)
class Probe:
    module: str
    driver_start: str
    driver: str
    before: str
    after: str
    expected: str
    faulty: str


PROBES = (
    Probe(
        "M01", "int main(void) {",
        r'''int main(void) {
    Order orders[] = {{7, 5}, {1000, 4}};
    int stock = 3;
    int accepted = accept_batch(orders, 2, &stock);
    printf("reject %d %d\n", accepted, stock);
    stock = 3;
    orders[1].id = 999;
    accepted = accept_batch(orders, 2, &stock);
    printf("accept %d %d\n", accepted, stock);
    return 0;
}''',
        "left -= slips[i].paper;", "left -= slips[i].paper; *stock = left;",
        "reject 0 3\nP7 2\nP999 1\naccept 1 0",
        "reject 0 1\nP7 2\nP999 1\naccept 1 0",
    ),
    Probe(
        "M02", "jobs = [",
        '''rows = [("A", 0, 10, 4), ("B", 10, 20, 4), ("C", 0, 20, 7)]
value, plan, _, _ = schedule(rows)
print(value, "".join(plan), brute(rows))
print(schedule([("A", 0, 10, 4), ("B", 10, 20, 3), ("C", 0, 20, 7)])[1][0])''',
        "from bisect import bisect_right", "from bisect import bisect_left as bisect_right",
        "8 AB 8\nC", "7 C 8\nC",
    ),
    Probe(
        "M03", "sample = [",
        '''args = ([0, 0, 0], 1, 2, 0)
print(fast(*args), slow(*args))''',
        "counts[key] -= 1", "counts[key] = 0",
        "5 5", "3 5",
    ),
    Probe(
        "M04", "assert replay(",
        '''backlog, timely, total, ok = replay([7, 0, 13, 0, 0, 0], 3)
print(backlog[5], timely, total, ok)''',
        "100 * timely >= 95", "100 * timely > 95",
        "0 19 20 True", "0 19 20 False",
    ),
    Probe(
        "M05", "cards = [",
        '''print(*festival([], [], [])[:2])
tasks = ["撰稿", "校对", "配图", "印刷"]
edges = [("撰稿", "校对"), ("校对", "印刷"), ("配图", "印刷")]
early = ["配图", "撰稿", "印刷", "校对"]
for memo in (False, True):
    print(*festival(tasks, edges, early, memoize=memo)[:2])
print(festival(tasks, edges+[("撰稿", "配图")], tasks)[0])''',
        "elif need[x] - done:", "elif need[x] and not (need[x] & done):",
        "1 通过\n3 第3步缺少校对\n3 第3步缺少校对\n2", "1 通过\n3 通过\n3 通过\n2",
    ),
    Probe(
        "M06", "rows = [",
        '''(a, _), (b, _) = calibrate([(4, 0, 4, 1), (0, 4, 4, -1)])
print(*recover(8, -1, a, b))''',
        "p / a, q / b", "p / a, abs(q) / b",
        "2.0 6.0", "6.0 2.0",
    ),
    Probe(
        "M07", "data = [",
        '''data = [("白", 900, 4, 6, 1, 39), ("夜", 100, 6, 4, 4, 36)]
_, table, best = estimate(data, 200)
print(*next(row for row in table if row[0] == best))''',
        "r[1] <= limit", "r[1] < limit",
        "只查亮灯 200 26 720", "不复核 0 110 2200",
    ),
    Probe(
        "M08", "for cap in [",
        '''goals = [1, 1, 0]
amounts, loss, price = allocate(goals, 1)
actual = sum((d - a) ** 2 for d, a in zip(goals, amounts))
print(*amounts, loss, price, actual)''',
        "return x, loss, price", "return [int(v) for v in x], loss, price",
        "1/2 1/2 0 1/2 1 1/2", "0 0 0 1/2 1 2",
    ),
    Probe(
        "M09", "size, wire = send(",
        '''try:
    print(receive(1, "110"))
except ValueError as error:
    print(error)''',
        'if size % 2 and bits[-1] != "0":\n        raise ValueError("填充错误")',
        '# 忽略填充位',
        "填充错误", "A",
    ),
    Probe(
        "M10", "fit = [",
        '''_, tree = train([(10,0), (20,0), (30,0), (40,0), (50,1)])
print(tree(None), score(tree, [(None,1)]))''',
        "p >= Q(1, 5)", "p > Q(1, 5)",
        "1/5 0", "1/5 80",
    ),
)


def prepare(probe):
    text = (SOLUTIONS / (probe.module + ".md")).read_text(encoding="utf-8")
    blocks = re.findall(r"^`{3}(python|c)\n(.*?)^`{3}$", text, re.M | re.S)
    if len(blocks) != 1:
        raise ValueError(f"{probe.module} 需重新定位参考实现")
    language, source = blocks[0]
    definitions, hit, _ = source.partition("\n" + probe.driver_start)
    if not hit or definitions.count(probe.before) != 1 or probe.expected == probe.faulty:
        raise ValueError(f"{probe.module} 需检查入口、变体位置或预期")
    variant = definitions.replace(probe.before, probe.after, 1)
    return language, [s + "\n" + probe.driver + "\n" for s in (definitions, variant)]


def trial(language, code):
    with TemporaryDirectory() as temp:
        directory = Path(temp)
        file = directory / ("probe.c" if language == "c" else "probe.py")
        file.write_text(code, encoding="utf-8")
        exe = directory / "probe"
        commands = ([[sys.executable, "-I", "-X", "utf8", file]] if language == "python"
                    else [["cc", "-std=c11", "-Wall", "-Wextra", file, "-o", exe], [exe]])
        for command in commands:
            result = subprocess.run(command, cwd=directory, timeout=30, stdin=subprocess.DEVNULL,
                                    capture_output=True)
            if result.returncode:
                raise RuntimeError(f"{command[0]} 退出码 {result.returncode}\n" +
                                   result.stderr.decode("utf-8", errors="backslashreplace"))
        return result.stdout.decode("utf-8").rstrip("\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", action="store_true", help="在临时目录运行经审阅的可信代码和单处变体")
    args = parser.parse_args()
    for probe in PROBES:
        language, programs = prepare(probe)
        if not args.run:
            continue
        for label, code, expected in zip(("参考", "变体"), programs,
                                         (probe.expected, probe.faulty), strict=True):
            try:
                observed = trial(language, code)
            except (RuntimeError, OSError, subprocess.TimeoutExpired) as error:
                raise SystemExit(f"{probe.module} {label}运行异常 {error}") from error
            if observed != expected:
                raise SystemExit(f"{probe.module} {label}预期 {expected!r}，实际 {observed!r}")
        print("PASS", probe.module, repr(probe.expected), "变体", repr(probe.faulty))
    print(len(PROBES), "项参考与变体实测通过" if args.run else "项仅核对入口和变体位置，未执行")


if __name__ == "__main__":
    main()
