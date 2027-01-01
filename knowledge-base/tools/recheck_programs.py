"""四课的小型对照实验。只读随库示例，数据库和事件记录都留在内存里。"""
from collections import Counter, deque
from contextlib import closing
from itertools import product
from pathlib import Path
import runpy
import sqlite3


def check_tickets():
    path = Path(__file__).resolve().parents[1] / "examples" / "ticket_queue.py"
    process = runpy.run_path(str(path))["process_tickets"]
    # 原有工单最终都会获服务。先取走至多一张，再按空位数切开新工单。
    cases = 0
    for capacity in (1, 2, 3):
        for size, count in product(range(capacity + 1), range(4)):
            free = capacity - max(0, size - 1)
            for names in product("AB", repeat=size + count):
                old, new = list(names[:size]), list(names[size:])
                expected = (old + new[:free], new[free:])
                actual = process(old, new, capacity)
                assert actual == expected
                assert old == list(names[:size]) and new == list(names[size:])
                cases += 1

    served, rejected = process(["A", "B"], ["C", "D"], 2)
    assert (served, rejected) == (["A", "B", "C"], ["D"])
    log = deque(["B", "C"], maxlen=2)
    log.append("D")
    assert list(log) == ["C", "D"]
    print(f"工单　服务 {served}，拒绝 {rejected}。若只留最近两条日志，则为 {list(log)}。核对 {cases} 组。")


def check_objects():
    yesterday = [[10], [25]]
    alias = yesterday
    today = yesterday.copy()
    assert alias is yesterday and today is not yesterday and today[0] is yesterday[0]
    today[0].append(5)
    today.append([30])
    assert yesterday == [[10, 5], [25]] and today == [[10, 5], [25], [30]]
    print(f"浅拷贝　昨天 {yesterday}，今天 {today}。")

    it = iter([1, 2, 3])
    first, rest, again = next(it), list(it), list(it)
    assert (first, rest, again) == (1, [2, 3], [])
    events = []

    def readings():
        try:
            events.append("开始")
            yield 10
            events.append("继续")
            yield 25
        finally:
            events.append("清理")

    gen = readings()
    assert events == []
    value = next(gen)
    assert value == 10 and events == ["开始"]
    gen.close()
    assert events == ["开始", "清理"]
    print(f"迭代　依次得到 {first}、{rest}、{again}。生成器产出 {value} 后关闭，记录 {events}。")


def check_refactor():
    def original(raw, sink):
        n = int(raw)
        if not 1 <= n <= 100:
            raise ValueError("数量越界")
        total = n * 125
        if n >= 10:
            total = total * 9 // 10
        sink("保存", total)
        sink("通知", total)
        return total

    def parse(raw):
        n = int(raw)
        if not 1 <= n <= 100:
            raise ValueError("数量越界")
        return n

    def amount(n):
        return 125 * n if n < 10 else 125 * n * 9 // 10

    def refactored(raw, sink):
        total = amount(parse(raw))
        sink("保存", total)
        sink("通知", total)
        return total

    def observe(order, raw, fail):
        attempted, done = [], []

        def sink(action, cents):
            attempted.append((action, cents))
            if action == fail:
                raise RuntimeError(action)
            done.append((action, cents))

        try:
            result = order(raw, sink)
        except (ValueError, RuntimeError) as error:
            result = (type(error), str(error))
        return result, attempted, done

    inputs = ["0", "1", "9", "10", "11", "100", "101", " 10 ", "+10", "010", "1.0"]
    for raw in inputs:
        for fail in (None, "保存", "通知"):
            before = observe(original, raw, fail)
            after = observe(refactored, raw, fail)
            assert before == after
            if raw in {"0", "101", "1.0"}:
                error, attempts, done = after
                assert error[0] is ValueError and attempts == done == []

    assert [amount(n) for n in (9, 10, 11)] == [1125, 1125, 1237]
    per_item = (125 * 9 // 10) * 11
    assert per_item == 1232
    calls = [("保存", 1237), ("通知", 1237)]
    assert observe(refactored, "11", None) == (1237, calls, calls)
    assert observe(refactored, "11", "保存") == ((RuntimeError, "保存"), calls[:1], [])
    failed = observe(refactored, "11", "通知")
    assert failed == ((RuntimeError, "通知"), calls, calls[:1])
    print(f"重构　核对 {len(inputs) * 3} 组。11 件整单 {amount(11)} 分，逐件 {per_item} 分。"
          f"通知失败时已完成 {failed[2]}。")


def check_boundaries():
    amounts = [4999, 5000, 5001]
    different = [n for n in amounts if (n >= 5000) != (n > 5000)]
    assert different == [5000]
    items = [2, 1, 2]
    wrong = sorted(set(items))
    assert wrong == sorted(wrong) and Counter(wrong) != Counter(items)
    print(f"测试边界　只有 {different[0]} 分能区分两种判断。{wrong} 虽有序，却漏掉了一个 2。")


class Fake:
    def __init__(self):
        self.saved = self.pending = (5, ())

    def hold(self, qty):
        stock, holds = self.pending
        if stock < qty:
            return False
        self.pending = (stock - qty, holds + (qty,))
        return True

    def commit(self):
        self.saved = self.pending

    def rollback(self):
        self.pending = self.saved


class Inventory:
    def __init__(self, db):
        self.db = db
        db.executescript("""
            CREATE TABLE stock(qty INTEGER NOT NULL);
            CREATE TABLE holds(qty INTEGER NOT NULL);
            INSERT INTO stock VALUES (5);
        """)

    def hold(self, qty):
        self.db.execute("BEGIN")
        changed = self.db.execute("UPDATE stock SET qty=qty-? WHERE qty>=?", (qty, qty))
        if not changed.rowcount:
            return False
        self.db.execute("INSERT INTO holds VALUES (?)", (qty,))
        return True

    def commit(self):
        self.db.commit()

    def rollback(self):
        self.db.rollback()

    @property
    def saved(self):
        stock = self.db.execute("SELECT qty FROM stock").fetchone()[0]
        holds = tuple(row[0] for row in self.db.execute("SELECT qty FROM holds ORDER BY rowid"))
        return stock, holds


def reserve(unit, qty, fail=False):
    """一笔预留由服务层决定提交。失败点在扣库存和写预留之后。"""
    if qty <= 0:
        return "拒绝"
    try:
        if not unit.hold(qty):
            unit.rollback()
            return "拒绝"
        if fail:
            raise RuntimeError("模拟提交前异常")
        unit.commit()
        return "成功"
    except Exception:
        unit.rollback()
        raise


def check_inventory():
    with closing(sqlite3.connect(":memory:", isolation_level=None)) as db:
        for unit in (Fake(), Inventory(db)):
            for qty in (-1, 0, 6):
                result = reserve(unit, qty)
                assert result == "拒绝" and unit.saved == (5, ())
            try:
                reserve(unit, 3, fail=True)
            except RuntimeError as error:
                assert str(error) == "模拟提交前异常"
            else:
                raise AssertionError("未触发预期异常")
            rolled_back = unit.saved
            assert rolled_back == (5, ()) and not db.in_transaction
            result = reserve(unit, 3)
            assert result == "成功" and unit.saved == (2, (3,)) and not db.in_transaction
            name = "内存替身" if isinstance(unit, Fake) else "SQLite"
            print(f"库存　{name} 异常回滚后 {rolled_back}，成功提交后 {unit.saved}。")
            result = reserve(unit, 2)
            assert result == "成功" and unit.saved == (0, (3, 2))
            result = reserve(unit, 1)
            assert result == "拒绝" and unit.saved == (0, (3, 2)) and not db.in_transaction


if __name__ == "__main__":
    check_tickets()
    check_objects()
    check_refactor()
    check_boundaries()
    check_inventory()
