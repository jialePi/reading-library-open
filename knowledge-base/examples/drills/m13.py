"""用整数时刻模拟纸面流程。枚举掉电状态不能证明真实设备的耐久性。"""
from collections import deque
from itertools import combinations


def slots(capacity, p, c, operations):
    occupied = deque(i % capacity for i in range(c, p))
    rejected = 0
    for op in operations:
        if op == "+" and len(occupied) < capacity:
            assert p % capacity not in occupied
            occupied.append(p % capacity)
            p += 1
        elif op == "-" and occupied:
            released = occupied.popleft()
            assert released == c % capacity
            c += 1
        else:
            rejected += 1
        assert len(occupied) == p - c
    return p, c, rejected


def timetable(n, scans, writes, checkpoint=0):
    """按一个时间单位推进。先释放旧槽，空闲时再开工。"""
    assert n > 0 and len(scans) == len(writes)
    if not writes:
        return [], []
    t = 0
    scanned, written = [], []
    occupied = set()
    while len(written) < len(writes) or written[-1][1] > t:
        if written and written[-1][1] == t:
            occupied.remove((len(written) - 1) % n)
        i = len(scanned)
        if i < len(scans) and i % n not in occupied and (not i or scanned[-1][1] <= t):
            occupied.add(i % n)
            scanned.append((t, t + scans[i]))
        j = len(written)
        idle_at = written[-1][1] if j else 0
        if j == 2:
            idle_at += checkpoint
        if j < len(scanned) and scanned[j][1] <= t and idle_at <= t:
            written.append((t, t + writes[j]))
        t += 1
    return scanned, written


def traffic(trace, prefer_clean=False):
    cache = {}  # 最久未用的块排在最前，值为真表示已修改尚未写回
    reads, sent = [], []
    for item in trace.split():
        op, block = item[0], item[1:]
        if block not in cache:
            if len(cache) == 2:
                clean = [b for b in cache if not cache[b]]
                victim = clean[0] if prefer_clean and clean else next(iter(cache))
                if cache.pop(victim):
                    sent.append(victim)
            reads.append(block)
        dirty = cache.pop(block, False)
        cache[block] = dirty or op == "W"
    final = [b for b in cache if cache[b]]
    return len(reads), len(sent), len(final)


def cost(trace):
    totals = []
    for prefer_clean in (False, True):
        r, w, f = traffic(trace, prefer_clean)
        totals.append(r + 4 * (w + f))
    return totals


def main():
    ring = slots(5, 11, 8, "++-++-+")
    assert ring == (15, 10, 1)
    assert slots(4, 0, 0, "+-")[:2] == (1, 1)
    assert slots(4, 0, 0, "+-++++")[:2] == (5, 1)
    print("1", ring)

    for scans, writes, expected in (
        ([1, 2, 5, 2], [5, 1, 1, 1], [14, 11]),
        ([1, 1, 1], [4, 4, 4], [13, 13]),
    ):
        tables = [timetable(n, scans, writes) for n in (2, 3)]
        assert [w[-1][1] for s, w in tables] == expected
        assert tables[0][0][2][0] > tables[1][0][2][0]
        print("2", tables)

    counts = traffic("W1 R2 W1 R3 W3 R2")
    first = cost("W4 R5 R6 R5 W4")
    second = cost("W1 R2 R3 R2 R3")
    assert counts == (4, 1, 1) and first == [12, 8] and second == [7, 9]
    print("3", counts, first, second)

    subsets = [set(c) for n in range(5) for c in combinations("ABCM", n)]
    unsafe = [s for s in subsets if "M" in s and not {"A", "B"} <= s]
    assert len(unsafe) == 6 and {"M"} in unsafe
    print("4", ["".join(sorted(s)) for s in unsafe])

    for n, expected in ((2, [(2, 6), (6, 8), (11, 14), (14, 15)]),
                        (1, [(2, 6), (7, 9), (12, 15), (17, 18)])):
        scans, writes = timetable(n, [2, 1, 3, 2], [4, 2, 3, 1], 3)
        assert writes == expected
        if n == 2:
            assert [i % n for i in range(4) if scans[i][0] <= 8.5 < writes[i][1]] == [0]
        print("复测", n, scans, writes)


if __name__ == "__main__":
    main()
