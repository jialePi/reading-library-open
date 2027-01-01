"""配对实验里的精确计数。用完整分配枚举核查纸笔推导。

每个符号表示一对相对实测是否交换，+1 保持原样，-1 交换。
这要求各对独立公平分配、互不影响，并假定换版不改变任何人的成绩。
这些条件由实验设计和假设提供，程序不能根据观察值推断它们成立。
"""

from collections import Counter
from fractions import Fraction
from itertools import product
from math import comb


def choices(n):
    return product((1, -1), repeat=n)


def swap(data, signs):
    return tuple(d * s for d, s in zip(data, signs, strict=True))


def wins(data):
    return sum(x > 0 for x in data)


def upper_tail(values):
    """从大到小累计并列次数，用于同一统计量的所有可能取值。"""
    counts = Counter(values)
    seen = 0
    tails = {}
    for value in sorted(counts, reverse=True):
        seen += counts[value]
        tails[value] = Fraction(seen, len(values))
    return tails


def paired_scores():
    data = (3, 0, -2, 1, 0, 3)
    outcomes = [swap(data, s) for s in choices(len(data))]
    good = sum(wins(row) >= 3 for row in outcomes)
    assert good == 4 * (comb(4, 3) + 1) == 20
    assert len(set(outcomes)) == 16

    # 反例中每对的两个人受相同影响，因此要用两种版本各自的成绩。
    old = ((10, 10), (10, 10))
    new = ((11, 11), (9, 9))
    assert sum(map(sum, old)) == sum(map(sum, new))
    possible = {
        tuple(new[i][j] - old[i][1 - j] for i, j in enumerate(receivers))
        for receivers in product((0, 1), repeat=2)
    }
    assert possible == {(1, -1)}
    print("1  至少三胜的行数", good, "平均为零反例的实际差", possible)


def sum_test():
    data = (6, 4, 3, -2, -1, 2)
    scores = [sum(swap(data, s)) for s in choices(len(data))]
    good = sum(x >= sum(data) for x in scores)
    assert good == 7
    assert sum(x == sum(data) for x in scores) == 3

    other = (1, 1, 1, 1, -9)
    rows = [swap(other, s) for s in choices(len(other))]
    win_tail = upper_tail([wins(row) for row in rows])
    sum_tail = upper_tail([sum(row) for row in rows])
    w, t = win_tail[wins(other)], sum_tail[sum(other)]
    assert (w, t) == (Fraction(6, 32), Fraction(17, 32))
    # 如果当初允许事后挑较小的 p 值，每一行也应重新挑。
    best = [min(win_tail[wins(row)], sum_tail[sum(row)]) for row in rows]
    replay = Fraction(sum(p <= min(w, t) for p in best), len(best))
    assert replay == w  # 只对本例这个门槛成立
    print("2  总和达标行数", good, "胜数、总和、择小后重放", w, t, replay)


def shared_metrics():
    first = (3, 2, -2, 1, 1)
    second = (2, 3, 1, -2, 1)
    level = max(sum(first), sum(second))
    hits = Counter()
    for signs in choices(len(first)):
        a = sum(swap(first, signs)) >= level
        b = sum(swap(second, signs)) >= level
        hits[a, b] += 1
    result = hits[True, False], hits[False, True], hits[True, True]
    assert (*result, sum(result)) == (3, 3, 3, 9)

    # 两列实测差都为四个 1，符号本身即重放后的差。
    same = [max(sum(s), sum(s)) >= 4 for s in choices(4)]
    wrong = [max(sum(s[:4]), sum(s[4:])) >= 4 for s in choices(8)]
    valid = Fraction(sum(same), len(same))
    invalid = Fraction(sum(wrong), len(wrong))
    assert valid == Fraction(1, 16) and invalid == Fraction(31, 256)
    print("3  仅第一、仅第二、同时、任一", *result, sum(result))
    print("   两列相同时，共享符号与错误独立翻号", valid, invalid)


def checks(events):
    """统计两个事件的次数、交集与并集，保留分母。"""
    events = list(events)
    first = sum(a for a, _ in events)
    last = sum(b for _, b in events)
    both = sum(a and b for a, b in events)
    either = sum(a or b for a, b in events)
    assert first + last - both == either
    return first, last, both, either, len(events)


def early_stop():
    for n, expected in ((7, (8, 8, 4, 12, 128)), (8, (8, 9, 4, 13, 256))):
        first_n = n - 3
        result = checks(
            (wins(s[:first_n]) == first_n, wins(s) >= n - 1)
            for s in choices(n)
        )
        assert result == expected
        print(f"4  做 {n} 对时，早过、晚过、都过、任一、总数", result)


def classroom():
    morning = (2, 1, 2, 1, 1, -1)
    afternoon = (2, 1, 2, 1, 1, -1)

    def scores(one_coin_per_pair):
        for s in choices(6 if one_coin_per_pair else 12):
            a = swap(morning, s[:6])
            b = swap(afternoon, s[:6] if one_coin_per_pair else s[6:])
            yield sum(a[:3]) + sum(b[:3]), sum(a) + sum(b)

    def replay(rows, cutoff):
        return checks((a >= cutoff, b >= 12) for a, b in rows)

    valid = list(scores(True))
    assert valid[0] == (10, 12)
    right, wrong = replay(valid, 10), replay(scores(False), 10)
    assert right == (8, 5, 4, 9, 64)
    assert wrong == (64, 41, 22, 83, 4096)
    assert 8 * right[3] > right[4] and 8 * wrong[3] <= wrong[4]
    cutoff = next(k for k in range(10, 12) if 8 * replay(valid, k)[3] <= len(valid))
    assert cutoff == 11 and replay(valid, cutoff)[3] == 5
    final_scores = [b for _, b in valid]
    tails = upper_tail(final_scores)
    size = sum(tails[b] <= Fraction(1, 8) for b in final_scores)
    assert size <= 8
    print("复测  正确与错误重放", right, wrong, "本例第一道新门槛", cutoff)


if __name__ == "__main__":
    paired_scores()
    sum_test()
    shared_metrics()
    early_stop()
    classroom()
