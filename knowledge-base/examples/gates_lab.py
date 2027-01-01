"""三关合练的参考作答。直接运行只演示小图，不接触 Git 仓库。"""

from collections import deque
from pathlib import Path
from tempfile import TemporaryDirectory


def read_map(path):
    """按物理行号检查，后到的记录只更新同一方向。"""
    outgoing = {station: set() for station in "ABCDEF"}
    with path.open(encoding="utf-8") as source:
        if source.readline().removesuffix("\n") != "src\tdst\tstate":
            raise ValueError("line 1")
        for line, raw in enumerate(source, 2):
            fields = raw.removesuffix("\n").split("\t")
            if len(fields) != 3:
                raise ValueError(f"line {line}")
            start, end, state = [field.strip(" ") for field in fields]
            if start not in outgoing or end not in outgoing:
                raise ValueError(f"line {line}")
            if state == "open":
                outgoing[start].add(end)
            elif state == "closed":
                outgoing[start].discard(end)
            else:
                raise ValueError(f"line {line}")
    return {station: sorted(neighbors) for station, neighbors in outgoing.items()}


def stage_plan(head, index, work, wanted):
    """只计划，不执行。若任一目标缺失，整份计划作废。"""
    plan = {}
    for name in ("map.tsv", "route.txt"):
        if wanted[name] == index[name]:
            plan[name] = "KEEP"
        elif wanted[name] == head[name]:
            plan[name] = "UNSTAGE"
        elif wanted[name] == work[name]:
            plan[name] = "ADD"
        else:
            return None
    return plan


def shortest(graph, start, finish):
    """按整条路线的字母顺序选取步数最少的路径，含起点和终点。"""
    parent = {start: None}
    queue = deque([start])
    while queue:
        here = queue.popleft()
        if here == finish:
            break
        for there in sorted(graph[here]):
            if there not in parent:
                parent[there] = here
                queue.append(there)

    if finish not in parent:
        return []
    path = []
    station = finish
    while station is not None:
        path.append(station)
        station = parent[station]
    return path[::-1]


def demo():
    text = ("src\tdst\tstate\n"
            "A\tD\topen\nA\tB\topen\nD\tF\topen\nB\tF\topen\nB\tA\topen\n")
    with TemporaryDirectory() as folder:
        path = Path(folder) / "map.tsv"
        path.write_text(text, encoding="utf-8")
        graph = read_map(path)
    route = shortest(graph, "A", "F")
    print("邻接表", graph)
    print("从 A 到 F", route)
    report = ("".join(route) or "NONE") + "\n"
    head = {"map.tsv": text, "route.txt": "ADF\n"}
    index = {"map.tsv": text, "route.txt": report}
    work = {"map.tsv": text, "route.txt": "draft\n"}
    print("只保留核对过的内容", stage_plan(head, index, work, index))


if __name__ == "__main__":
    demo()
