"""Check the eight remediation routes against the catalog, traces and worked exercises."""
import csv
from fractions import Fraction
from itertools import combinations_with_replacement, permutations
import json
import re
import subprocess
from urllib.parse import unquote

from check_algorithm_lessons import example
from project_checks import KB, need

BOOKS = {
    "window": (36, "Competitive Programmer", "Two pointers"),
    "list": (24, "Data Structures and Algorithms in Python", "Singly Linked Lists"),
    "tree": (24, "Data Structures and Algorithms in Python", "二叉树"),
    "graph": (18, "Introduction to Algorithms, 4th Edition", "Breadth-first search"),
    "dp": (36, "Competitive Programmer", "Coin problem"),
    "os": (129, "Operating Systems: Three Easy Pieces", "Scheduling: Introduction"),
    "net": (145, "Computer Networking: A Top-Down Approach, 8th Edition", "Sequence Numbers"),
    "db": (162, "Designing Data-Intensive Applications", "Write Skew"),
}
LESSONS = KB / "知识体系补全"
PAGE = "从错例补读.md"


def include(section, *pieces):
    compact = re.sub(r"[\s`]+", "", section)
    for piece in pieces:
        need(re.sub(r"[\s`]+", "", piece) in compact, f"核对 {section[:28].strip()} 的 {piece}")


def sections(path):
    text = path.read_text(encoding="utf-8")
    intro, *parts = re.split(r'^<a id="(\w+)"></a>$', text, flags=re.M)
    need(parts[::2] == list(BOOKS), f"{path.name} 八个主题锚点缺失、重复或错序")
    return intro, dict(zip(parts[::2], parts[1::2]))


def navigation():
    intro, tasks = sections(LESSONS / PAGE)
    back, answers = sections(KB / "answers" / PAGE)
    include(back, f"](../知识体系补全/{PAGE})")
    with (KB.parent / "catalog.csv").open(encoding="utf-8") as stream:
        catalog = {int(row["id"]): row for row in csv.DictReader(stream)}
    for key, (number, title, heading) in BOOKS.items():
        task = tasks[key]
        include(intro, f"](#{key})")
        include(task, "**先修**", "**卡点**", "**补读**", heading, "**迁移**",
                f"](../answers/{PAGE}#{key})")
        include(answers[key], f"](../知识体系补全/{PAGE}#{key})")
        links = re.findall(r"\[书单 #(\d+)\]\(([^)]+)\)", task)
        need(len(links) == 1 and int(links[0][0]) == number, f"{key} 补读书号")
        page = (LESSONS / unquote(links[0][1])).resolve()
        book = catalog[number]
        need(page.is_file() and page == (KB / book["path"]).resolve()
             and title in book["title_plain"], f"{key} 书目与原始文件不匹配")
        algorithm = key not in ("os", "net", "db")
        route = f"{'算法推演' if algorithm else '系统推演'}/{key}.md"
        include(task, f"]({route}{'#practice' if algorithm else ''})")
        lesson = (LESSONS / route).read_text(encoding="utf-8")
        include(lesson, '<a id="practice"></a>', f"](../{PAGE}#{key})")
    return tasks, answers


def traces():
    # These are exactly the inputs a reader can enter. The negative window is paper-only.
    cases = {
        "window": [["2,2,5,1", "5"]],
        "list": [["4,4,7"]],
        "tree": [["8,null,1,3,6,null,4"], ["8,null,1,3,null,null,4"]],
        "graph": [["5", "0-1,0-2,1-3,2-3,3-4" + extra, "0", "4"] for extra in ("", ",1-4")],
        "dp": [["1,4,6", "8"], ["4,6", "7"]],
        "os": [["5,1,3", q] for q in ("2", "5")],
        "net": [["40", "42+3,40+1,41+2,43+3"]],
        "db": [["BAAB", policy] for policy in ("snapshot", "guard")],
    }
    script = """
      require('./web/algorithm-models.js');
      require('./web/systems.js');
      const models = [...algorithmModels,...systemStudio.models];
      const result = JSON.parse(require("fs").readFileSync(0,"utf8"));
      for (const [key,cases] of Object.entries(result)) {
        const model = models.find(m=>m.id===key);
        result[key] = cases.map(args=>model.run(args));
      }
      console.log(JSON.stringify(result));
    """
    return json.loads(subprocess.check_output(
        ["node", "-e", script], cwd=KB.parent, input=json.dumps(cases), encoding="utf-8", timeout=10))


def window(task, answer, runs):
    include(task, "[2,2,5,1]", "目标5", "[1,-1,5]")
    include(answer, "(9,0,3) → (7,1,2) → (5,2,1)", "[2,3)", "和为4", "和又回升到5")
    values = [2, 2, 5, 1]
    expected = [(sum(values[i:3]), i, 3-i) for i in range(3)]
    visits = [s["vars"] for s in runs[0]["steps"] if s["line"] == 7]
    need([(v["total"], v["left"], v["right"]-v["left"]+1) for v in visits]
         == expected == [(9, 0, 3), (7, 1, 2), (5, 2, 1)], "连续三次收缩")
    solve = example(KB / "answers/算法推演/window.md", (4, 6))["shortest_span"]
    need(solve(values, 5) == (2, 3) and runs[0]["result"] == 1, "最短半开区间")
    need([sum([1, -1, 5][i:]) for i in range(3)] == [5, 4, 5], "含负数时提前停止的反例")


def linked(task, answer, runs):
    include(task, "A(4) → B(4) → C(7)", "D(9)", "反转前三个")
    include(answer, "C → B → A → D", "prev.next = D", "B、A从新头不可达")
    ns = example(KB / "answers/算法推演/list.md", "PASS")
    a, b, c, d = [ns["Node"](v) for v in (4, 4, 7, 9)]
    a.next, b.next, c.next = b, c, d
    head = ns["reverse_prefix"](a, 3)
    need((head, c.next, b.next, a.next, d.next) == (c, b, a, d, None), "按身份核验原地重连")
    # Reverse the prefix alone in the trace, then splice D after its original head.
    final = runs[0]["steps"][-1]["view"]
    need(final["prev"] == 2 and final["next"] == [None, 0, 1], "反转段首尾接错")
    head.next = d
    need(head.next.next is None and head.next not in (a, b), "错误连接应漏掉两节点")


def tree(task, answer, runs):
    include(task, "[8,null,1,3,6,null,4]", "删去6")
    include(answer, "8 → 1 → 6", "8 → 1 → 3 → 4", "从3变4", "空左子树", "空右子树")
    ns = example(KB / "answers/算法推演/tree.md", 2)
    make = ns["Node"]
    for removed, run in enumerate(runs):
        nodes = run["steps"][-1]["view"]["nodes"]
        stack, paths = [(0, [])], []
        while stack:
            index, prefix = stack.pop()
            row = nodes[index]
            path = prefix + [row["value"]]
            if row["left"] is row["right"] is None:
                paths.append(path)
            for child in (row["left"], row["right"]):
                if child is not None:
                    stack.append((child, path))
        expected = [[8, 1, 6], [8, 1, 3, 4]][removed:]
        need(paths == expected and run["result"] == 4, "最大深度与叶子路径")
        root = make(8, None, make(1, make(3, None, make(4)), None if removed else make(6)))
        need(ns["min_depth"](root) == min(map(len, paths)) == 3 + removed, "缺少孩子时的最近叶子")


def graph(task, answer, runs):
    include(task, "0-1,0-2,1-3,2-3", "3-4", "1-4")
    include(answer, "点3是(2,2)", "点4是(3,2)", "到4变成(2,1)", "漏掉经2的同长路线")
    solve = example(KB / "answers/算法推演/graph.md", (3, 3))["route_count"]
    for extra, run in enumerate(runs):
        adj = [[] for _ in range(5)]
        for u, v in run["steps"][-1]["view"]["edges"]:
            adj[u].append(v)
            adj[v].append(u)
        for goal in (3, 4):
            paths = []
            for n in range(4):
                for middle in permutations(set(range(1, 5)) - {goal}, n):
                    path = [0, *middle, goal]
                    if all(v in adj[u] for u, v in zip(path, path[1:])):
                        paths.append(path)
                if paths:
                    break
            expected = (2, 2) if goal == 3 else (2, 1) if extra else (3, 2)
            need(solve(adj, 0, goal) == (len(paths[0])-1, len(paths)) == expected, "最短路线计数")
            if goal == 4:
                need(run["result"] in paths, "推演路径必须在最短解中")


def change(task, answer, runs):
    include(task, "[1,4,6]", "凑8", "金额改为7")
    include(answer, "6+1+1", "4+4", "8 → 4 → 0", "基础题返回-1", "独立题返回None", "空方案[]")
    solve = example(KB / "answers/算法推演/dp.md", [2, 4])["coin_plan"]
    for i, (coins, amount) in enumerate([([1, 4, 6], 8), ([4, 6], 7)]):
        best = next((list(p) for n in range(1, amount+1) for p in combinations_with_replacement(coins, n)
                     if sum(p) == amount), None)
        need(solve(coins, amount) == best == ([4, 4], None)[i], "最优方案或无解标记")
        need(runs[i]["result"] == (len(best) if best else -1), "最少枚数")
    need(solve([4, 6], 0) == [], "零元为空方案")


def schedule(task, answer, runs):
    include(task, "5,1,3", "2和5ms时间片")
    include(answer, "平均响应从11/3降到5/3ms", "平均周转两次都是20/3ms", "无法外推")
    for q, run, tape, first_sum in zip((2, 5), runs, ("AABCCAACA", "AAAAABCCC"), (5, 11)):
        # Construct whole rounds independently of the queue.
        jobs = dict(A=5, B=1, C=3)
        expected = "".join(job * min(q, size - start) for start in range(0, 5, q)
                           for job, size in jobs.items() if size > start)
        actual = "".join(s["job"] * (s["end"]-s["start"]) for s in run["frames"][-1]["tape"])
        first = [expected.index(job) for job in jobs]
        finish = [expected.rindex(job) + 1 for job in jobs]
        include(answer, tape, str(tuple(first)), str(tuple(finish)))
        need(actual == expected == tape and run["result"] == {"first": first, "finish": finish},
             f"时间片 {q} 的轨迹和各任务时刻")
        need(Fraction(sum(first), 3) == Fraction(first_sum, 3) and sum(finish) == 20, "响应与周转均值")


def network(task, answer, runs):
    include(task, "起始序号40", "42+3,40+1,41+2,43+3")
    include(answer, "40,41,45,46", "3,3,0,0", "43、44重复", "只有45是新字节")
    missing = set(range(40, 47))
    for frame, start, size, ack, pending in zip(runs[0]["frames"][1:], [42, 40, 41, 43], [3, 1, 2, 3],
                                                 [40, 41, 45, 46], [3, 3, 0, 0], strict=True):
        new = missing.intersection(range(start, start+size))
        missing -= new
        need(min(missing) == frame["ack"] == ack, "首个缺口")
        need(47 - len(missing) - ack == frame["pending"] == pending, "乱序缓存")
    need(new == {45}, "末段新增字节")


def database(task, answer, runs):
    include(task, "BAAB", "提交时原子重检")
    include(answer, "A先提交离岗", "剩0人", "B留岗", "B重检、A重检、A写、B写", "重试整个决策")
    for guarded, run in enumerate(runs):
        need([f["active"] for f in run["frames"][1:]] == list("BAAB"), "读写顺序")
        on = set("AB")
        for actor in "AB":
            if not guarded or on - {actor}:
                on.remove(actor)
        need(run["result"] == sorted(on) == ([], ["B"])[guarded], "值班人数违反约束")
    on = set("AB")
    checked = {actor: bool(on - {actor}) for actor in "BA"}
    for actor in "AB":
        if checked[actor]:
            on.remove(actor)
    need(not on, "复查与提交分离时仍会失效")


def main():
    tasks, answers = navigation()
    runs = traces()
    for key, check in zip(BOOKS, (window, linked, tree, graph, change, schedule, network, database), strict=True):
        check(tasks[key], answers[key], runs[key])
    print("PASS 八道错例补读、原书编号、题解互链、独立计算及推演对照")


if __name__ == "__main__":
    main()
