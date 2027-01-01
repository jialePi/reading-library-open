"""三种独立规模的检查。照片按输入下标区分，时间和高度均为整数。"""

from itertools import combinations, product
from random import Random


def merge(a, b, mod=None):
    """合并没有重叠的候选集。长度为零表示空候选。"""
    if a[0] != b[0]:
        return a if a[0] > b[0] else b
    ways = a[1] + b[1]
    return (a[0], ways if mod is None else ways % mod)


def extend(best, mod):
    length, ways = best
    if length == 0:
        ways = 1
    return length + 1, ways if mod is None else ways % mod


class Fenwick:
    """只能加入新位置的贡献。编号从 1 起，允许查询空前缀。"""

    def __init__(self, n, mod=None):
        self.table = [(0, 0)] * (n + 1)
        self.mod = mod

    def add(self, i, pair):
        if not 1 <= i < len(self.table):
            raise IndexError(i)
        while i < len(self.table):
            self.table[i] = merge(self.table[i], pair, self.mod)
            i += i & -i

    def prefix(self, i):
        if not 0 <= i < len(self.table):
            raise IndexError(i)
        best = (0, 0)
        while i:
            best = merge(best, self.table[i], self.mod)
            i -= i & -i
        return best


def trace(values, mod=None):
    """一维题逐项查询，逐项写入。附赠最后的树用于任意前缀查询。"""
    rank = {v: i for i, v in enumerate(sorted(set(values)), 1)}
    index = Fenwick(len(rank), mod)
    states = []
    for x in values:
        i = rank[x]
        here = extend(index.prefix(i - 1), mod)
        states.append(here)
        index.add(i, here)
    return states, index


def solve(data, gap=1, strict=True, mod=None):
    """横坐标至少增加 gap。strict 指明纵坐标是否要求严格增加。"""
    if gap <= 0 or (mod is not None and mod <= 0):
        raise ValueError("间隔和模数都要为正")
    points = sorted(data)
    distinct = sorted({y for _, y in points})
    rank = {v: i + 1 for i, v in enumerate(distinct)}
    index = Fenwick(len(rank), mod)
    states = []
    answer = (0, 0)
    p = 0
    for t, y in points:
        while p < len(states) and points[p][0] <= t - gap:
            index.add(rank[points[p][1]], states[p])
            p += 1
        end = rank[y] - 1 if strict else rank[y]
        here = extend(index.prefix(end), mod)
        answer = merge(answer, here, mod)
        states.append(here)
    return answer


def quadratic(data, gap, strict):
    """直接检查每个更早位置，在最后一步才求总条数。"""
    points = sorted(data)
    lengths, counts = [], []
    for i, (t, y) in enumerate(points):
        allowed = [j for j in range(i) if t - points[j][0] >= gap
                   and (points[j][1] < y if strict else points[j][1] <= y)]
        longest = max((lengths[j] for j in allowed), default=0)
        lengths.append(longest + 1)
        counts.append(sum(counts[j] for j in allowed if lengths[j] == longest) or 1)
    best = max(lengths, default=0)
    return best, sum(c for k, c in zip(lengths, counts) if k == best)


def brute(data, gap, strict):
    """枚举所有非空下标子集。同一时刻的两点不能同时选。"""
    best = ways = 0
    for n in range(1, len(data) + 1):
        for indices in combinations(range(len(data)), n):
            chosen = sorted(data[i] for i in indices)
            if all(t2 - t1 >= gap and (y2 > y1 or (y2 == y1 and not strict))
                   for (t1, y1), (t2, y2) in zip(chosen, chosen[1:])):
                if n > best:
                    best, ways = n, 0
                ways += 1
    return best, ways


def check():
    # 先穷举短序列，独立核对一维与二维接口。
    total = 0
    for n in range(7):
        for values in product(range(3), repeat=n):
            data = list(enumerate(values))
            expected = brute(data, 1, True)
            states, tree = trace(values)
            assert tree.prefix(len(tree.table) - 1) == expected
            assert solve(data) == expected == quadratic(data, 1, True)
            total += 1

    rng = Random(7)
    for _ in range(500):
        points = [(rng.randrange(8), rng.randrange(-2, 4)) for _ in range(rng.randrange(10))]
        gap = rng.randint(1, 3)
        strict = bool(rng.randrange(2))
        length, count = brute(points, gap, strict)
        assert solve(points, gap, strict) == quadratic(points, gap, strict) == (length, count)
        for mod in (1, 2, 3, 4, 19):
            assert solve(points, gap, strict, mod) == (length, count % mod)
        total += 1
    print("穷举对照", total, "组")


def main():
    states, _ = trace([4, 1, 5, 2, 3, 2, 6])
    assert [length for length, _ in states] == [1, 1, 2, 2, 3, 2, 4]
    print("第 1 组  每格长度和条数", states)

    states, table = trace([2, 1, 3, 3, 2, 4, 4])
    assert table.prefix(4) == (3, 10)
    residues, _ = trace([1, 1, 1, 2, 3], 3)
    assert residues == [(1, 1)] * 3 + [(2, 0), (3, 0)]
    print("第 2 组  总结果", table.prefix(4), "另一个输入的模 3 结果", residues)

    values = [25, -2, 10, 3, 3, 20, 15, 10, 30]
    states, table = trace(values)
    assert (table.table[4], table.table[6], table.prefix(6)) == ((3, 5), (3, 3), (3, 8))
    assert table.prefix(7) == (4, 8)
    print("第 3 组  逐位置结果", states, "不超过 25", table.prefix(6))

    cards = [(0, 1), (1, 2), (1, 2), (1, 3), (2, 3), (2, 4), (3, 4), (3, 6)]
    assert solve(cards) == brute(cards, 1, True) == (4, 7)
    assert solve([(1, 1), (1, 1)], strict=False) == (1, 2)
    print("第 4 组  双严格卡片", solve(cards))

    photos = [(0, 2), (0, 1), (1, 2), (2, 2), (2, 2), (3, 3), (4, 2), (4, 4), (6, 3), (6, 4)]
    assert solve(photos, 2, False) == brute(photos, 2, False) == (4, 12)
    assert solve(photos[::-1], 2, False, 4) == (4, 0)
    assert solve(photos, 1, False) == (6, 4)
    assert solve(photos, 2, True) == (3, 11)
    print("第 30 天  实际长度、条数", solve(photos, 2, False), "模 4", solve(photos, 2, False, 4))
    check()


if __name__ == "__main__":
    main()
