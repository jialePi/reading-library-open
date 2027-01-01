"""Paper vouchers and ordered symbolic trees, not a consensus protocol."""
from itertools import combinations, product


def replay(start, instructions):
    totals = list(start)
    passed = []
    for sender, receiver, amount in instructions:
        assert amount > 0 and sender != receiver
        accepted = totals[sender] >= amount
        if accepted:
            totals[sender] -= amount
            totals[receiver] += amount
        passed.append(accepted)
        assert min(totals) >= 0 and sum(totals) == sum(start)
    return totals, passed


def combine(left, right):
    return f"[{left},{right}]"


def inclusion(labels, leaf):
    assert labels.count(leaf) == 1
    layer, position = list(labels), labels.index(leaf)
    steps = []
    while len(layer) > 1:
        assert len(layer) % 2 == 0
        if position % 2 == 0:
            steps.append(("R", layer[position + 1]))
        else:
            steps.append(("L", layer[position - 1]))
        layer = [combine(a, b) for a, b in zip(layer[::2], layer[1::2], strict=True)]
        position //= 2
    return layer[0], steps


def rebuild(leaf, steps):
    mark = leaf
    for side, sibling in steps:
        mark = combine(sibling, mark) if side == "L" else combine(mark, sibling)
    return mark


def min_overlap(group_a, group_b, q):
    return min(len(set(u) & set(v)) for u, v in product(
        combinations(group_a, q), combinations(group_b, q)))


def possible_thresholds(n, f):
    return [q for q in range(1, n + 1)
            if q <= n - f and min_overlap(range(n), range(n), q) > f]


def main():
    transfers = [(1, 0, 2), (2, 1, 2), (0, 2, 4), (1, 2, 1), (0, 1, 1)]
    amounts, passed = replay([4, 1, 2], transfers)
    assert amounts == [0, 2, 5] and passed == [False, True, True, True, False]
    print(1, amounts, passed.count(False))

    root, path = inclusion("ABCDEFGH", "D")
    assert rebuild("D", path) == root
    assert "".join(d for d, _ in path) == "LLR"
    other_root, other_path = inclusion("ABCDEFGH", "F")
    assert rebuild("F", other_path) == root == other_root
    altered = [("R", "E")] + other_path[1:]
    assert rebuild("F", altered) == inclusion("ABCDFEGH", "F")[0] != root
    print(2, path, other_path, root)

    assert possible_thresholds(7, 2) == [5]
    assert possible_thresholds(6, 2) == []
    print(3, possible_thresholds(7, 2), possible_thresholds(6, 2))

    assert min_overlap("ABCDEFG", "CDEFGHI", 5) == 1
    assert min_overlap("ABCD", "CDEF", 3) == 0
    assert min_overlap("ABCD", "ABCD", 3) == 2
    print(4, "跨届", min_overlap("ABCDEFG", "CDEFGHI", 5))

    rows = {"p": (1, 2, 4), "q": (0, 1, 3), "r": (1, 0, 1), "s": (2, 0, 2)}
    for order, total, ok in (("pqrs", [4, 3, 0], "qr"), ("qprs", [5, 0, 2], "qps")):
        result, passes = replay([6, 1, 0], [rows[c] for c in order])
        assert result == total
        assert "".join(c for c, flag in zip(order, passes, strict=True) if flag) == ok
        root, proof = inclusion(order, "p")
        assert rebuild("p", proof) == root
        print("day 30", order, result, passes, proof)
    assert set("甲乙丙") & set("乙丙丁") == set("乙丙")


if __name__ == "__main__":
    main()
