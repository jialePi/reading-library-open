"""Run the ten first-month reference calculations. No student files are opened."""
from bisect import bisect_right
from collections import Counter, deque
from fractions import Fraction
from io import StringIO
from itertools import product
from math import log2


def reach(raw):
    count = total = first = 0
    for field in raw.split(","):
        token = field.strip()
        if not (1 <= len(token) <= 9 and token.isascii() and token.isdecimal()):
            raise ValueError("bad field")
        count += 1
        total += int(token)
        if first == 0 and total >= 30:
            first = count
    return count, first


def snapshot(rows):
    return [row[:] for row in rows]


def moves(n):
    capacity = 2
    events = []
    for size in range(n):
        if size == capacity:
            events.append((size + 1, size))
            capacity *= 3
    return events


def best(values):
    ending = record = None
    for x in values:
        if x is None:
            ending = None
            continue
        ending = x if ending is None else max(x, ending + x)
        if record is None or ending > record:
            record = ending
    if record is None:
        raise ValueError("no observation")
    return record


def check_segments():
    checked = 0
    for n in range(6):
        for values in product((None, -1, 0, 1), repeat=n):
            sums = [sum(values[i:j]) for i in range(n) for j in range(i + 1, n + 1)
                    if None not in values[i:j]]
            try:
                result = best(values)
            except ValueError:
                assert not sums and all(x is None for x in values)
            else:
                assert sums and max(sums) == result
            checked += 1
    return checked


def split_batch(bookings, end):
    lo, hi = 0, len(bookings)
    while lo < hi:
        mid = (lo + hi) // 2
        if bookings[mid][0] <= end:
            lo = mid + 1
        else:
            hi = mid
    return lo


def serve(first):
    bookings = [(2, "C"), (4, "D"), (4, "E"), (4, "F"), (7, "G")]
    end = split_batch(bookings, 4)
    assert end == bisect_right([t for t, _ in bookings], 4) == 4
    queue = deque("AB")
    served = [queue.popleft()] if first else []
    rejected = []
    for _, name in bookings[:end]:
        if len(queue) == 3:
            rejected.append(name)
        else:
            queue.append(name)
    return "".join(served + list(queue)), "".join(rejected), "".join(n for _, n in bookings[end:])


def report(stream):
    if stream.readline().removesuffix("\n") != "subject\tminutes":
        raise ValueError("line 1: invalid header")
    groups = {}
    count = total = 0
    for number, raw in enumerate(stream, 2):
        fields = raw.removesuffix("\n").split("\t")
        if len(fields) != 2:
            raise ValueError(f"line {number}: expected two fields")
        name, token = (s.strip() for s in fields)
        if not name or not (1 <= len(token) <= 9 and token.isascii() and token.isdecimal()):
            raise ValueError(f"line {number}: invalid field")
        minutes = int(token)
        candidate = groups.get(name, 0) + minutes
        if candidate > 60:
            raise ValueError(f"line {number}: {name} over limit")
        groups[name] = candidate
        count += 1
        total += minutes
    if not count:
        raise ValueError("line 2: no records")
    lines = [f"{count} records; {total} minutes"]
    lines.extend(f"{subject}: {groups[subject]}" for subject in sorted(groups))
    return "\n".join(lines) + "\n"


def snapshots(restage):
    head = index = work = "A"
    work = "AB"
    index = work
    result = [(head, index, work)]
    work += "C"
    result.append((head, index, work))
    if restage:
        index = work
    head = index
    result.append((head, index, work))
    work = index
    result.append((head, index, work))
    return result


def shortest(graph):
    d = [None] * len(graph)
    ways = [0] * len(graph)
    d[0], ways[0] = 0, 1
    queue = deque([0])
    while queue:
        u = queue.popleft()
        for v in graph[u]:
            if d[v] is None:
                d[v], ways[v] = d[u] + 1, ways[u]
                queue.append(v)
            elif d[v] == d[u] + 1:
                ways[v] += ways[u]
    return d[-1], ways[-1]


def simple_paths(graph, path=(0,)):
    if path[-1] == len(graph) - 1:
        yield len(path) - 1
        return
    for v in graph[path[-1]]:
        if v not in path:
            yield from simple_paths(graph, path + (v,))


def expect_error(function, value, message):
    try:
        function(value)
    except ValueError as exc:
        assert str(exc) == message
    else:
        raise AssertionError("expected rejection")


def foundations():
    assert [reach(s) for s in ("0,015,15,1", "29,0", "30,0,0")] == [(4, 3), (2, 0), (3, 1)]
    for s in ("30,2,", "30,０", "30,-1", "0000000000"):
        expect_error(reach, s, "bad field")
    print("W1 首次达标及坏尾行通过")
    seed = [4]
    rows = [seed, [9], seed]
    shallow, frozen = rows[:], snapshot(rows)
    rows[0].append(8)
    rows[2] = [1]
    assert rows == [[4, 8], [9], [1]] and shallow == [[4, 8], [9], [4, 8]]
    assert frozen == [[4], [9], [4]] and frozen[0] is not frozen[2]
    assert moves(7) == [(3, 2), (7, 6)]
    print("W2 追加序号及搬移次数", moves(7))
    assert check_segments() == 1365
    print("W3 穷举核对 1365 个输入")
    assert serve(True) == ("ABCD", "EF", "G") and serve(False) == ("ABC", "DEF", "G")
    print("W4 两种先后顺序", serve(True), serve(False))

    base = "subject\tminutes\nArt\t40\nMath\t0\nArt\t20\nMath\t30"
    for sep, tail in product(("\n", "\r\n"), ("", "\n")):
        def sample(extra):
            return StringIO((base + extra + tail).replace("\n", sep), newline=None)
        assert report(sample("")) == "4 records; 90 minutes\nArt: 60\nMath: 30\n"
        expect_error(report, sample("\nArt\t1\nMath\tx"), "line 6: Art over limit")
        expect_error(report, sample("\nMath\tx"), "line 6: invalid field")
        expect_error(report, sample("\nArt\t0\nMath\tx"), "line 7: invalid field")
    print("G1 合计上限、首个错误、末行及换行方式通过")
    assert snapshots(False) == [("A", "AB", "AB"), ("A", "AB", "ABC"),
                                ("AB", "AB", "ABC"), ("AB", "AB", "AB")]
    assert snapshots(True)[-1] == ("ABC",) * 3
    print("G2 纸上版本模型", snapshots(False))
    graph = [[2, 3], [4, 5], [1, 4], [1, 4], [5], []]
    reduced = [*graph[:3], [1], *graph[4:]]
    for data, expected in ((graph, (3, 4)), (reduced, (3, 3)), ([[1], [0], []], (None, 0))):
        counts = Counter(simple_paths(data))
        length = min(counts, default=None)
        assert shortest(data) == (length, counts[length]) == expected
        print("G3 距离和条数", expected)


def bridges():
    def duration(pair):
        return 2 + sum(w * x for w, x in zip((1, 3), pair))
    assert duration((6, 2)) == duration((9, 1)) == 14 and duration((2, 6)) == 22
    pairs = list(product(range(4), repeat=2))
    independent = Fraction(sum(i == j == 0 for i, j in pairs), len(pairs))
    copied = Fraction(sum(i == 0 for i, _ in pairs), len(pairs))
    assert (-log2(independent), -log2(copied)) == (4, 2)
    print("B1 同时通过", independent, copied)

    def loss(w):
        return ((2 * w)**2 - 4)**2

    w = Fraction(1, 2)
    exact = 64 * w * (w*w - 1)
    for h, left, right in ((Fraction(1, 100), "9.23916816", "8.75923216"),
                           (Fraction(1, 200), "9.11979601", "8.87980401")):
        low, high = loss(w - h), loss(w + h)
        diff = (high - low) / (2 * h)
        assert (low, high) == (Fraction(left), Fraction(right))
        assert exact == -24 and diff - exact == 32 * h**2
        print("B2 步长、左右损失、中心差分、误差", float(h), left, right, float(diff), float(diff - exact))

    point = Fraction(1, 4)
    height = (1 - point) / 8
    assert point + height * 2 == Fraction(7, 16)
    assert height * 2 == Fraction(3, 16)
    assert height * 2 / (1 - point - 2 * height) == Fraction(1, 3)
    assert height * 8**2 / 2 == 3
    assert height / 60 == Fraction(1, 640) and point + height / 60 * 480 == 1
    print("B3 条件概率与单位变换通过")


if __name__ == "__main__":
    foundations()
    bridges()
