"""Run the trusted examples and compare independent exercises to small oracles."""
from contextlib import redirect_stdout
from io import StringIO
from itertools import combinations, permutations, product
import json
import re
import subprocess
from urllib.parse import unquote

from project_checks import KB, need


def example(path, expected, model_code=None):
    page = path.read_text(encoding="utf-8")
    for href in re.findall(r"\]\(([^)]+)\)", page):
        # A fragment-only link targets this file. verify_library.py checks the heading ID.
        name = unquote(href.split("#")[0])
        target = (path.parent / name).resolve() if name else path
        need(target.is_relative_to(KB) and target.is_file(), f"{path} 断链 {href}")
    code, = re.findall(r"^```python\n(.*?)^```", page, re.M | re.S)
    if model_code:
        need(model_code in code, f"{path} 和推演代码不一致")
        exercise = page.split('<a id="practice"></a>')[-1]
        need(exercise != page and "## 独立题" in exercise and "通过标准" in exercise
             and f"](../../answers/算法推演/{path.name})" in exercise, f"{path} 缺少独立题或参考解")
    else:
        need(f"](../../知识体系补全/算法推演/{path.name}#practice)" in page, f"{path} 回题链接")
    namespace = {}
    with redirect_stdout(StringIO()) as output:
        exec(compile(code, str(path), "exec"), namespace)
    need(output.getvalue().splitlines() == [str(expected)], f"{path} 应输出 {expected}")
    return namespace


def check_window(ns):
    for n in range(6):
        for values in product((1, 2, 3), repeat=n):
            for target in range(1, 10):
                # Enumerate by length, then start, independently of the moving pointers.
                expected = next(((i, i + size) for size in range(1, n + 1)
                                 for i in range(n - size + 1)
                                 if sum(values[i:i + size]) >= target), None)
                a = list(values)
                actual = ns["shortest_span"](a, target)
                need(actual == expected and tuple(a) == values, f"窗口 {values} {target}")


def check_list(ns):
    for n in range(9):
        for k in range(11):
            nodes = [ns["Node"](i % 2) for i in range(n)]
            for a, b in zip(nodes, nodes[1:]):
                a.next = b
            head = ns["reverse_prefix"](nodes[0] if n else None, k)
            for expected in nodes[:k][::-1] + nodes[k:]:
                need(head is expected, f"链表节点顺序 {n} {k}")
                head = head.next
            need(head is None and [p.value for p in nodes] == [i % 2 for i in range(n)],
                 f"链尾或节点值 {n} {k}")


def check_tree(ns):
    # Four levels, including all the missing-child combinations.
    shapes = [None]
    for _ in range(4):
        shapes = [None, *product(shapes, repeat=2)]

    def build(shape):
        return None if shape is None else ns["Node"](0, build(shape[0]), build(shape[1]))

    for shape in shapes:
        root = build(shape)
        level, depth = [root] if root else [], 0
        while level:
            depth += 1
            if any(p.left is None and p.right is None for p in level):
                break
            level = [child for p in level for child in (p.left, p.right) if child is not None]
        need(ns["min_depth"](root) == depth, f"最近叶子 {shape}")


def check_graph(ns):
    # A shortest path cannot repeat a vertex. Enumerate its possible middle vertices.
    for n in range(1, 5):
        vertices = range(n)
        edges = list(combinations(vertices, 2))
        for bits in product((0, 1), repeat=len(edges)):
            graph = [[] for _ in vertices]
            for (u, v), present in zip(edges, bits):
                if present:
                    graph[u].append(v)
                    graph[v].append(u)
            for start, goal in product(vertices, repeat=2):
                expected = (0, 1) if start == goal else (-1, 0)
                if start != goal:
                    middle = set(vertices) - {start, goal}
                    for k in range(len(middle) + 1):
                        count = sum(all(b in graph[a] for a, b in zip((start, *p), (*p, goal)))
                                    for p in permutations(middle, k))
                        if count:
                            expected = k + 1, count
                            break
                need(ns["route_count"](graph, start, goal) == expected,
                     f"路线计数 {graph} {start} {goal}")


def check_dp(ns):
    for k in range(6):
        for coins in combinations(range(1, 6), k):
            # Each layer contains all sums reachable with exactly that many coins.
            sums = {0}
            minimum = {0: 0}
            for count in range(1, 16):
                sums = {s + c for s in sums for c in coins if s + c <= 15}
                for s in sums:
                    minimum.setdefault(s, count)
            for amount in range(16):
                plan = ns["coin_plan"](list(coins), amount)
                if amount not in minimum:
                    need(plan is None, f"不可达 {coins} {amount}")
                else:
                    need(isinstance(plan, list) and len(plan) == minimum[amount]
                         and sum(plan) == amount and all(c in coins for c in plan),
                         f"最少硬币 {coins} {amount}")


def check_prefix(ns):
    for n in range(5):
        spans = [(l, r) for l in range(n + 1) for r in range(l, n + 1)]
        for a in product((-2, 0, 3), repeat=n):
            need(ns["batch_sums"](a, spans) == [sum(a[l:r]) for l, r in spans], f"区间和 {a}")
    for invalid in ((-1, 1), (2, 1), (0, 3)):
        try:
            ns["batch_sums"]([1, 2], [invalid])
        except ValueError:
            continue
        raise AssertionError(invalid)


def check_stack(ns):
    for n in range(6):
        for a in product((-1, 0, 2), repeat=n):
            expected = [next((j for j in range(i+1, n) if a[j] < x), -1) for i, x in enumerate(a)]
            need(ns["next_lower"](a) == expected, f"右边第一个更小的位置 {a}")


def check_backtrack(ns):
    for n in range(6):
        for k in range(n + 2):
            a = list(range(n))
            result = ns["choose_k"](a, k)
            need(a == list(range(n)) and result == list(map(list, combinations(a, k))), f"选卡 {n} {k}")
            need(len(set(map(id, result))) == len(result), "不能共享结果列表")


def check_frames():
    # Build a small batch in Node, then reconstruct the expected state independently.
    script = """
      require('./web/algorithm-models.js');
      const traces = JSON.parse(require("fs").readFileSync(0, "utf8")).map(([id, args]) => {
        const m = globalThis.algorithmModels.find(m => m.id === id);
        return m.run(args);
      });
      console.log(JSON.stringify(traces));
    """
    cases = []
    for a in ([], [0], [-2, 3, -5], [4, 2, 2, 1, 5], [2, 3, 1, 2, 4, 3]):
        raw = ",".join(map(str, a))
        for l in range(len(a)+1):
            for r in range(l, len(a)+1):
                cases.append(("prefix", [raw, str(l), str(r)]))
        cases.append(("stack", [raw]))
    for a in ([], [1], [1, 2, 3], [-2, 3, 0, 5, 4]):
        cases.append(("backtrack", [",".join(map(str, a))]))
    traces = json.loads(subprocess.check_output(
        ["node", "-e", script], input=json.dumps(cases), cwd=KB.parent, encoding="utf-8", timeout=15))
    for (key, raw), trace in zip(cases, traces, strict=True):
        a = [int(v) for v in raw[0].split(",") if v]
        frames = trace["steps"]
        if key == "prefix":
            l, r = map(int, raw[1:])
            for i, step in enumerate(frames):
                v = step["view"]
                need((v["left"], v["right"]) == (l, r) and
                     v["p"] == [sum(a[:j]) for j in range(min(i, len(a)) + 1)], f"前缀表 {raw} {i}")
            need(trace["result"] == sum(a[l:r]), f"前缀差 {raw}")
        elif key == "stack":
            # Quadratic rightward search gives the first day each entry can pop.
            end = [next((j for j in range(i+1, len(a)) if a[j] > x), None) for i, x in enumerate(a)]
            need(trace["result"] == [(j-i if j is not None else 0) for i, j in enumerate(end)], str(a))
            for i in range(len(a)):
                steps = [s["view"] for s in frames if s["view"]["i"] == i]
                waiting = [j for j in range(i) if end[j] is None or end[j] >= i]
                popped = [j for j in reversed(waiting) if end[j] == i]
                need(len(steps) == len(popped)+2, f"入栈和逐次出栈 {a} {i}")
                for k, view in enumerate(steps):
                    left = [j for j in waiting if j not in popped[:k]]
                    if k == len(steps)-1:
                        left.append(i)
                    need(view["stack"] == left, f"待解下标 {a} {i} {k}")
                    need(view["ans"] == [j-t if j is not None and t not in left and t < i else 0
                                         for t, j in enumerate(end)], f"距离 {a} {i} {k}")
        else:
            # Lexicographic index tuples give DFS discovery order without recursion.
            order = sorted(x for n in range(len(a)+1) for x in combinations(range(len(a)), n))
            expected = [[a[i] for i in ids] for ids in order]
            need(trace["result"] == expected, f"子集 {a}")
            copies = []
            path = []
            for step in frames:
                view = step["view"]
                if step["line"] == 6:
                    path.append(expected[len(copies)][-1])
                elif step["line"] == 8:
                    path.pop()
                elif step["line"] == 4:
                    copies.append(path.copy())
                need(view["path"] == path and view["last"] == (copies[-1] if copies else None),
                     f"路径恢复 {a} {step}")
            need(copies == expected and not path, f"复制与撤销 {a}")
    print(f"PASS {len(cases)} 组中间状态与独立计算结果")


def main():
    # Keep lesson code and sample output synchronized with the reader's first preset.
    script = """
      require('./web/algorithm-models.js');
      const data = globalThis.algorithmModels.map(m =>
        [m.id, m.code.join("\\n"), m.run(m.presets[0].values).result]);
      console.log(JSON.stringify(data));
    """
    models = json.loads(subprocess.check_output(
        ["node", "-e", script], cwd=KB.parent, encoding="utf-8", timeout=10))
    checks = {"window": (check_window, (4, 6)), "list": (check_list, "PASS"),
              "tree": (check_tree, 2), "graph": (check_graph, (3, 3)), "dp": (check_dp, [2, 4]),
              "prefix": (check_prefix, [-7, 0, -4]), "stack": (check_stack, [2, 2, 4, 4, -1]),
              "backtrack": (check_backtrack, [[1, 2], [1, 3], [2, 3]])}
    check_frames()
    need([row[0] for row in models] == list(checks), "核对推演主题及配套独立题")
    for key, code, expected in models:
        check, output = checks[key]
        name = f"算法推演/{key}.md"
        example(KB / "知识体系补全" / name, expected, code)
        check(example(KB / "answers" / name, output))
        print("PASS", key, "讲义、默认推演、独立题和参考解")


if __name__ == "__main__":
    main()
