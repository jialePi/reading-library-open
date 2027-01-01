"""三关合练。默认自检参考作答，也可执行自己信任的 Python 作答。"""

import argparse
from contextlib import redirect_stderr, redirect_stdout
from copy import deepcopy
from io import StringIO
from itertools import permutations, product
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory


CHECKER = Path(__file__).resolve()
REFERENCE = CHECKER.parents[1] / "examples" / "gates_lab.py"
HEADER = "src\tdst\tstate\n"
STATIONS = "ABCDEF"
FILES = ("map.tsv", "route.txt")


def require(ok, reason):
    if not ok:
        raise SystemExit(reason)


def test_call(label, function, *args, error=None):
    """检查首次错误位置、无输出和未改动输入。"""
    before = deepcopy(args)
    output = StringIO()
    caught = None
    result = None
    try:
        with redirect_stdout(output), redirect_stderr(output):
            result = function(*args)
    except ValueError as exc:
        caught = str(exc)
    except SystemExit:
        raise SystemExit(f"{label} 请返回结果，不要提前结束整个检查器。") from None
    except Exception as exc:
        raise SystemExit(f"{label} 出现意外的 {type(exc).__name__}，{exc}") from None
    require(output.getvalue() == "", f"{label} 函数应返回结果或抛错，请移除调试输出。")
    require(caught == error, f"{label} 应报错 {error!r}，实际报错 {caught!r}。None 表示没有异常。")
    require(before == args, f"{label} 不应修改传入的容器。")
    return result


def check_parser(read_map):
    # 与正向更新集合的实现不同，逐对查找该方向的最后一条指令。
    rows = [("D", "A", "open"), ("A", "C", "open"), ("B", "B", "open"),
            ("A", "B", "open"), ("D", "A", "closed"), ("D", "A", "closed"),
            ("A", "B", "open"), ("C", "A", "closed"), ("D", "A", "open")]
    path = Path("练习 地图.tsv")
    for count in range(len(rows) + 1):
        selected = rows[:count]
        body = "\n".join(" \t ".join(row) for row in selected)
        text = HEADER + body + ("\n" if body and count % 2 else "")
        if count % 3 == 0:
            text = text.replace("\n", "\r\n")
        raw = text.encode()
        path.write_bytes(raw)
        expected = {u: [] for u in STATIONS}
        for u, v in product(STATIONS, repeat=2):
            last = next((s for a, b, s in reversed(selected) if (a, b) == (u, v)), None)
            if last == "open":
                expected[u].append(v)
        result = test_call(f"G1 前 {count} 条记录", read_map, path)
        require(path.read_bytes() == raw, "G1 不应改写输入文件。")
        require(result == expected, f"G1 输入 {text!r} 应得到 {expected}，实际为 {result!r}。")
        require(len({id(value) for value in result.values()}) == len(STATIONS),
                "G1 各站要有自己的列表。试检查两个孤立站点是否共用同一个空列表。")

    valid = HEADER + "A\tF\topen\n"
    invalid = [("", 1), ("src\tdst\tstate \n", 1), (HEADER + "\n", 2),
               (valid + "A\tB\tclosed\t\n", 3), (valid + "A\tB\t\n", 3),
               (valid + "A B open\n", 3), (valid + "A\tBC\topen", 3),
               (valid + "\tB\topen", 3), (valid + "Z\tA\topen", 3),
               (valid + "A\tB\tOPEN\nC\tE\twrong", 3)]
    for text, line in invalid:
        path.write_bytes(text.encode())
        test_call(f"G1 输入 {text!r}", read_map, path, error=f"line {line}")
        require(path.read_bytes() == text.encode(), "G1 错误输入也应保留原样。")
    print(f"PASS G1 · {len(rows)+1} 份有效文件，{len(invalid)} 份错误文件。")


def check_plan(stage_plan):
    # 各行依次给出 HEAD、暂存区、工作区、目标、期望动作。交叉配对检验整批停止。
    cases = [
        ("A", "A", "A", "A", "KEEP"),
        ("A", "B", "B", "B", "KEEP"),
        ("A", "B", "C", "B", "KEEP"),
        ("A", "B", "A", "A", "UNSTAGE"),
        ("A", "B", "C", "A", "UNSTAGE"),
        ("A", "B", "C", "C", "ADD"),
        ("A", "B", "C", "D", None),
        ("A\n", "A", "A \n", "A\n", "UNSTAGE"),
    ]
    for left, right in product(cases, repeat=2):
        versions = [dict(zip(FILES, pair)) for pair in zip(left, right)]
        expected = None if None in versions[4].values() else versions[4]
        got = test_call("G2 stage_plan", stage_plan, *versions[:4])
        require(got == expected, f"G2 三份快照和目标依次为 {versions[:4]!r}。"
                                 f"预期 {expected!r}，实际 {got!r}。")
    print(f"PASS G2 · {len(cases)**2} 种两文件组合。")


def paths_by_enumeration(graph, start, finish):
    """小图对照。按中间站个数从少到多，同长度按整条路线的字母顺序枚举。"""
    if start == finish:
        return [start]
    middle = sorted(set(graph) - {start, finish})
    for length in range(len(middle) + 1):
        for sequence in permutations(middle, length):
            path = [start, *sequence, finish]
            if all(b in graph[a] for a, b in zip(path, path[1:])):
                return path
    return []


def check_route(shortest):
    def verify(graph, start, finish):
        expected = paths_by_enumeration(graph, start, finish)
        got = test_call(f"G3 {start} 到 {finish}", shortest, graph, start, finish)
        require(got == expected, f"G3 {graph} 从 {start} 到 {finish} "
                                 f"应为 {expected}，实际为 {got!r}。")

    small = "ABC"
    edges = list(permutations(small, 2))
    for mask in range(1 << len(edges)):
        graph = {s: [] for s in STATIONS}
        for bit, (a, b) in enumerate(edges):
            if mask & (1 << bit):
                graph[a].insert(0, b)
        for start, finish in product(small, repeat=2):
            verify(graph, start, finish)

    # 同长时首次分叉较小的路线可能拥有较大的倒数第二站。
    special = ["AD AB DC BE CF EF CA BB", "AF AB BC CD DF", "AC AB BF CF",
               "AE AD DC CB BA EF FE", "AF FF AA", "AB AE BC CF EF"]
    for edge_list in special:
        graph = {s: [] for s in STATIONS}
        for a, b in edge_list.split():
            graph[a].append(b)
        for start, finish in product(STATIONS, repeat=2):
            verify(graph, start, finish)
    count = (1 << len(edges)) * len(small)**2 + len(special) * len(STATIONS)**2
    print(f"PASS G3 · {count} 组图和起终点，对照不重复站点的路径枚举。")


def bundle(map_text, report):
    return {"map.tsv": map_text, "route.txt": report + "\n"}


def git_case(stage_plan, head, index, work, wanted, *, trace=False, audit=None):
    """在新仓库逐项取证，只执行固定命令和固定文件名。"""
    with TemporaryDirectory(prefix="gates-git-") as temp:
        folder = Path(temp)

        def git(*args):
            result = subprocess.run(["git", *args], cwd=folder, capture_output=True,
                                    stdin=subprocess.DEVNULL, timeout=8)
            if result.returncode:
                raise SystemExit(f"临时 Git 练习失败，{result.stderr.decode(errors='replace')[:500]}")
            return result.stdout.decode("utf-8")

        def write(files):
            for name in FILES:
                (folder / name).write_bytes(files[name].encode())

        def snapshots():
            return ({n: git("show", "HEAD:" + n) for n in FILES},
                    {n: git("show", ":" + n) for n in FILES},
                    {n: (folder / n).read_bytes().decode() for n in FILES})

        def show(title, triple):
            if trace:
                print(title, " → ".join(repr(pair["route.txt"]) for pair in triple))

        git("init", "-q", "--template=")
        git("config", "user.name", "Gates Lab")
        git("config", "user.email", "gates@example.invalid")
        git("config", "core.autocrlf", "false")
        write(head)
        git("add", "--", *FILES)
        git("commit", "-qm", "initial")
        write(index)
        git("add", "--", *FILES)
        write(work)
        observed = snapshots()
        require(observed == (head, index, work), "临时仓库初始快照与题目不一致。")
        show("提交前的 HEAD → 暂存区 → 工作区", observed)
        if audit:
            read_map, shortest = audit
            text = observed[2]["map.tsv"]
            path = folder / "map.tsv"
            graph = test_call("合练地图", read_map, path)
            path_list = test_call("合练路线", shortest, graph, "A", "F")
            correct = bundle(text, "".join(path_list) or "NONE")
            require(correct == wanted, "合练中未从最新版地图得到正确的路线，请分别复查 G1 和 G3。")
            wanted = correct
        plan = test_call("G2 实际暂存计划", stage_plan, *observed, wanted)
        require(isinstance(plan, dict) and set(plan) == set(FILES), "G2 实际练习应有两个文件的暂存计划。")
        for name in FILES:
            action = plan[name]
            if action == "ADD":
                git("add", "--", name)
            elif action == "UNSTAGE":
                git("restore", "--staged", "--", name)
            else:
                require(action == "KEEP", f"G2 未知动作 {action!r}")
        require(snapshots() == (head, wanted, work), "G2 执行计划后未保留正确的三份内容。")
        git("commit", "-qm", "approved")
        after = snapshots()
        require(after == (wanted, wanted, work), "G2 提交后应保留工作区草稿和已批准的提交内容。")
        show("普通提交后 HEAD → 暂存区 → 工作区", after)


def git_labs(stage_plan):
    demo = HEADER + "A\tD\topen\nA\tB\topen\nD\tF\topen\nB\tF\topen\nB\tA\topen\n"
    approved = bundle(demo, "ABF")
    git_case(stage_plan, bundle(demo, "ADF"), approved, bundle(demo, "draft"), approved,
             trace=True)
    old = HEADER + "A\tC\topen\nC\tF\topen\n"
    closed = old + "C\tF\tclosed\n"
    newest = closed + "A\tB\topen\nB\tF\topen\n"
    git_case(stage_plan, bundle(old, "ABF"), bundle(closed, "NONE"), bundle(newest, "ACF"),
             bundle(old, "ACF"))
    print("PASS G2 · 两次真实临时提交，核对三份文件，未访问远端。")


def end_to_end(read_map, stage_plan, shortest):
    old = (HEADER + "A\tD\topen\nA\tF\topen\nD\tC\topen\nC\tF\topen\n"
           "A\tB\topen\nB\tE\topen\nE\tF\topen\nC\tA\topen\n")
    staged = old + "A\tD\topen\n"
    latest = staged + "A\tF\tclosed\n"
    git_case(stage_plan, bundle(old, "AF"), bundle(staged, "ABEF"), bundle(latest, "ADCF"),
             bundle(latest, "ABEF"), audit=(read_map, shortest))
    print("PASS 合练 · 用工作区地图重算路线，再核对新提交里的两份内容。")


def grade(path, gate):
    try:
        answers = runpy.run_path(str(path))
    except SystemExit:
        raise SystemExit("请在文件中定义函数，用 return 交回结果，移除文件顶层的退出语句。") from None
    for number, name, test in [(1, "read_map", check_parser), (2, "stage_plan", check_plan),
                               (3, "shortest", check_route)]:
        if gate in (None, number):
            require(callable(answers.get(name)), f"第 {number} 关找不到函数 {name}。")
            test(answers[name])
            if number == 2:
                git_labs(answers[name])
    if gate is None:
        end_to_end(answers["read_map"], answers["stage_plan"], answers["shortest"])
    print("请另交逐行推演、反例和修复证据。有限样例不能证明所有输入都正确。")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("answer", nargs="?", type=Path, default=REFERENCE,
                        help="自己的作答文件，省略时只检验随库示例")
    parser.add_argument("--gate", type=int, choices=(1, 2, 3), help="只核对指定一关")
    args = parser.parse_args()
    path = args.answer.resolve()
    require(path.is_file(), f"找不到文件 {path}")
    if args.gate in (None, 2):
        require(shutil.which("git"), "G2 需要 Git 2.23 或以上版本。可分别用 --gate 1、--gate 3 练其他两关。")
    print("正在核对", "随库示例" if path == REFERENCE else "自己的作答", flush=True)
    with TemporaryDirectory(prefix="gates-check-") as temp:
        # 丢弃继承的 Git 路径、用户配置和 Shell 启动项，所有文件练习都在临时目录内。
        env = {"PATH": os.environ["PATH"], "HOME": temp, "LC_ALL": "C",
               "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull,
               "GIT_TERMINAL_PROMPT": "0", "TMPDIR": temp}
        command = [sys.executable, "-I", "-X", "utf8", "-B", "-c",
                   "import runpy, sys; runpy.run_path(sys.argv[1])['grade']("
                   "sys.argv[2], int(sys.argv[3]) or None)", str(CHECKER), str(path), str(args.gate or 0)]
        try:
            result = subprocess.run(command, cwd=temp, env=env, stdin=subprocess.DEVNULL, timeout=30)
        except subprocess.TimeoutExpired:
            raise SystemExit("超过 30 秒，请检查循环能否在有环的图上结束。") from None
        raise SystemExit(result.returncode)


if __name__ == "__main__":
    main()
