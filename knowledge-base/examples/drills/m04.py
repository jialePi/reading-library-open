"""M04 按天模拟、逐档试算并检查临界值。使用题设数据，不测机器或真实报价。"""

from fractions import Fraction
from itertools import product
from math import ceil


def photos(skip):
    copies = []
    visible = {}
    for today, size in enumerate((3, 9, 4, 12, 6, 8), start=1):
        if today not in skip:
            copies = [(d, s) for d, s in copies if today < d + 5]
        copies.extend([(today, size)] * 2)
        visible[today] = size
        visible.pop(today - 3, None)
    space = sum(s for _, s in copies)
    return sum(visible.values()), space, ceil(Fraction(space, 20))


def origin_mbps(step):
    """按完整未命中文件逐类计费，不套用平均命中率。"""
    small_hits, big_hits = 70 - 2 * step, 8 + step
    small_mb = Fraction(80 - small_hits, 4)
    big_mb = (20 - big_hits) * 5
    return small_hits + big_hits, (small_mb + big_mb) * 8


def restore(upgrades, verify):
    available = (240 - 120, (1600 - 800) // 8, 170 - 80)
    rate = min(base + 20 * extra for base, extra in zip(available, upgrades))
    return 120 + Fraction(90_000, rate) + verify


def cheapest_upgrade(verify):
    valid = []
    for options in product((0, 1), repeat=3):
        seconds = restore(options, verify)
        if seconds <= 17 * 60:
            names = tuple(s for s, yes in zip(("读", "传", "写"), options) if yes)
            valid.append((names, seconds))
    best = min(len(names) for names, _ in valid)
    return [(names, sec) for names, sec in valid if len(names) == best]


def bills(x):
    return (120 + 3 * x, 420 + x)


def replay(hits, mbps):
    front = Fraction(80 - 60, 2) + (20 - hits) * 4
    spare = Fraction(mbps, 8) - front
    speed = min(100, spare, 100)
    # 再按整秒搬运，检查连续速率模型向上取整后与逐秒结果一致。
    assert speed > 0
    left = 72_000
    elapsed = 90
    while left > 0:
        left -= speed
        elapsed += 1
    continuous = 90 + Fraction(72_000, speed)
    assert elapsed == ceil(continuous)
    return continuous


def main():
    normal, missed = photos(set()), photos({6})
    assert normal == (26, 78, 4) and missed == (26, 84, 5)
    print("1. 正常和漏清时的（可读 GB，实际 GB，机器数）", normal, missed)

    choices = []
    for step in range(6):
        hits, raw = origin_mbps(step)
        total = raw * Fraction(108, 100)
        choices.append((step, hits, raw, total))
        print(f"2. {step} 档，命中 {hits}%，正文 {raw}，含开销 {float(total):.2f} Mbps")
    assert choices[0][2] == 500
    assert min(s for s, _, raw, _ in choices if raw <= 400) == 3
    assert min(s for s, _, _, total in choices if total <= 400) == 4

    original = restore((0, 0, 0), 0)
    assert original == 1120
    assert cheapest_upgrade(0) == [(("写",), 1020)]
    assert cheapest_upgrade(60) == [(("传", "写"), Fraction(10_980, 11))]
    print("3. 原耗时", original, "秒")
    for verify in (0, 60):
        for names, duration in cheapest_upgrade(verify):
            print(f"   校验 {verify} 秒，至少升级 {names}，总计 {float(duration):.2f} 秒")

    first = next(x for x in range(221) if bills(x)[1] < bills(x)[0])
    worst = tuple(max(bills(x)[i] - min(bills(x)) for x in range(100, 221))
                  for i in (0, 1))
    assert first == 151 and worst == (140, 100)
    assert bills(110) == (450, 530)
    print("4. 乙首次便宜的用量、最坏多付额、110 GB 账单", first, worst, bills(110))

    quotes = {"甲": (1120, 150 + 3 * 175), "乙": (1280, 550 + 175)}
    threshold = min(h for h in range(21) if replay(h, quotes["甲"][0]) <= 900)
    assert threshold == 10
    for h, expected in [(10, "甲"), (9, "乙"), (8, "乙")]:
        times = {name: replay(h, rate) for name, (rate, _) in quotes.items()}
        cost, winner = min((fee, name) for name, (_, fee) in quotes.items()
                           if times[name] <= 900)
        assert winner == expected
        assert times["乙"] == 810 and times["甲"] == 90 + Fraction(72_000, 50 + 4 * h)
        print(f"复测，每秒片段命中 {h}，甲 {float(times['甲']):.2f} 秒，"
              f"乙 {float(times['乙']):.2f} 秒，选{winner}，{cost} 元")


if __name__ == "__main__":
    main()
