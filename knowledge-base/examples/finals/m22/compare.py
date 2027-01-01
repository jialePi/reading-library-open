"""Compare two booking policies on the same six slots. No real time or I/O."""
from collections import deque


LOAD = ("AB", "CD", "EF", "G", "H", "")
ARRIVAL = {name: t for t, names in enumerate(LOAD, 1) for name in names}


def replay(queued, down):
    pending = deque()
    ready = {}
    rejected = set()
    calls = writes = 0
    peak = 0

    for t, names in enumerate(LOAD, 1):
        if queued:
            pending.extend(names)
            writes += len(names)  # Commit the reservation with state WAITING.
            batch = list(pending)[:2]
        else:
            batch = list(names)  # Each slot in LOAD has at most two requests.
        calls += len(batch)

        if t in down:
            if not queued:
                rejected.update(batch)
            completed = []
        else:
            completed = batch
            for name in batch:
                if queued:
                    pending.popleft()
                ready[name] = t
                writes += 1  # Update an existing row or insert a complete one.

        # The sets at slot end must partition all arrivals so far.
        accounted = sorted([*ready, *pending, *rejected])
        if accounted != sorted("".join(LOAD[:t])):
            raise AssertionError(f"lost or double counted at slot {t}")
        peak = max(peak, len(pending))
        print(t, "".join(batch) or "-", "".join(completed) or "-",
              "".join(pending) or "-", calls, writes)

    late = {name for name in ready if ready[name] > ARRIVAL[name] + 1}
    late.update(pending)  # Every deadline has expired by the end of slot 6.
    on_time = len(ARRIVAL) - len(rejected) - len(late)
    cost = calls + writes
    feasible = on_time >= 7 and not late and cost <= 26
    return (on_time, "".join(sorted(rejected)), "".join(sorted(late)),
            calls, writes, peak, feasible)


# Hand-derived expected values, including the identities of failed requests.
EXPECTED = {
    (2,): [
        (6, "CD", "", 8, 6, 0, False),
        (8, "", "", 10, 16, 2, True),
    ],
    (2, 3): [
        (4, "CDEF", "", 8, 4, 0, False),
        (3, "", "CDEFG", 12, 16, 4, False),
    ],
    (): [
        (8, "", "", 8, 8, 0, True),
        (8, "", "", 8, 16, 0, True),
    ],
}


if __name__ == "__main__":
    for outage, expected in EXPECTED.items():
        for queued, target in zip((False, True), expected):
            print("停机轮", outage or "无", "方案", "先保留名额" if queued else "当场办完")
            print("轮次 尝试 新凭证 轮末等待 累计调用 累计写入")
            actual = replay(queued, outage)
            timely, refused, delayed, calls, writes, peak, passed = actual
            print("按时", timely, "拒绝", refused or "-", "迟交", delayed or "-",
                  "等待峰值", peak, "总成本", calls + writes, "达标" if passed else "未达标")
            if actual != target:
                raise AssertionError((actual, target))
    print("六组结果与手算一致。")
