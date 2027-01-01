"""Finite state checks for M20. All exchanges are local data transformations."""

from dataclasses import dataclass
from itertools import permutations, product


def counters():
    states = [(4, 2, 0), (1, 5, 1), (3, 2, 3), (1, 5, 1)]
    for messages in permutations(states):
        current = (0, 0, 0)
        events = set()
        for message in messages:
            current = tuple(map(max, current, message))
            events.update((source, seq) for source, num in enumerate(message)
                          for seq in range(1, num + 1))
            assert sum(current) == len(events)
        assert current == (4, 5, 3)
    print("累计量与总数", current, sum(current))
    issued, backup, extra = 8, 5, 4
    observed = max(issued, backup + extra)
    assert issued + extra - observed == 3


def visible(states):
    additions = set()
    removals = set()
    for add, remove in states:
        additions.update(add)
        removals.update(remove)
    return additions - removals


def tagged_sets():
    a = ({"A1", "A2", "B1"}, {"A1"})
    b = ({"A1", "B1", "B2"}, {"A1", "B1"})
    c = ({"A1", "A2", "C1"}, {"A1", "A2"})
    for messages in permutations((a, b, c, a)):
        assert visible(messages) == {"B2", "C1"}
    assert visible((a,)) | visible((b,)) | visible((c,)) != visible((a, b, c))
    old = ({"A1"}, set())
    removed = ({"A1"}, {"A1"})
    assert visible((old, removed)) == set()
    assert visible((old, (set(), set()))) == {"A1"}  # erased evidence
    assert visible((removed, ({"A2"}, set()))) == {"A2"}
    print("合并有效标签", sorted(visible((a, b, c))))


@dataclass(frozen=True)
class Record:
    """One origin. Retain a removed prefix, sparse removals and live tags."""

    floor: int = 0
    extra_removed: frozenset = frozenset()
    live: frozenset = frozenset()

    def merge(self, other):
        f = max(self.floor, other.floor)
        removed = self.extra_removed | other.extra_removed
        while f + 1 in removed:
            f += 1
        rest = frozenset(i for i in removed if i > f)
        live = frozenset(i for i in self.live | other.live if i > f and i not in rest)
        return Record(f, rest, live)

    def tombstones(self):
        return set(range(1, self.floor + 1)) | set(self.extra_removed)


def additions(*ids):
    return Record(live=frozenset(ids))


def deleted(*ids):
    return Record(extra_removed=frozenset(ids))


def compact():
    a = Record(2).merge(deleted(4, 5)).merge(deleted(3, 7))
    b = Record(1).merge(deleted(3, 4)).merge(deleted(6))
    assert a == Record(5, frozenset({7}))
    assert b == Record(1, frozenset({3, 4, 6}))
    print("压缩后", a, b)
    missing = Record(1).merge(deleted(3, 4))
    assert missing.merge(additions(2)).live == {2}
    assert Record(4).merge(additions(2)).live == set()
    assert missing.merge(deleted(2)).merge(additions(2)) == Record(4)

    # Exhaust all 4^3 combinations of add/remove bits, and all pairs of states.
    states = set()
    for flags in product(range(4), repeat=3):
        p = additions(*(i for i, v in enumerate(flags, 1) if v & 1))
        r = deleted(*(i for i, v in enumerate(flags, 1) if v & 2))
        state = p.merge(r)
        assert state.live == p.live - r.extra_removed and state.tombstones() == r.extra_removed
        states.add(state)
    for left, right in product(states, repeat=2):
        expected = left.tombstones() | right.tombstones()
        result = left.merge(right)
        assert result.tombstones() == expected
        assert result.live == (left.live | right.live) - expected
        assert result == right.merge(left) == result.merge(result)
    print("三标签压缩状态配对", len(states) ** 2)


def quota():
    incoming = [3, 5, 3, 5]
    initial, sent, used = 4, 2, 3
    assert initial + max(incoming) - sent - used == 4
    assert initial + sum(incoming) - sent - used == 15
    # B 可以花掉已收到的额度，A 崩溃后只能按磁盘上的转出量恢复。
    def spend_after_restart(durable_before_send, delivered):
        capacity = 2
        promised = capacity
        on_disk = promised if durable_before_send else 0
        b_spent = promised if delivered else 0
        a_spent = capacity - on_disk
        return a_spent + b_spent

    assert spend_after_restart(False, True) == 4
    assert spend_after_restart(True, True) == 2
    assert spend_after_restart(True, False) == 0

    # Two credits total. State = (spentA, spentB, transferredAtoB, transferredBtoA,
    #                            receivedAtB, receivedAtA). Explore six unit steps.
    frontier = {(0, 0, 0, 0, 0, 0)}
    for _ in range(6):
        successors = set(frontier)
        for a, b, ab, ba, seen_b, seen_a in frontier:
            avail_a = 2 + seen_a - ab - a
            avail_b = seen_b - ba - b
            assert min(avail_a, avail_b) >= 0 and a+b <= 2
            assert avail_a + avail_b + a + b + (ab-seen_b) + (ba-seen_a) == 2
            if avail_a:
                successors.update([(a+1, b, ab, ba, seen_b, seen_a),
                                   (a, b, ab+1, ba, seen_b, seen_a)])
            if avail_b:
                successors.update([(a, b+1, ab, ba, seen_b, seen_a),
                                   (a, b, ab, ba+1, seen_b, seen_a)])
            successors.add((a, b, ab, ba, ab, seen_a))
            successors.add((a, b, ab, ba, seen_b, ba))
        frontier = successors
    assert all(a+b <= 2 for a, b, *_ in frontier)
    print("限额模型六步内可达状态", len(frontier))


def day30():
    sent, admitted_a, admitted_b = 2, 2, 2
    assert 4 - sent - admitted_a == 0
    received = max(0, sent)
    assert 2 + received - admitted_b == 2
    admitted_b += 1
    received = max(received, sent)
    assert 2 + received - admitted_b == 1
    if_treated_as_delta = 2 + received + sent - admitted_b
    assert if_treated_as_delta >= 2 and admitted_a + admitted_b + 2 == 7
    a = deleted(1, 3).merge(additions(2)).merge(additions(1, 2))
    b = additions(1, 2).merge(deleted(1))
    assert a.merge(additions(1, 3)) == a == Record(1, frozenset({3}), frozenset({2}))
    assert b == Record(1, live=frozenset({2}))
    print("营地余额", 0, 2+received-admitted_b, "有效候补标签", len(a.live) + len(b.live))


if __name__ == "__main__":
    counters()
    tagged_sets()
    compact()
    quota()
    day30()
