"""M22 纸上回放。所有耗时是题设值，不发请求，不测真实服务器。"""

from itertools import permutations
from math import inf


def render_time(base=8, city=10, order=None):
    # 前驱都完成时才能开工。若只有一个画工，给后画的一张补上前驱。
    stages = [
        ("解析", 6, ()),
        ("投影", 5, ("解析",)),
        ("城市", city, ("解析",)),
    ]
    painter = {"底图": base, "图例": 4}
    previous = ()
    for picture in order or painter:
        stages.append((picture, painter[picture], ("投影", *previous)))
        if order:
            previous = (picture,)
    stages.append(("合成", 3, ("城市", "底图", "图例")))
    ready = {}
    for name, cost, parents in stages:
        ready[name] = max((ready[x] for x in parents), default=0) + cost
    return ready


def success_counts():
    jobs = set(range(1, 51))
    failed_map = set(range(1, 8))
    # 将图例失败的 9 个编号逐位平移，构造所有可能重叠数。
    by_overlap = {}
    for start in range(1, 43):
        failed_key = set(range(start, start + 9))
        overlap = len(failed_map & failed_key)
        passed = sum(i not in failed_map and i not in failed_key for i in jobs)
        assert passed == 50 - 7 - 9 + overlap
        by_overlap[overlap] = passed
    return by_overlap


def seats(arrivals, split):
    occupied = {}
    log = {}
    for name, kind, arrival, duration in arrivals:
        pool = kind if split else "全部"
        limit = {"底图": 2, "配色": 1, "全部": 3}[pool]
        # 只看实际释放，客户端超时不会提前移除任务。
        pending = [end for end in occupied.get(pool, []) if end > arrival]
        if len(pending) < limit:
            finish = arrival + duration
            pending.append(finish)
            log[name] = (arrival, finish)
        else:
            log[name] = None
        occupied[pool] = pending
    delivered = [name for name, kind, *_ in arrivals if kind == "底图" and log[name]]
    return delivered, log


def choose(pairs, latest, due, compose):
    """pairs 里存绝对就绪时刻。只拼同一版。"""
    for version in (latest, latest - 1):
        if version in pairs and max(pairs[version]) + compose <= due:
            return version
    return 0


MUSIC = {
    "A": ((5, 9), (3, 3)),
    "B": ((13, 4), (7, 1)),
    "C": ((4, inf), (8, 6)),
    "D": ((12, 16), (2, 7)),
    "E": ((11, 11), (7, 7)),
    "F": ((13, 6), (7, 8)),
    "G": ((5, 12), (5, 5)),
    "H": ((inf, inf), (6, inf)),
}


def music(wait):
    result = {}
    calls = 0
    for name, (current, old) in MUSIC.items():
        ready = {9: tuple(3 + d for d in current)}
        calls += 2
        # None 表示只读新版。只需枚举到最后可能开合成的时刻。
        if wait is not None and max(current) > wait:
            ready[8] = tuple(3 + wait + d for d in old)
            calls += 2
        result[name] = choose(ready, latest=9, due=16, compose=2)
    return result, calls


def main():
    timing = render_time()
    changes = [render_time(base=3)["合成"], render_time(city=5)["合成"]]
    serial = {order: render_time(order=order)["合成"]
              for order in permutations(("底图", "图例"))}
    assert timing["合成"] == 22 and changes == [19, 22]
    assert min(serial.values()) == 26
    print("1. 最早结束时刻、两种改法、一个画工的两种顺序", timing, changes, serial)

    outcomes = success_counts()
    assert set(outcomes) == set(range(8))
    assert outcomes[4] == 38 and set(outcomes.values()) == set(range(34, 42))
    print("2. 双失败数对应的交付量", sorted(outcomes.items()))

    trace = [
        ("E", "配色", 0, 7), ("F", "配色", 1, 5), ("A", "底图", 2, 3),
        ("B", "底图", 3, 3), ("C", "底图", 5, 3), ("D", "底图", 6, 3),
    ]
    shared, pooled = seats(trace, False)
    split, partitioned = seats(trace, True)
    assert shared == ["A", "C", "D"] and split == list("ABCD")
    assert [pooled[x][1] - pooled[x][0] - 1 for x in "EF"] == [6, 4]
    only_maps = [(x, "底图", 0, 2) for x in "ABC"]
    assert [len(seats(only_maps, s)[0]) for s in (False, True)] == [3, 2]
    print("3. 共享与固定分区实际占用", pooled, partitioned)

    maps = {20: (5, 12), 19: (10, 2), 18: (3, 4)}
    choice = [choose(maps, pointer, 12, 2) for pointer in (20, 21)]
    assert choice == [19, 0]
    print("4. 按开始版本、按交付版本的选择，0 表示不可用", choice)

    missed = [{name for name, (cur, _) in MUSIC.items() if cur[i] > 11}
              for i in (0, 1)]
    just_new, calls = music(None)
    assert missed == [set("BDFH"), set("CDGH")]
    assert set(MUSIC) - set.union(*missed) == {k for k, v in just_new.items() if v}
    assert calls == 16 and set(MUSIC) - set.union(*missed) == set("AE")
    both, calls = music(4)
    assert list(both.values()) == [9, 8, 0, 8, 9, 0, 8, 0] and calls == 32
    # 一个错误的实现对两类文件分别取最快。找出这样多报的成功。
    mixed = []
    for name, (current, old) in MUSIC.items():
        separate = [min(d, 4 + b) for d, b in zip(current, old)]
        if max(separate) <= 11 and not both[name]:
            mixed.append(name)
    assert mixed == ["C", "F"]
    feasible = []
    for wait in range(12):
        delivered, count = music(wait)
        passed = sum(bool(v) for v in delivered.values())
        if passed >= 6 and count <= 32:
            feasible.append((wait, passed, count))
    assert feasible[-1] == (3, 7, 32)
    print("复测，甲乙的交付版本、会混版的试用", just_new, both, mixed)
    print("可行的（等待，成功，调用）", feasible)


if __name__ == "__main__":
    main()
