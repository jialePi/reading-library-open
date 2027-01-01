"""用有穷枚举核对比较关系，以线性扫描和分组模拟 C++17 示例。
这里不模拟 C++ 迭代器的寿命、节点分配或异常保证。
"""
from collections import Counter
from itertools import permutations, product


def weak(before, values):
    def equiv(a, b):
        return not before(a, b) and not before(b, a)

    for a, b, c in product(values, repeat=3):
        if before(a, a):
            return False
        if before(a, b) and before(b, c) and not before(a, c):
            return False
        if equiv(a, b) and equiv(b, c) and not equiv(a, c):
            return False
    return True


def bounds(scores, q):
    return sum(x > q for x in scores), sum(x >= q for x in scores)


def select(rows, k):
    ordered = sorted(rows, key=lambda r: (-(r[1] // 10), r[2]))
    if not k or not ordered:
        return ""
    cutoff = ordered[min(k, len(ordered)) - 1][1] // 10
    return "".join(name for name, value, _ in ordered if value // 10 >= cutoff)


def grouped(rows, k):
    groups = {}
    for name, value, number in rows:
        groups.setdefault(value // 10, []).append((number, name))
    chosen = []
    for score in sorted(groups, reverse=True):
        if len(chosen) >= k:
            break
        chosen.extend(name for _, name in sorted(groups[score]))
    return "".join(chosen)


def revise(board, name, old, new):
    if (name, old) not in board:
        return False
    board[board.index((name, old))] = (name, new)
    return True


def main():
    groups = Counter(v // 5 for v in [9, 10, 11, 14, 15, 19])
    assert (len(groups), max(groups.values())) == (3, 3)
    assert not weak(lambda a, b: a > b + 1, [1, 2, 3])
    assert weak(lambda a, b: a // 2 > b // 2, range(10))
    print("1  段号及人数", dict(groups))

    rows = [("A", 7, 2), ("B", 8, 3), ("C", 7, 1), ("D", 8, 2), ("E", 8, 2)]
    by_zone = sorted(rows, key=lambda x: x[2])
    final = sorted(by_zone, key=lambda x: -x[1])
    assert final == sorted(rows, key=lambda x: (-x[1], x[2]))
    result = "".join(x[0] for x in final)
    assert result == "DEBCA"
    original = [("P", 91, 4), ("Q", 91, 1), ("R", 88, 2), ("S", 91, 3)]
    for order in permutations(original):
        assert "".join(x[0] for x in sorted(order, key=lambda x: (-x[1], x[2]))) == "QSPR"
    print("2  两次稳定排序", result, "恢复报名顺序", "QSPR")

    scores = [100, 87, 87, 87, 81, 70]
    answers = [bounds(scores, v) for v in (87, 85)]
    assert answers == [(1, 4), (4, 4)]
    assert [bounds([90, 84, 84, 79], v) for v in (84, 99, 50)] == [(1, 3), (0, 0), (4, 4)]
    for raw in product(range(4), repeat=5):
        table = sorted(raw, reverse=True)
        for q in range(-1, 5):
            lo, hi = bounds(table, q)
            assert table[lo:hi] == [q] * table.count(q)
            assert all(x > q for x in table[:lo]) and all(x < q for x in table[hi:])
    print("3  同分区间", answers)

    scores = [40, 39, 40, 39, 40]
    removed = scores.count(40)
    assert (len(set(scores)), len(scores), removed) == (2, 5, 3)
    board = [("L", 83), ("M", 83), ("N", 76)]
    saved = board.copy()
    assert not revise(board, "Q", 83, 76) and not revise(board, "M", 76, 99)
    assert board == saved and revise(board, "M", 83, 76)
    assert sorted(board) == [("L", 83), ("M", 76), ("N", 76)]
    print("4  两种大小和删除数", len(set(scores)), len(scores), removed, "改分", board)

    works = [("F", 91, 6), ("C", 86, 3), ("A", 83, 1), ("E", 89, 5),
             ("D", 75, 4), ("B", 97, 2)]
    assert select(works, 3) == "BFACE"
    assert select(works, 10) == "BFACED"
    works.append(("G", 80, 7))
    assert select(works, 3) == "BFACEG"
    one = {}
    for name, heat, _ in works:
        one.setdefault(heat // 10, name)
    assert one == {9: "F", 8: "C", 7: "D"}
    assert select([], 1) == grouped([], 1) == ""
    cases = 0
    for n in [6, 7]:
        expected = [grouped(works[:n], k) for k in range(n + 2)]
        for order in permutations(works[:n]):
            for k, want in enumerate(expected):
                assert select(order, k) == want
                cases += 1
    print("30 天", select(works, 3), "只留每组首个", one, "排列与名额对照", cases)


if __name__ == "__main__":
    main()
