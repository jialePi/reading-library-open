"""按已知的顺序分配枚举随机化检验。不能凭计时表证明实际如何分配。"""

from fractions import Fraction
from itertools import combinations, product
from statistics import mean, median


def difference(order, first, second):
    if order == "ON":
        return first - second
    if order == "NO":
        return second - first
    raise ValueError("未知版本顺序")


def flips(values):
    """每个输入量由一次独立公平抽签决定，保留相同数值的所有重复。"""
    for signs in product((1, -1), repeat=len(values)):
        yield sum(s * x for s, x in zip(signs, values, strict=True))


def counts(totals, observed):
    return (
        len(totals),
        sum(t >= observed for t in totals),
        sum(abs(t) >= abs(observed) for t in totals),
    )


def exact(totals, observed):
    n, right, both = counts(totals, observed)
    return Fraction(right, n), Fraction(both, n)


def check_pairs():
    rows = [
        ("ON", (22, 18, 20), (13, 12, 29)),
        ("NO", (26, 24, 30), (24, 23, 19)),
        ("NO", (11, 11, 13), (16, 13, 10)),
    ]
    d = [difference(order, median(a), median(b)) for order, a, b in rows]
    plans = list(product(("ON", "NO"), repeat=len(rows)))
    assert (d, mean(d), len(plans)) == ([7, -3, 2], 2, 8)
    print("1A 逐份节省、均值、分配数", d, mean(d), len(plans))

    for old, new in ((20, 16), (18, 15)):
        # 同样的 ON，换序后的两个世界会分歧。
        by_engine = {"ON": (old, new), "NO": (new, old)}
        by_period = {"ON": (old, new), "NO": (old, new)}
        assert by_engine["ON"] == by_period["ON"]
        assert by_engine["NO"] != by_period["NO"]


def check_flips():
    # 检验固定节省 2 毫秒。为这组节省量构造一份兼容的 ON 原始计时表。
    delta = 2
    saved = [6, 1, 4, 2]
    d = [value - delta for value in saved]
    outcomes = sorted(flips(d))

    # 另一条路径。按假设补齐两个时段各自用旧版的耗时，重新分配后直接计时。
    old_times = [(12, 12 - value + delta) for value in saved]
    reconstructed = []
    for order in product(("ON", "NO"), repeat=len(saved)):
        t = 0
        for (a, b), which in zip(old_times, order, strict=True):
            old, new = (a, b - delta) if which == "ON" else (b, a - delta)
            t += (old - new) - delta
        reconstructed.append(t)
    assert sorted(reconstructed) == outcomes
    assert sorted(flips(saved)) != outcomes
    print("2A 全部分配的总和", outcomes)
    assert counts(outcomes, sum(d)) == (16, 4, 8)

    sizes = [[], []]
    for n in range(1, 7):
        values = list(range(1, n + 1))
        p = exact(list(flips(values)), sum(values))
        for index, probability in enumerate(p):
            if probability <= Fraction(1, 20):
                sizes[index].append(n)
    assert [min(group) for group in sizes] == [5, 6]
    ties = [1, 2, 3, 4, 0]
    assert exact(list(flips(ties)), sum(ties)) == (Fraction(1, 16), Fraction(1, 8))


def check_cards():
    rows = [(15, 10), (8, 9), (13, 12), (7, 10)]
    totals = []
    for pair in combinations(range(len(rows)), 2):
        t = sum(
            difference("ON" if i in pair else "NO", a, b)
            for i, (a, b) in enumerate(rows)
        )
        totals.append(t)
    observed = totals[0]  # 头两行分到 ON
    assert totals == [6, 10, 2, -2, -10, -6]
    assert counts(totals, observed)[:2] == (6, 2)
    print("3A 两张 ON 卡的六种摆法", totals)

    d = [1, 2, 3, 4]
    assert exact(list(flips(d)), sum(d))[0] == Fraction(1, 16)
    assert exact(list(flips([sum(d)])), sum(d))[0] == Fraction(1, 2)


def adjust(raw):
    return [min(1, p * len(raw)) for p in raw]


def check_multiple():
    alpha = Fraction(1, 20)
    raw = list(map(Fraction, ("0.009", "0.012", "0.020", "0.400")))
    adjusted = adjust(raw)
    passed = [
        name
        for name, p, saving in zip("ABCD", adjusted, [2, 5, 7, 1], strict=True)
        if p <= alpha and saving >= 3
    ]
    assert sum(p <= alpha for p in raw) == 3
    assert sum(p <= alpha for p in adjusted) == 2
    assert passed == ["B"]
    print("4A 校正结果", list(map(float, adjusted)), "进入试用", passed)
    assert round((1 - 0.95**10) * 100, 1) == 40.1

    second = list(map(Fraction, ("0.25", "0.125", "0.03125")))
    assert adjust(second)[-1] == Fraction("0.09375") > alpha
    assert mean([1, 2, 4, 8, 10]) == 5


def check_retest():
    times = [(28, 20), (15, 19), (12, 18), (21, 19), (17, 16), (18, 13)]
    orders = ("ON", "NO", "NO", "ON", "NO", "ON")

    def evaluate(plan):
        return [difference(order, *t) for order, t in zip(plan, times, strict=True)]

    d = evaluate(orders)
    assert d == [8, 4, 6, 2, -1, 5] and mean(d) == 4
    # 先复现逐行抛币的计算。
    independent = list(product(("ON", "NO"), repeat=6))
    invalid = [sum(evaluate(plan)) for plan in independent]
    assert counts(invalid, sum(d))[:2] == (64, 2)
    assert exact(invalid, sum(d))[0] == Fraction("0.03125")

    # 从所有顺序表中，仅保留符合 L1 的表。每张合规表恰对应一次三枚抛币的结果。
    allowed = [
        plan for plan in independent
        if all(plan[i] != plan[i + 1] for i in (0, 2, 4))
    ]
    assert len(allowed) == 8 and orders in allowed
    totals = sorted(sum(evaluate(plan)) for plan in allowed)

    # 独立复核，直接让每批的总和正负翻转。
    batches = [sum(d[i:i + 2]) for i in (0, 2, 4)]
    assert batches == [12, 8, 4]
    assert totals == sorted(flips(batches)) == [-24, -16, -8, 0, 0, 8, 16, 24]
    p = exact(totals, sum(d))[0]
    assert p == Fraction(1, 8)
    recommend = mean(d) >= 3 and p <= Fraction(1, 20)
    assert not recommend
    print("复测 按实际分配枚举", totals)
    print("单侧 p", p, "建议试用", recommend)


if __name__ == "__main__":
    check_pairs()
    check_flips()
    check_cards()
    check_multiple()
    check_retest()
