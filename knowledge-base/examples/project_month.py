"""Small independent models for P1–P6 and R1–R3. All records are synthetic."""
from collections import defaultdict
from contextlib import closing
from fractions import Fraction as F
from itertools import permutations, product
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory


def transfer(path, key, person, old, new, stop=False):
    """P1. One connection per call. A rollback models an interruption before commit."""
    with closing(sqlite3.connect(path)) as db:
        db.execute("BEGIN IMMEDIATE")
        prior = db.execute("SELECT person, src, dst, result FROM journal WHERE id=?", (key,)).fetchone()
        if prior:
            return prior[3] if prior[:3] == (person, old, new) else "conflict"
        location, = db.execute("SELECT site FROM seats WHERE person=?", (person,)).fetchone()
        used, = db.execute("SELECT COUNT(*) FROM seats WHERE site=?", (new,)).fetchone()
        if location != old:
            result = "source"
        elif used >= {"A": 2, "B": 1}[new]:
            result = "full"
        else:
            db.execute("UPDATE seats SET site=? WHERE person=?", (new, person))
            result = "moved"
        if stop:
            db.rollback()
            return "interrupted"
        db.execute("INSERT INTO journal VALUES (?,?,?,?,?)", (key, person, old, new, result))
        db.commit()
        return result


def p1():
    def roster(path):
        with closing(sqlite3.connect(path)) as db:
            locs = dict(db.execute("SELECT person, site FROM seats"))
            size, = db.execute("SELECT COUNT(*) FROM journal").fetchone()
            return locs["甲"] + locs["乙"], size

    with TemporaryDirectory() as tmp:
        path = Path(tmp) / "bus.sqlite"
        with closing(sqlite3.connect(path)) as db:
            db.executescript("""
                CREATE TABLE seats(person TEXT PRIMARY KEY, site TEXT NOT NULL);
                CREATE TABLE journal(id TEXT PRIMARY KEY, person TEXT, src TEXT, dst TEXT, result TEXT);
                INSERT INTO seats VALUES ('甲','A'), ('乙','A');
            """)
        events = [
            ("m1 甲 A B", "moved",       "BA", 1),
            ("m2 乙 A B", "full",        "BA", 2),
            ("m1 甲 A B", "moved",       "BA", 2),
            ("m1 甲 B A", "conflict",    "BA", 2),
            ("m3 甲 B A", "interrupted", "BA", 2),
            ("m3 甲 B A", "moved",       "AA", 3),
            ("m2 乙 A B", "full",        "AA", 3),
            ("m4 乙 A B", "moved",       "AB", 4),
        ]
        for request, outcome, expected, entries in events:
            actual = transfer(path, *request.split(), stop=(outcome == "interrupted"))
            assert actual == outcome and roster(path) == (expected, entries)
            print("P1", request, actual, "甲乙所在站", expected, "回执数", entries)


def p2():
    def errors(rows, column):
        by_person = defaultdict(list)
        for entry in rows:
            by_person[entry[0]].append(abs(entry[1] - entry[column]))
        per_visit = F(sum(sum(v) for v in by_person.values()), len(rows))
        per_reader = sum(F(sum(v), len(v)) for v in by_person.values()) / len(by_person)
        return per_visit, per_reader

    data = [("甲", 8, 11, 8), ("甲", 10, 13, 10), ("甲", 12, 15, 12), ("乙", 4, 4, 10)]
    for rows in permutations(data):
        assert errors(rows, 2) == (F(9, 4), F(3, 2))
        assert errors(rows, 3) == (F(3, 2), F(3))
    assert errors(data[:3], 3) == (0, 0)
    print("P2 按到访、按人", "基线", errors(data, 2), "候选", errors(data, 3))


def pairlet(outer, first, second, body, sequential=False):
    """P3. The syntax tree uses tuples for binary operations and strings for names."""
    def visit(tree, env, static):
        if type(tree) in (int, bool):
            return type(tree) if static else tree
        if isinstance(tree, str):
            if tree not in env:
                raise TypeError(f"未绑定 {tree}")
            return env[tree]
        op, left, right = tree
        a = visit(left, env, static)
        b = visit(right, env, static)
        if static:
            if a is not int or b is not int:
                raise TypeError("需要两个整数")
            return int
        return {"+": int.__add__, "*": int.__mul__, "/": int.__floordiv__}[op](a, b)

    if first[0] == second[0]:
        raise TypeError("重复名字")
    for static in (True, False):
        before = {k: type(v) for k, v in outer.items()} if static else outer
        after = before.copy()
        for name, rhs in (first, second):
            after[name] = visit(rhs, after if sequential else before, static)
        result = visit(body, after, static)
    return result


def p3():
    outer = {"x": 5, "y": 2}
    tree = (("x", ("+", "y", 1)), ("y", ("+", "x", 2)), ("+", ("*", "x", 10), "y"))
    assert pairlet(outer, *tree) == 37
    assert pairlet(outer, *tree, sequential=True) == 35
    div = ("x", ("/", 1, 0))
    for env, a, b, error in [
        (outer, div, ("y", ("+", "x", True)), TypeError),
        (outer, div, ("y", 3), ZeroDivisionError),
        ({"y": 2}, ("x", 1), ("y", ("+", "x", 1)), TypeError),
        (outer, ("x", 1), ("x", 2), TypeError),
    ]:
        try:
            pairlet(env, a, b, "y")
        except error:
            print("P3", a, b, error.__name__)
        else:
            raise AssertionError("漏报错误")
    assert outer == {"x": 5, "y": 2}


def p4():
    receipts, writes = {}, []

    def submit(key, who, number, rights):
        # Only station A is in this example. Rights are evaluated at call time.
        if key in receipts:
            owner, quantity = receipts[key]
            if owner != who or "r" not in rights:
                return "不可查看"
            return ("成功", quantity) if quantity == number else "冲突"
        if "w" not in rights:
            return "不可写入"
        writes.append(number)
        receipts[key] = (who, number)
        return "已提交"

    assert submit("x", "甲", 12, "rw") == "已提交"
    assert submit("x", "甲", 12, "r") == ("成功", 12)
    assert submit("x", "甲", 15, "r") == "冲突"
    assert submit("x", "甲", 12, "") == submit("x", "乙", 12, "rw") == "不可查看"
    assert submit("y", "甲", 14, "w") == "已提交"
    assert submit("y", "甲", 14, "w") == "不可查看"
    assert receipts["x"] == ("甲", 12) and writes == [12, 14]
    print("P4 库存写入", writes, "回执", receipts)


def p5():
    def replay(capacity, recovered):
        # Equal intervals of one tenth of a second. No negative backlog.
        waiting = 0
        for rate in [1200] * 5 + [recovered] * 20:
            waiting = max(0, waiting + F(rate - capacity, 10))
            yield waiting

    normal = 1200 * 5 // 100
    queue = list(replay(150, normal))
    peak = queue[4]
    assert peak == 525 and queue[-1] == 345
    tail, drain = peak / 150, peak / (150 - normal)
    assert (tail, drain) == (F(7, 2), F(35, 6))
    assert list(replay(288, normal))[-1] == 0
    assert list(replay(287, normal))[-1] == F(5, 2)
    assert list(replay(150, 180))[-1] == 585
    print("P5 恢复时积压", peak, "队尾等待与清空时间（秒）", tail, drain)


def p6():
    from itertools import accumulate

    gains, cost = [8, -1, 6, 7], [8, 9, 7, 8]

    def stats(fee, limit):
        after = [g - fee for g in gains]
        return F(sum(after), len(after)), min(after), sum(c > limit for c in cost)

    assert stats(0, 8) == (5, -1, 1)
    assert list(accumulate(gains, initial=5)) == [5, 13, 12, 18, 25]
    assert stats(2, 10) == (3, -3, 0)
    print("P6 均值、最差、超限次数", stats(0, 8), "敏感性分析", stats(2, 10))


def r1():
    before, after = [(16, 20), (40, 80)], [(52, 65), (20, 35)]

    def weighted(rates, mix):
        total = sum(count for _, count in mix)
        return sum(F(a, b) * F(n, total) for (a, b), (_, n) in zip(rates, mix, strict=True))

    assert weighted(before, before) == F(56, 100)
    assert weighted(after, after) == F(72, 100)
    assert weighted(after, before) == F(108, 175)
    print("R1 固定构成后的改版后按时率", weighted(after, before))


def r2():
    events = [(0, None), (2, 2), (2, None), (4, None), (4, 3), (4, None), (7, None), (8, None)]

    def run(trace):
        version, expires, cached = 1, -1, None
        seen, hits, stale = [], 0, 0
        for time, update in trace:
            if update is not None:
                version = update
                continue
            if time >= expires:
                cached, expires = version, time + 4
            else:
                hits += 1
            seen.append(cached)
            stale += cached != version
        return seen, hits, stale

    writes_first = sorted(events, key=lambda event: (event[0], event[1] is None))
    assert run(events) == ([1, 1, 2, 2, 2, 3], 3, 3)
    assert run(writes_first) == ([1, 1, 3, 3, 3, 3], 3, 1)
    print("R2 表中次序", run(events), "同秒先写", run(writes_first))


def r3():
    total = sum([3, 2, 1, 4, 2, 0, 3, 2, 1, 3, 1, 2])
    values = range(-4, 4)
    means = [F(total + sum(t), 15) for t in product(values, repeat=3)]
    assert (min(means), max(means)) == (F(4, 5), F(11, 5))
    worst = {x: min(F(total + x + y + z, 15) for y, z in product(values, repeat=2))
             for x in values}
    assert [x for x in values if worst[x] > 1] == [0, 1, 2, 3]
    assert worst[-1] == 1
    print("R3 整数补全", len(means), "种，均值界限", min(means), max(means))


if __name__ == "__main__":
    for check in (p1, p2, p3, p4, p5, p6, r1, r2, r3):
        check()
