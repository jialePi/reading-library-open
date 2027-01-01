"""Compare every switch selection and every target to the parity argument."""
from collections import defaultdict
from itertools import combinations
import json
import shutil
import subprocess

from project_checks import KB, need


def subsets(items):
    for n in range(len(items) + 1):
        yield from combinations(items, n)


def check_lab(data, index):
    edges, price = data["edges"], data["prices"]
    groups = ["ABCD", "EF"] if index == 0 else ["ABCDEF"]
    solutions = defaultdict(list)
    for chosen in subsets(edges):
        active = "".join(p for p in "ABCDEF" if sum(p in e for e in chosen) % 2)
        solutions[active].append((sum(price[e] for e in chosen), chosen))
    for target, got, derivation in data["tests"]:
        expected = sorted(solutions[target])
        seen = sorted((item["cost"], tuple(item["chosen"])) for item in got)
        need(expected == seen and (not got or got[0]["cost"] == expected[0][0]), f"按钮集合或费用 {target}")
        even = all(len(set(group) & set(target)) % 2 == 0 for group in groups)
        need(len(seen) == (2 ** (len(edges) - 6 + len(groups)) if even else 0), "奇偶条件或方案数")
        need(len(derivation) == len(expected), "逐步构造不完整")
        for cost, buttons in expected:
            need(any(line.endswith(f"费用 {cost}。") and all(e in line for e in buttons)
                     for line in derivation), f"未能构造方案 {buttons}")
    need(len(data["tests"]) == 64, "目标枚举不完整")
    return solutions


def main():
    node = shutil.which("node")
    if not node:
        print("SKIP 未安装 Node.js，跳过点灯交互的独立对照。")
        return
    page = (KB / "examples" / "lights.html").read_text(encoding="utf-8")
    src, marker, _ = page.partition("<script>")[2].partition("const $ = id =>")
    need(marker and "function evaluate" in src, "未找到点灯模型")
    src += """
    const tests = Array.from({length:64}, (_, n) => [...names].filter((_,i) => (n>>i)&1).join(""));
    console.log(JSON.stringify(labs.map(lab => ({
      edges:lab.edges, prices,
      tests:tests.map(target => [target, solve(lab,target), reason(lab,target).filter(s=>s.startsWith("得到 "))])
    }))));
    """
    output = subprocess.check_output([node, "-e", src], text=True, timeout=20, encoding="utf-8")
    data = json.loads(output)
    need(len(data) == 3, "三个点灯实验")
    split, tree, cycle = [check_lab(lab, i) for i, lab in enumerate(data)]
    need(not split["AF"] and tree["BF"] == [(8, ("BC", "CD", "DE", "EF"))]
         and sorted(cycle["AC"]) == [(5, ("AB", "BC")), (8, ("AC",))], "默认案例")
    print("PASS 点灯实验三张图 × 64 种目标，逐一核对可行性、构造、方案数和最低费用")


if __name__ == "__main__":
    main()
