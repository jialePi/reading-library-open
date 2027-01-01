"""逐个枚举按钮子集，和分量判定比较。小图上的一致不能代替一般证明。"""

from collections import Counter
from itertools import combinations, product


def parity_groups(points, edges, target):
    """按连通分量数出目标为奇数的组数。edges 中每条边须恰有两端。"""
    groups = [{v} for v in points]
    for u, v in edges:
        left = next(g for g in groups if u in g)
        right = next(g for g in groups if v in g)
        if left is not right:
            groups.remove(right)
            left.update(right)
    return len(groups), sum(len(g & set(target)) % 2 for g in groups)


def assignments(edges):
    """每个普通按钮或多端按钮分别按零次或一次。"""
    for bits in product((0, 1), repeat=len(edges)):
        on = set()
        for edge, pressed in zip(edges, bits):
            if pressed:
                on.symmetric_difference_update(edge)
        yield bits, frozenset(on)


def solutions(names, target, costs=None):
    edges = names.split()
    if costs is None:
        costs = (1,) * len(edges)
    assert len(edges) == len(costs)
    for bits, on in assignments(edges):
        if on == set(target):
            yield "".join(map(str, bits)), sum(b * c for b, c in zip(bits, costs))


def audit():
    """检查所有不超过五点的带标号简单无向图，包括空目标与不可达目标。"""
    tested = 0
    for n in range(1, 6):
        points = "ABCDE"[:n]
        all_edges = list(combinations(points, 2))
        for flags in product((0, 1), repeat=len(all_edges)):
            edges = [e for e, take in zip(all_edges, flags) if take]
            counts = Counter(on for _, on in assignments(edges))
            for bits in product((0, 1), repeat=n):
                target = frozenset(v for v, b in zip(points, bits) if b)
                c, odd = parity_groups(points, edges, target)
                expect = 0 if odd else 2 ** (len(edges) - n + c)
                assert counts[target] == expect, (points, edges, target)
                tested += 1
    return tested


def main():
    target = set("ACEGI") ^ set("BCFGJ")
    groups, bad = parity_groups("ABCDEFGHIJ", "AB BC DE EF GH".split(), target)
    assert (groups, bad) == (5, 2)
    assert not list(solutions("AB BC DE EF GH", target))
    # 即使允许重复，去掉成对操作也不改变结果，所以可在子集里找最短解。
    assert list(solutions("AB BC CD ABC", "D")) == [("1011", 3)]
    print("第 1 组  奇数组数", bad, "三端按钮最少总步数 3")

    tree = list(solutions("AB AC BD BE CF FG", "ADEG"))
    assert tree == [("011111", 5)]
    assert len(list(solutions("AB BC CA", ""))) == 2
    print("第 2 组  树上方案", tree[0][0])

    n_solutions = len(list(solutions("AB BC CD DE EA AC CE FG GH HF", "AEFG")))
    assert n_solutions == 16
    cycles = {bits for bits, _ in solutions("AB BC CA AD DB", "")}
    assert cycles == {"00000", "11100", "10011", "01111"}
    print("第 3 组  方案数", n_solutions, "全灭方案", sorted(cycles))

    ring = dict(solutions("AB BC CD DE EF FA", "ABDE", (5, 1, 2, 17, 3, 9)))
    diamond = dict(solutions("AB AC BC AD BD", "AB", (9, 1, 1, 3, 3)))
    assert ring == {"100100": 22, "011011": 15}
    assert diamond == {"00011": 6, "11111": 17, "10000": 9, "01100": 2}
    print("第 4 组  六边形、双三角形的各方案费用", ring, diamond)

    bridge = dict(solutions("AB BC CA CD DE EF FD", "ABCE", (3, 5, 1, 8, 4, 2, 1)))
    assert len(bridge) == 4 and all(b[3] == "1" for b in bridge)
    assert min(bridge.values()) == bridge["1001011"] == 14
    broken = "AB BC CA DE EF FD"
    assert not list(solutions(broken, "ABCE"))
    assert ("100000", 1) in solutions(broken, "AB")
    print("第 30 天  有桥时的全部费用", bridge)
    print("另核对图与目标的组合数", audit())


if __name__ == "__main__":
    main()
