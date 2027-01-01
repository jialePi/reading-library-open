"""G3 图与动态规划自测。会执行指定的 Python 文件，只检查自己信任的代码。"""

import argparse
from itertools import combinations
from pathlib import Path
import re
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory

TOOLS = Path(__file__).resolve().parent


def cases():
    # 编号严格递增，选好中间点集合就唯一确定访问顺序。
    yield [[]], (0, 1)
    for n in range(2, 6):
        edges = list(combinations(range(n), 2))
        for mask in range(1 << len(edges)):
            graph = [[] for _ in range(n)]
            for bit, (u, v) in enumerate(edges):
                if mask & (1 << bit):
                    graph[u].append(v)
            for k in range(n - 1):
                count = 0
                for middle in combinations(range(1, n - 1), k):
                    path = (0, *middle, n - 1)
                    if all(v in graph[u] for u, v in zip(path, path[1:])):
                        count += 1
                if count:
                    yield graph, (k + 1, count)
                    break
            else:
                yield graph, (-1, 0)
    # 邻居次序无关。下例分叉、会合、再分叉，共四条最短路线。
    yield [[2, 1], [3], [3], [5, 4], [6], [6], []], (4, 4)


def grade(path):
    # -I 不自动加入脚本目录。复用前四周的类型检查和原输入检查。
    sys.path.insert(0, str(TOOLS))
    from check_practice import check

    try:
        functions = runpy.run_path(str(path))
        for name in ("brute_routes", "shortest_routes"):
            for count, (graph, expected) in enumerate(cases(), 1):
                check(functions, name, (graph,), expected)
            print(f"PASS {name} 通过 {count} 组图。")
    except EOFError:
        raise SystemExit("请直接使用参数 graph，移除 input()。")
    except SystemExit as error:
        if error.code in (None, 0):
            raise SystemExit("练习提前退出，请用 return 返回结果。")
        raise
    print("请另核对复杂度、推理、个人测试与复算说明。")


def run(path, *, capture=False):
    command = [sys.executable, "-I", "-X", "utf8", "-B", __file__, "--worker", str(path)]
    try:
        return subprocess.run(command, stdin=subprocess.DEVNULL, capture_output=capture,
                              encoding="utf-8", timeout=5)
    except subprocess.TimeoutExpired:
        raise SystemExit("自测超时，请检查循环和路径枚举的退出条件。")


def self_test():
    text = (TOOLS.parent / "answers" / "G3.md").read_text(encoding="utf-8")
    blocks = re.findall(r"^```python\n(.*?)^```", text, re.MULTILINE | re.DOTALL)
    if len(blocks) != 1:
        raise SystemExit("G3 答案页应有一个可独立运行的 Python 代码块。")
    with TemporaryDirectory() as folder:
        path = Path(folder) / "g3.py"
        path.write_text(blocks[0], encoding="utf-8")
        result = run(path, capture=True)
        if result.returncode or "PASS shortest_routes" not in result.stdout:
            raise SystemExit(f"参考实现未通过。{result.stdout}{result.stderr}")
        errors = [
            ("brute_routes", "return 0, 0"),
            ("shortest_routes", "d, c = brute_routes(graph)\n    return d, min(c, 1)"),
            ("shortest_routes", "graph.clear()\n    return 0, 1"),
        ]
        for name, body in errors:
            source = blocks[0] + f"\ndef {name}(graph):\n    {body}\n"
            path.write_text(source, encoding="utf-8")
            result = run(path, capture=True)
            if result.returncode == 0 or name not in result.stderr:
                raise SystemExit(f"{name} 的错例未按预期被识别。{result.stdout}{result.stderr}")
    print(f"PASS G3 参考实现通过，识别 {len(errors)} 个错例。")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("practice", nargs="?", type=Path, help="作答文件，例如 g3.py")
    group.add_argument("--self-test", action="store_true", help="核对参考实现和错例")
    parser.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.self_test:
        self_test()
    elif not args.practice.is_file():
        parser.error(f"找不到 {args.practice}，请检查文件名和当前目录。")
    elif args.worker:
        grade(args.practice)
    else:
        return run(args.practice).returncode


if __name__ == "__main__":
    sys.exit(main())
