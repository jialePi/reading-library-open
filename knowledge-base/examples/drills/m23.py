"""Recompute finite editorial decisions, comparisons and review totals."""
from collections import defaultdict
from itertools import combinations, permutations, product


def eligible(author, team, left, right):
    return [(a, b) for a, b in permutations(team, 2)
            if a != author and b != author and a in left and b in right
            and team[a] != team[b]]


def opinions():
    events = [("X", 1, "校对"), ("Y", 1, "编辑"), ("X", 1, "编辑"),
              ("X", 2, "保存"), ("X", 2, "校对"), ("X", 1, "编辑"),
              ("X", 2, "编辑"), ("X", 3, "保存")]
    current = {"X": 1, "Y": 1}
    approved = defaultdict(set)
    passes = []
    for n, (doc, version, action) in enumerate(events, 1):
        if action == "保存":
            assert version > current[doc]
            current[doc] = version
        else:
            approved[doc, version].add(action)
        if approved["X", current["X"]] == {"校对", "编辑"}:
            passes.append(n)
    return passes


def compare():
    states = ["".join(bits) for bits in product("01", repeat=3)]
    order = dict(zip(states, "UUUUUVVV", strict=True))
    pairs = [(x, y) for x, y in combinations(states, 2)
             if sum(a != b for a, b in zip(x, y)) == 1]
    assert len(pairs) == 12
    differing = [(x, y) for x, y in pairs if order[x] != order[y]]
    assert all(x != "000" for x, y in differing)
    # Enumerate every two-output table, not just the worked example.
    constant_on_edges = 0
    for labels in product("UV", repeat=8):
        table = dict(zip(states, labels, strict=True))
        if all(table[x] == table[y] for x, y in pairs):
            assert len(set(labels)) == 1
            constant_on_edges += 1
    assert constant_on_edges == 2
    return differing


def reviewed(short, complete, hit, false):
    assert short * hit % 100 == complete * false % 100 == 0
    true_count = short * hit // 100
    false_count = complete * false // 100
    return false_count, true_count + false_count, short - true_count


def main():
    team = dict(zip("甲乙丙丁戊己", "东东东西西南", strict=True))
    pairs = eligible("甲", team, "乙丙丁己", "甲乙丁戊")
    assert len(pairs) == 8
    print(1, pairs)
    assert not eligible("辛", {"壬": 1, "癸": 1}, "壬癸", "壬癸")
    assert eligible("辛", {"壬": 1, "癸": 2}, "壬", "壬癸") == [("壬", "癸")]
    assert not eligible("辛", {"壬": 1, "癸": 1, "辛": 2}, "壬辛", "壬癸")

    rows = opinions()
    assert rows == [3, 7]
    print(2, rows)

    differing = compare()
    assert len(differing) == 5
    print(3, differing)

    marked = reviewed(100, 4900, 90, 2)
    assert marked == (98, 188, 10)
    trial = reviewed(100, 100, 90, 10)
    batch = reviewed(200, 1800, 90, 10)
    assert trial == (10, 100, 10) and batch == (180, 360, 20)
    print(4, "误标、总标记、漏标", marked, trial, batch)

    groups = {"林": "东", "许": "东", "郑": "东", "唐": "西"}
    assert eligible("林", groups, "许", "唐") == [("许", "唐")]
    assert not eligible("林", groups, "林许", "郑")
    assert eligible("林", groups, "林许", "郑唐") == [("许", "唐")]
    groups["许"] = "西"
    after = eligible("林", groups, "林许", "郑唐")
    assert after == [("许", "郑")]
    print("day 30", after)


if __name__ == "__main__":
    main()
