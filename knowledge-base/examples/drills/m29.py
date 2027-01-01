"""纸面审计。只复算题内数据，不能推出真实收益或样本独立性。"""
from fractions import Fraction as F


def settle(assets, shares, flow):
    """按变动前每份价值结算。flow 存入为正，取出为负。"""
    assert assets > 0 and shares > 0 and assets + flow > 0
    unit = F(assets, shares)
    result = assets + flow, shares + F(flow) / unit
    assert F(*result) == unit
    return result


def audit(start, before, flow, end):
    """交界处存取一次。用份额账交叉检查连乘和分段损益。"""
    after, shares = settle(before, start, flow)  # 初始每元对应一份
    rate = F(before, start) * F(end, after) - 1
    gain = end - start - flow
    assert rate == F(end, shares) - 1
    assert gain == (before - start) + (end - after)
    return rate, gain


def available(rows, t):
    # 元组按期号、可用时刻依次比较，同一期没有同一时刻的两个版本。
    return max((r for r in rows if r[1] <= t), default=None)


def rolling(daily, width):
    """既逐行算，也按各天覆盖次数复核。"""
    assert 0 < width <= len(daily)
    n = len(daily) - width + 1
    sums = [sum(daily[i:i+width]) for i in range(n)]
    counts = [min(d, n - 1) - max(0, d - width + 1) + 1
              for d in range(len(daily))]
    assert sum(counts) == width * n
    assert sum(sums) == sum(x * c for x, c in zip(daily, counts))
    return sums, counts


def run():
    assets, shares = settle(168, 56, -45)
    assert (assets, shares, F(assets, shares)) == (123, 41, 3)
    paid, issued = settle(150, 75, 50)
    for total, target in [(75 + 50, (120, 80)), (issued, (150, 50))]:
        old = 75 * F(paid, total)
        assert (old, paid - old) == target
        print("1 总份数、老份额分配、新份额分配", total, old, paid - old)

    for args, target in [((200, 250, 150, 340), (625, -10)),
                         ((180, 144, 0, 180), (0, 0)),
                         ((100, 80, 80, 200), (0, 20))]:
        rate, gain = audit(*args)
        assert (rate * 10000, gain) == target
        print("2 基点、元", rate * 10000, gain)

    rows = [(1, 3, 7), (1, 6, 12), (2, 7, 11), (2, 10, 9),
            (1, 11, 99), (3, 12, 4)]
    late = rows.copy()
    late[2] = (2, 9, 11)
    assert available(rows, 2) is None
    for table, target in [(rows, [7, 11, 9]), (late, [7, 12, 9])]:
        scores = [available(table, t)[2] for t in (5, 7, 11)]
        assert scores == target
        print("3 分数、标红", scores, [s >= 12 for s in scores])
    assert [t for t in range(3, 13) if available(rows, t)[2] != available(late, t)[2]] == [7, 8]

    sums, counts = rolling([0, 12, 0, 0, 0, 0, -6, 0], 3)
    assert (len(sums), F(sum(sums), len(sums))) == (6, 2)
    print("4 合计、次数", sums, counts)
    for day, target in [(4, [-3, 7, 7, 7, -3]), (1, [7, -3, -3, -3, -3])]:
        daily = [-1] * 7
        daily[day - 1] = 9
        sums, counts = rolling(daily, 3)
        assert sums == target
        assert sum(v > 0 for v in sums) == counts[day - 1]
        print("4 合计、次数", sums, counts)

    for revision in (8, 3):
        table = [(1, 3, 9), (2, 5, 4), (2, 6, revision), (1, 8, 0)]
        on_time = available(table, 5)
        assert on_time == (2, 5, 4)
        # 故意对照错误程序。丢失时间限制后会取到全表最高期号的最终版。
        for name, row in [("按时", on_time), ("错误", max(table))]:
            flow = -180 if row[2] < 6 else 0
            amount, shares = settle(240, 100, flow)
            end = amount * F(3, 2)
            rate, gain = audit(300, 240, flow, end)
            assert rate == F(end, shares) / 3 - 1 == F(1, 5)
            if name == "按时" or revision == 3:
                assert (amount, shares, end, gain) == (60, 25, 90, -30)
            else:
                assert (amount, shares, end, gain) == (240, 100, 360, 60)
            print("复测", name, row, "期末池内、合计损益", end, gain)


if __name__ == "__main__":
    run()
