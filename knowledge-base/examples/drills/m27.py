"""在纸面数据上计算 Git 集合和取样结果，无需安装 Git。
只实现本题使用的忽略规则。另在 POSIX 临时目录核实普通文件的替换与读取。
"""
import os
from fnmatch import fnmatchcase
from itertools import combinations
from pathlib import Path
from tempfile import TemporaryDirectory


def ignored(path, rules):
    """限本题的根目录规则，先判定父目录，再判定文件。"""
    parts = path.split("/")
    for end in range(1, len(parts) + 1):
        directory = end < len(parts)
        excluded = False
        for rule in rules:
            p = rule.removeprefix("!")
            if p.endswith("/") and not directory:
                continue
            fields = p.rstrip("/").split("/")
            if len(fields) == 1:
                match = fnmatchcase(parts[end-1], fields[0])
            else:
                match = len(fields) == end and all(
                    fnmatchcase(s, f) for s, f in zip(parts, fields)
                )
            if match:
                excluded = not rule.startswith("!")
        if excluded:
            return True
    return False


def reach(start):
    parents = {"A": "", "B": "A", "C": "A", "D": "B", "E": "C",
               "F": "DC", "G": "E", "H": "F"}
    visited, queue = set(), [start]
    while queue:
        current = queue.pop()
        if current not in visited:
            visited.add(current)
            queue.extend(parents[current])
    return visited


def diff(x, y):
    return {name for name in x if x[name] != y[name]}


def possible(size, tests):
    """穷举所有首坏点。测试码只考虑 0/1/125。"""
    return [first for first in range(1, size+1)
            if all(code == 125 or int(version >= first) == code
                   for version, code in tests)]


def read_back():
    with TemporaryDirectory() as folder:
        page = Path(folder) / "page"
        draft = page.with_name("draft")
        page.write_bytes(b"JUNE")
        draft.write_bytes(b"MARCH")
        with page.open("rb", buffering=0) as h:
            assert h.read(2) == b"JU"
            os.replace(draft, page)
            rest = h.read()
            h.seek(0)
            return rest, h.read(), page.read_bytes()


def generations():
    """四个事件中选两个写，其余两个读，每一方都先处理 grid 再处理 ink。"""
    for writes in combinations(range(4), 2):
        state, result = [4, 4], []
        for i in range(4):
            if i in writes:
                state[writes.index(i)] = 5
            else:
                result.append(state[len(result)])
        yield tuple(result)


if __name__ == "__main__":
    tracked = {".gitignore", "map.tile", "draw.py"}
    others = {"base.tile", "blue.tile", "render/frame.tile", "render/index", "notes.txt"}
    rules = ["*.tile", "!base.tile", "render/", "!render/frame.tile"]
    hidden = {p for p in others if ignored(p, rules)}
    visible = others - hidden
    assert visible == {"base.tile", "notes.txt"}
    assert tuple(map(len, (tracked, visible, hidden))) == (3, 2, 3)
    old = ["out/", "!out/proof.png"]
    new = ["out/*", "!out/proof.png"]
    assert ignored("out/proof.png", old) and not ignored("out/proof.png", new)
    assert ignored("out/tmp.png", new)
    print("1  跟踪、可见、忽略", sorted(tracked), sorted(visible), sorted(hidden))

    g, h = reach("G"), reach("H")
    common = g & h
    base = {x for x in common if not any(x in reach(y) - {y} for y in common)}
    ranges = [len(h-g), len(g-h), len(g ^ h)]
    assert ranges == [4, 2, 6] and base == {"C"}
    origin = dict(grid=1, ink="灰", title="甲")
    left = dict(grid=2, ink="灰", title="乙")
    right = dict(grid=1, ink="蓝", title="乙")
    paths = [sorted(diff(a, b)) for a, b in
             ((origin, right), (origin, left), (left, right))]
    assert paths == [["ink", "title"], ["grid", "title"], ["grid", "ink"]]
    print("2  范围、祖先、差异", ranges, sorted(base), paths)

    tests = [(8, 0), (12, 1), (10, 125), (9, 0), (11, 1)]
    candidates = possible(16, tests)
    assert candidates == [10, 11]
    history = [0, 0, 1, 1, 0, 0, 0, 1, 1]
    low, high = 0, len(history)-1
    seen = [low, high]
    while low+1 < high:
        mid = (low+high)//2
        seen.append(mid)
        if history[mid]:
            high = mid
        else:
            low = mid
    assert high == 7 and history.index(1) == 2
    print("3  候选、非单调历史的测点和报告", candidates, seen, high)

    if os.name == "posix":
        reads = read_back()
        assert reads == (b"NE", b"JUNE", b"MARCH")
        print("4  替换后的三次读取", reads)
    else:
        print("4  当前平台没有按 POSIX 语义实测替换")
    mixes = list(generations())
    assert len(mixes) == 6 and set(mixes) == {(4, 4), (4, 5), (5, 4), (5, 5)}
    print("4  两写两读的六种顺序", mixes)

    # 版本、本地配色、旧句柄、是否印黑
    runs = [(1, False, False, 0), (2, True, False, 1), (3, False, True, 1),
            (4, False, False, 1), (5, False, False, 1)]
    reliable = [(i, c) for i, custom, stale, c in runs if not custom and not stale]
    keep = possible(6, reliable)
    naive = possible(6, [(i, c) for i, _, _, c in runs])
    assert keep == [2, 3, 4] and naive == [2]
    for first in keep:
        follow = [(3, int(3 >= first))]
        if follow[0][1]:
            follow.append((2, int(2 >= first)))
        assert possible(6, reliable+follow) == [first]
        print("30 天 首次印黑", first, "复测", follow)
