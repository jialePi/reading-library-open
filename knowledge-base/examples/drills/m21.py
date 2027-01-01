"""M21. Exhaust tiny interval sets and compare deliberately wrong programs."""

from itertools import product


def merge(spans, mutant=""):
    out = []
    for a, b in spans if mutant == "Z" else sorted(spans):
        joins = bool(out) and (a < out[-1][1] if mutant == "X" else a <= out[-1][1])
        if joins:
            left, right = out[-1]
            out[-1] = (left, b if mutant == "Y" else max(right, b))
        else:
            out.append((a, b))
    return out


def cells(spans):
    return {i for a, b in spans for i in range(a, b)}


def oracle(opened, blocked=()):
    allowed = cells(opened) - cells(blocked)
    starts = sorted(i for i in allowed if i-1 not in allowed)
    ends = sorted(i+1 for i in allowed if i+1 not in allowed)
    return list(zip(starts, ends, strict=True))


def basic():
    assert oracle([(6, 8), (0, 2), (1, 4), (6, 8), (4, 5), (9, 12)]) == [
        (0, 5), (6, 8), (9, 12)]
    original = [(2, 4), (4, 7), (9, 10)]
    mistake = [(2, 5), (5, 7), (9, 10)]
    assert cells(original) == cells(mistake) and oracle(original) != mistake
    first = [(1, 3), (3, 5)]
    second = [(4, 6), (1, 5)]
    survivors = [m for m in "XYZ" if all(merge(s, m) == oracle(s) for s in (first, second))]
    assert survivors == ["Y"]
    print("前两条测试仍未识别", survivors)
    witness = [(4, 5), (1, 4), (2, 3)]
    outputs = [merge(witness, m) for m in ("", "X", "Y", "Z")]
    assert outputs == [[(1, 5)], [(1, 4), (4, 5)], [(1, 3), (4, 5)], [(4, 5)]]
    print("基线和 X、Y、Z", outputs)


def exhaust():
    # Check all 0,1,2-row inputs for minimality over the full domain.
    all_rows = [(a, b) for a in range(12) for b in range(a+1, 13)]
    for size in range(3):
        for s in product(all_rows, repeat=size):
            target = oracle(s)
            assert target == merge(s)
            assert any(merge(s, m) == target for m in "XYZ")

    # Exhaust lengths up to 3 in a smaller domain, with duplicates and permutations.
    small = [row for row in all_rows if row[1] <= 5]
    count = 0
    for n in range(4):
        for s in product(small, repeat=n):
            target = oracle(s)
            assert merge(s) == merge(tuple(reversed(s))) == merge(target) == target
            shifted = [(a+1, b+1) for a, b in s]
            assert merge(shifted) == [(a+1, b+1) for a, b in target]
            for i, (a, b) in enumerate(s):
                rest = s[:i] + s[i+1:]
                if any(l <= a and b <= r for l, r in rest):
                    assert merge(rest) == target
                for x in range(a+1, b):
                    assert merge(rest + ((a, x), (x, b))) == target
            count += 1
    print("小域关系试验输入数", count)
    assert merge([(1, 2), (3, 4), (2, 3)]) == [(1, 4)]
    assert merge([(1, 2), (2, 4)], "X") != [(1, 4)]


def fast(spans, copy_rows):
    out = []
    for row in sorted(spans):
        if out and row[0] <= out[-1][1]:
            out[-1][1] = max(out[-1][1], row[1])
        else:
            out.append(row.copy() if copy_rows else row)
    return out


def aliases():
    x = [[5, 7], [1, 2], [2, 4]]
    before = x.copy()
    result = fast(x, False)
    result[1][1] = 9
    assert [row[1] for row in before] == [9, 4, 4]
    for copy in (False, True):
        left = [[1, 3], [2, 5]]
        assert fast(left, copy) == [[1, 5]]
        assert (left == [[1, 3], [2, 5]]) == copy
        right = [[1, 3], [6, 8]]
        out = fast(right, copy)
        assert right == [[1, 3], [6, 8]]
        out[0][1] = 2
        assert (right == [[1, 3], [6, 8]]) == copy
    print("浅复制留下的行", before)


def candidate(opened, blocked):
    return [(a, b) for a, b in merge(opened)
            if not any(max(a, c) < min(b, d) for c, d in blocked)]


def day30():
    opened = [(4, 8), (1, 5), (9, 12)]
    blocked = [(3, 4), (6, 10)]
    target = oracle(opened, blocked)
    assert candidate(opened, blocked) == []
    assert target == [(1, 3), (4, 6), (10, 12)]
    assert oracle([(0, 2)], [(1, 2)]) == [(0, 1)]
    assert candidate([(0, 2)], [(1, 2)]) == []
    assert len(oracle([(0, 3)], [(1, 2)])) == 2
    all_rows = [(a, b) for a in range(5) for b in range(a+1, 6)]
    for allowed, first, extra in product(all_rows, repeat=3):
        old = candidate([allowed], [first])
        new = candidate([allowed], [first, extra])
        assert cells(new) <= cells(old)
    print("禁用后应保留", target)


if __name__ == "__main__":
    basic()
    exhaust()
    aliases()
    day30()
