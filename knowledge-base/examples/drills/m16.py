"""Reproduce the M16 drills in memory. Requires SQLite 3.25+ for ROW_NUMBER."""

from itertools import combinations
import sqlite3


def match_counts(db):
    db.executescript("""
        CREATE TABLE duty(shift_id INT PRIMARY KEY, person INT, day INT);
        CREATE TABLE cert(cert_id INT PRIMARY KEY, person INT, lo INT, hi INT);
    """)
    sql = """
        SELECT d.shift_id, COUNT(c.cert_id)
        FROM duty AS d LEFT JOIN cert AS c
          ON d.person = c.person AND c.lo <= d.day AND d.day < c.hi
        GROUP BY d.shift_id
    """
    for days, spans, expected in (
        ([4, 5, 9], [(2, 5), (5, 9)], [1, 1, 0]),
        ([4, 6, 10], [(1, 4), (4, 7), (6, 10)], [1, 2, 0]),
        ([3, 8], [(1, 6), (2, 7)], [2, 0]),
    ):
        db.execute("DELETE FROM duty")
        db.execute("DELETE FROM cert")
        db.executemany("INSERT INTO duty VALUES (?, 7, ?)", enumerate(days))
        db.executemany("INSERT INTO cert VALUES (?, 7, ?, ?)",
                       [(i, lo, hi) for i, (lo, hi) in enumerate(spans)])
        got = [n for _, n in db.execute(sql + " ORDER BY d.shift_id")]
        assert got == [sum(lo <= d < hi for lo, hi in spans) for d in days] == expected
        print("匹配数", got)
    abnormal = db.execute(sql + " HAVING COUNT(c.cert_id) <> 1 ORDER BY d.shift_id")
    assert list(abnormal) == [(0, 2), (1, 0)] and sum(got) == len(days)


LATEST = """
    WITH ranked AS (
      SELECT *, ROW_NUMBER() OVER (
        PARTITION BY cert_id ORDER BY rev DESC
      ) AS pos
      FROM history WHERE seen <= :cut
    )
    SELECT cert_id, rev FROM ranked
    WHERE pos = 1 AND live = 1 AND lo <= :day AND :day < hi
"""


def latest(db, rows, cut, day):
    db.execute("DELETE FROM history")
    db.executemany("INSERT INTO history VALUES (?,?,?,?,?,?)", rows)
    result = dict(db.execute(LATEST, {"cut": cut, "day": day}))
    # Incrementally keep the highest visible revision, including tombstones.
    winners = {}
    for cert, rev, seen, live, lo, hi in rows:
        if seen <= cut and (cert not in winners or rev > winners[cert][0]):
            winners[cert] = rev, live, lo, hi
    assert result == {c: rev for c, (rev, live, lo, hi) in winners.items()
                      if live and lo <= day < hi}
    return result


def versions(db):
    db.execute("""CREATE TABLE history(cert_id TEXT, rev INT, seen INT, live INT,
                  lo INT, hi INT, PRIMARY KEY(cert_id, rev))""")
    a = [("a", 1, 1, 1, 1, 18), ("a", 2, 9, 1, 1, 16),
         ("a", 3, 7, 1, 1, 10), ("a", 4, 12, 1, 1, 20)]
    assert latest(db, a, 9, 9) == {"a": 3}
    assert latest(db, a, 9, 11) == {}
    wrong = LATEST.replace("rev DESC", "seen DESC")
    wrong_version = dict(db.execute(wrong, {"cut": 9, "day": 11}))
    assert wrong_version == {"a": 2}
    x = [("X", 1, 2, 1, 1, 20), ("X", 2, 13, 0, None, None)]
    assert latest(db, x, 8, 8) == {"X": 1}
    assert latest(db, x, 14, 8) == {}
    print("按收到日错误排序会选中修订", wrong_version)


def division(db):
    db.executescript("""
        CREATE TABLE candidate(person INT PRIMARY KEY);
        CREATE TABLE role(id TEXT PRIMARY KEY);
        CREATE TABLE need(role_id TEXT, skill TEXT);
        CREATE TABLE held(person INT, skill TEXT);
        INSERT INTO role VALUES ('P'), ('Q');
    """)
    sql = """
        SELECT c.person, r.id FROM candidate AS c CROSS JOIN role AS r
        WHERE EXISTS (SELECT 1 FROM need WHERE role_id = r.id)
          AND NOT EXISTS (
            SELECT 1 FROM need AS n
            WHERE n.role_id = r.id AND NOT EXISTS (
              SELECT 1 FROM held AS h
              WHERE h.person=c.person AND h.skill=n.skill
            )
          ) ORDER BY c.person, r.id
    """
    for people, required in [(["AAD", "CADB", "DCCA", "ABD"], "ACD"), (["R", ""], "R")]:
        for table in ["candidate", "held", "need"]:
            db.execute("DELETE FROM " + table)
        db.executemany("INSERT INTO need VALUES ('P', ?)", [(s,) for s in required])
        for i, skills in enumerate(people, 1):
            db.execute("INSERT INTO candidate VALUES (?)", (i,))
            db.executemany("INSERT INTO held VALUES (?,?)", [(i, s) for s in skills])
        qualified = list(db.execute(sql))
        assert qualified == [(i, "P") for i, h in enumerate(people, 1) if set(required) <= set(h)]
        print("合格人岗", qualified)
    mistake = sql.replace(" WHERE role_id = r.id", "")
    assert list(db.execute(mistake)) == [(1, "P"), (1, "Q"), (2, "Q")]


def page(db, rows, after, size):
    db.execute("DELETE FROM list")
    db.executemany("INSERT INTO list VALUES (?,?)", rows)
    day, last = after
    got = list(db.execute("""SELECT d, id FROM list
                             WHERE d > ? OR (d = ? AND id > ?)
                             ORDER BY d, id LIMIT ?""", (day, day, last, size)))
    assert got == [pair for pair in sorted(rows) if pair > after][:size]
    return got


def cursor(db):
    db.execute("CREATE TABLE list(d INT, id INT PRIMARY KEY)")
    fixed = [(1, 7), (3, 1), (3, 4), (3, 8), (4, 2), (5, 6)]
    assert page(db, fixed, fixed[1], 2) == [(3, 4), (3, 8)]
    for subset in combinations(fixed, 4):
        for size in range(1, 5):
            rows = []
            after = (0, 0)
            while chunk := page(db, subset, after, size):
                rows.extend(chunk)
                after = chunk[-1]
            assert rows == list(subset)
    before = [(1, 4), (2, 6), (3, 8), (4, 9)]
    changed = [(5, 4), (2, 6), (3, 8), (1, 9)]
    first = page(db, before, (0, 0), 2)
    sent = first + page(db, changed, first[-1], 4)
    assert [person for _, person in sent] == [4, 6, 8, 4]
    print("中途修改排序键", sent)


def replay(db):
    rows = [
        ("a", 1, 1, 1, 1, 12), ("a", 2, 9, 0, None, None),
        ("b", 1, 2, 1, 2, 10), ("c", 1, 3, 1, 3, 8),
        ("c", 2, 10, 1, 3, 9), ("d", 1, 4, 1, 4, 12),
        ("e", 1, 3, 1, 3, 14), ("f", 1, 4, 1, 4, 10),
        ("g", 1, 2, 1, 2, 18), ("h", 1, 6, 1, 6, 12),
    ]
    owners = dict(zip("abcdefgh", [(1, "X"), (1, "Y"), (2, "X"), (2, "Y"),
                                    (3, "X"), (3, "X"), (4, "X"), (4, "Y")]))
    enrolled = {1: 2, 2: 2, 3: 2, 4: 3}
    reports = []
    for cut in (8, 10):
        skills = {person: set() for person in enrolled}
        for cert in latest(db, rows, cut, day=8):
            person, skill = owners[cert]
            skills[person].add(skill)
        missing = {i: "".join(sorted(set("XY") - skills[i])) for i in enrolled}
        reports.append(sorted((d, i) for i, d in enrolled.items() if not missing[i]))
        print("截止日", cut, "缺项", missing, "名单", reports[-1])
    assert reports == [[(2, 1), (3, 4)], [(2, 2), (3, 4)]]
    first = page(db, reports[0], (0, 0), 1)
    mixed = first + page(db, reports[1], first[-1], 2)
    assert [person for _, person in mixed] == [1, 2, 4]


if __name__ == "__main__":
    connection = sqlite3.connect(":memory:")
    try:
        match_counts(connection)
        versions(connection)
        division(connection)
        cursor(connection)
        replay(connection)
    finally:
        connection.close()
