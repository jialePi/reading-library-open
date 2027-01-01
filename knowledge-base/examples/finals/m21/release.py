"""两版计价器共用一份临时账本。使用默认 Python 设置以启用断言。"""
from contextlib import closing
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory


def quote_v1(goods, coupon):
    return 0 if goods >= 3000 else 400


def quote_v2(goods, coupon):
    return 0 if goods - coupon >= 3000 else 400


def existing(db, key, goods, coupon):
    row = db.execute(
        "SELECT goods, coupon, fee FROM orders WHERE id = ?", (key,)
    ).fetchone()
    if row is None:
        return None
    return row[2] if row[:2] == (goods, coupon) else "CONFLICT"


def old(db, key, goods, coupon):
    # 此函数从升级前到回退后保持原样。
    with db:
        result = existing(db, key, goods, coupon)
        if result is not None:
            return result
        fee = quote_v1(goods, coupon)
        db.execute("INSERT INTO orders(id, goods, coupon, fee) VALUES (?, ?, ?, ?)",
                   (key, goods, coupon, fee))
        return fee


class ReleaseFault(Exception):
    pass


def new(db, key, goods, coupon, fail=False):
    with db:
        result = existing(db, key, goods, coupon)
        if result is not None:
            return result
        fee = quote_v2(goods, coupon)
        db.execute("INSERT INTO orders(id, goods, coupon, fee, rule) VALUES (?, ?, ?, ?, 2)",
                   (key, goods, coupon, fee))
        if fail:
            raise ReleaseFault("写入后、提交前中断")
        return fee


def snapshot(db):
    return db.execute(
        "SELECT id, goods, coupon, fee, rule FROM orders ORDER BY id"
    ).fetchall()


def report(label, rows):
    print(label, rows, "笔数", len(rows), "总运费", sum(row[3] for row in rows))


def check_candidate():
    g, c = 3001, 1
    candidate = 0 if g - c > 3000 else 400
    assert candidate == 400 and quote_v2(g, c) == 0
    print("候选补丁未通过", (g, c), "实收", candidate, "修复后", quote_v2(g, c))


def positional_insert():
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute("CREATE TABLE orders(id TEXT PRIMARY KEY, goods INTEGER NOT NULL,"
                   " coupon INTEGER NOT NULL, fee INTEGER NOT NULL)")
        insert = "INSERT INTO orders VALUES (?, ?, ?, ?)"
        with db:
            db.execute(insert, ("P", 3300, 500, 0))
        db.execute("ALTER TABLE orders ADD COLUMN rule INTEGER NOT NULL DEFAULT 1")
        try:
            with db:
                db.execute(insert, ("Q", 3300, 500, 0))
        except sqlite3.OperationalError as exc:
            print("位置写入不兼容", exc)
        else:
            raise AssertionError("旧语句应因列数不符而失败")
        assert snapshot(db) == [("P", 3300, 500, 0, 1)]
        assert old(db, "Q", 3300, 500) == 0
        assert snapshot(db)[1] == ("Q", 3300, 500, 0, 1)


def rehearse(path):
    with closing(sqlite3.connect(path)) as db:
        db.execute("""CREATE TABLE orders (
            id TEXT PRIMARY KEY, goods INTEGER NOT NULL,
            coupon INTEGER NOT NULL, fee INTEGER NOT NULL)""")
        assert old(db, "A", 3200, 300) == 0
        db.execute("ALTER TABLE orders ADD COLUMN rule INTEGER NOT NULL DEFAULT 1")
        assert old(db, "B", 2700, 100) == 400
        assert new(db, "A", 3200, 300) == 0
        assert new(db, "C", 3200, 300) == 400
        before = snapshot(db)
        assert before == [("A", 3200, 300, 0, 1), ("B", 2700, 100, 400, 1),
                          ("C", 3200, 300, 400, 2)]
        report("故障前", before)
        try:
            new(db, "D", 3100, 100, fail=True)
        except ReleaseFault as exc:
            print("停止发布", exc)
        else:
            raise AssertionError("未触发预定故障")
        assert snapshot(db) == before
        report("事务回滚后", snapshot(db))

    with closing(sqlite3.connect(path)) as db:
        assert old(db, "C", 3200, 300) == 400
        assert old(db, "C", 3200, 200) == "CONFLICT"
        assert snapshot(db) == before
        report("切回旧版并重放后", snapshot(db))
        assert old(db, "E", 3200, 300) == 0
        assert snapshot(db) == before + [("E", 3200, 300, 0, 1)]
        report("旧版新增后", snapshot(db))


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("请启用断言运行。")
    check_candidate()
    for g, c, v1, v2 in [(2999, 0, 400, 400), (3000, 0, 0, 0),
                          (3000, 1, 0, 400), (3001, 1, 0, 0), (3002, 1, 0, 0)]:
        assert (quote_v1(g, c), quote_v2(g, c)) == (v1, v2), (g, c)
    with TemporaryDirectory() as tmp:
        rehearse(Path(tmp) / "orders.db")
    positional_insert()
    print("PASS")
