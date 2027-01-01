"""重放一个交易窗口，再用六笔教学借阅演示更正与撤回。只用内存。"""
from contextlib import closing
from itertools import permutations
import sqlite3


def payment_window():
    # 整数表示水位线。交易依次给出来源、事件号、事件时间、金额（分）。
    a, b, c, d = [("店", key, t, amount) for key, t, amount in
                  [("a", 1, 100), ("b", 8, 200), ("c", 4, 50), ("d", 6, 25)]]
    stream = [a, b, a, 10, c, 12, d]
    # 在表末再试三次。重复的 d、改价的 a、恰落在下一窗口的 e。
    stream.extend([d, ("店", "a", 1, 101), ("店", "e", 10, 500)])
    seen, late, conflicts, published = {}, [], [], []
    watermark = total = 0
    for record in stream:
        if isinstance(record, int):
            if watermark < 10 <= record:
                published.append(total)
            watermark = record
            continue
        source, key, minute, amount = record
        if not 0 <= minute < 10:
            continue
        identity = (source, key)
        if identity in seen:
            if seen[identity] != (minute, amount):
                conflicts.append(key)
            continue
        seen[identity] = minute, amount
        if watermark >= 12:
            late.append(key)
            continue
        total += amount
        if watermark >= 10:
            published.append(total)

    # 从去重后的记录回填，再与四笔核准原件核对。
    backfill = sum(amount for minute, amount in seen.values())
    assert published == [300, 350] and late == ["d"] and conflicts == ["a"]
    assert backfill == sum(row[3] for row in (a, b, c, d)) == 375
    assert backfill - total == d[3]
    # 第二版重传一次，枚举它和第一版的所有到达次序。
    orders = set(permutations([2, 2, 1]))
    for order in orders:
        version, display = 0, 0
        for incoming in order:
            if incoming > version:
                version, display = incoming, published[incoming - 1]
        assert display == total == 350
    print(f"在线快照从 {published[0]} 分到 {published[1]} 分，{len(orders)} 种到达顺序均显示 {display} 分")
    print(f"隔离改价的 {conflicts[0]}，回填补入 {late[0]}，差额 {backfill - total} 分，新快照 {backfill} 分")


def loan_revisions(db):
    # 只用《十二次借阅》的 B 表。每次把整版六行复制到新版本。
    db.executescript("""
        CREATE TABLE loans (
            rev INTEGER, id TEXT, past INTEGER, on_time INTEGER, active INTEGER,
            PRIMARY KEY (rev, id)
        );
        INSERT INTO loans VALUES
            (1,'g',0,0,1), (1,'h',1,1,1), (1,'i',2,1,1),
            (1,'j',3,0,1), (1,'k',2,NULL,1), (1,'l',NULL,1,1);
        CREATE TABLE events (
            name TEXT PRIMARY KEY, parent INTEGER, id TEXT, old INTEGER, new INTEGER
        );
        CREATE TABLE head (rev INTEGER);
        INSERT INTO head VALUES (1);
    """)

    def head():
        return db.execute("SELECT rev FROM head").fetchone()[0]

    def apply(event, interrupt=False):
        name, parent, key, old, new = event
        # 先查事件再查父版本。即使当前已到 v3，也能认出 v2 的重投。
        prior = db.execute("SELECT * FROM events WHERE name=?", (name,)).fetchone()
        if prior:
            return "existing" if prior == event else "conflict"
        if head() != parent:
            return "wrong parent"
        with db:
            db.execute("INSERT INTO events VALUES (?,?,?,?,?)", event)
            db.execute("""
                INSERT INTO loans
                SELECT rev+1, id, past, on_time, active FROM loans WHERE rev=?
            """, (parent,))
            # 本例 new 为 None 专指撤回，保留原值。
            changed = db.execute("""
                UPDATE loans SET on_time=coalesce(?,on_time), active=(? IS NOT NULL)
                WHERE rev=? AND id=? AND active=1 AND on_time=?
            """, (new, new, parent + 1, key, old))
            if changed.rowcount != 1:
                raise ValueError("旧值或借阅号不符")
            if interrupt:
                raise RuntimeError("发布前中断")
            published = db.execute("UPDATE head SET rev=rev+1 WHERE rev=?", (parent,))
            if published.rowcount != 1:
                raise ValueError("父版本已过期")
        return "created"

    correction = ("E1", 1, "j", 0, 1)
    withdrawal = ("E2", 2, "i", 1, None)
    assert apply(withdrawal) == "wrong parent"
    try:
        apply(correction, interrupt=True)
    except RuntimeError as error:
        assert str(error) == "发布前中断"
    else:
        raise AssertionError("应在发布前中断")
    assert head() == 1 and db.execute("SELECT count(*) FROM loans").fetchone() == (6,)
    assert db.execute("SELECT count(*) FROM events").fetchone() == (0,)
    assert apply(correction) == "created"
    assert apply(withdrawal) == "created"
    assert apply(correction) == "existing"
    assert apply(("E1", 1, "g", 0, 1)) == "conflict"
    assert apply(("E3", 1, "g", 0, 1)) == "wrong parent"
    try:
        apply(("E3", 3, "j", 0, 1))  # v3 的 j 已是 1。
    except ValueError as error:
        assert str(error) == "旧值或借阅号不符"
    else:
        raise AssertionError("不应允许旧值不符的更正")
    assert head() == 3 and db.execute("SELECT count(*) FROM events").fetchone() == (2,)
    assert db.execute("SELECT count(*) FROM loans").fetchone() == (18,)
    assert db.execute("SELECT active,on_time FROM loans WHERE rev=3 AND id='i'").fetchone() == (0, 1)
    print("中断后仍为 v1，发布 v3 后重投 E1 仍为 v3，同一事件号改指另一笔借阅被拒绝")

    # 阈值固定为 2。NULL 不参加判分，撤回的行仍存在。
    for rev, expected in enumerate([(6, 4, "hj"), (6, 4, "h"), (5, 3, "h")], 1):
        rows = db.execute("""
            SELECT id, active, past, on_time FROM loans WHERE rev=? ORDER BY id
        """, (rev,)).fetchall()
        active = sum(row[1] for row in rows)
        scored = {key: (past >= 2) != result for key, keep, past, result in rows
                  if keep and past is not None and result is not None}
        wrong = "".join(key for key, miss in scored.items() if miss)
        assert len(rows) == 6 and (active, len(scored), wrong) == expected
        print(f"v{rev} 保留 {len(rows)} 行，有效 {active} 行，错在 {'、'.join(wrong)}，"
              f"错误率 {len(wrong)}/{len(scored)}")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("请使用默认 Python 设置运行，保留结果断言。")
    payment_window()
    with closing(sqlite3.connect(":memory:")) as connection:
        loan_revisions(connection)
