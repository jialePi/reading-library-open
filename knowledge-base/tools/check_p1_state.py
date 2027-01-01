"""M05/M16 账本与 SQLite 自测。会在本机执行指定文件，只检查可信代码。"""

import argparse
from contextlib import closing
from pathlib import Path
import re
import runpy
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory

TOOLS = Path(__file__).resolve().parent


def logs():
    yield [], None
    histories = [
        [("BOOK K1 2", "BOOKED", 1), ("BOOK K2 2", "FULL", 1),
         ("CANCEL K3 K1", "CANCELLED", 3), ("CANCEL K4 K1", "NOT_ACTIVE", 3),
         ("BOOK K5 1", "BOOKED", 2)],
        [("CANCEL A X", "NOT_ACTIVE", 3), ("BOOK B 9", "FULL", 3),
         ("CANCEL C B", "NOT_ACTIVE", 3), ("BOOK D 3", "BOOKED", 0),
         ("BOOK E 1", "FULL", 0), ("CANCEL F D", "CANCELLED", 3)],
        [("BOOK AA 1", "BOOKED", 2), ("BOOK AB 1", "BOOKED", 1),
         ("CANCEL AC AA", "CANCELLED", 2), ("CANCEL AD AB", "CANCELLED", 3)],
    ]
    for log in histories:
        for i, (command, outcome, free) in enumerate(log):
            yield log[:i + 1], None
            bad = log.copy()
            bad[i] = (command, "FULL" if outcome == "BOOKED" else "BOOKED", free)
            yield bad, i + 1
            bad = log.copy()
            bad[i] = (command, outcome, (free + 1) % 4)
            yield bad, i + 1
    yield [("BOOK A 2", "BOOKED", 1), ("CANCEL B A", "CANCELLED", 3),
           ("CANCEL C A", "CANCELLED", 3)], 3
    yield [("BOOK A 1", "FULL", 3), ("BOOK B 1", "FULL", 3)], 1


def require(ok, note):
    if not ok:
        raise SystemExit(f"book 没通过检查。{note}")


def snapshot(db, expected):
    # 从另一连接检查已提交状态，库存和明细都要对上。
    rows = db.execute("SELECT k, qty FROM booking ORDER BY k").fetchall()
    stock = db.execute("SELECT id, free FROM stock").fetchall()
    require(rows == expected and stock == [(1, 3 - sum(q for k, q in expected))],
            f"应保留 {expected!r}，实际明细 {rows!r}，库存 {stock!r}。")


def exercise(book, path, commit):
    with (
        closing(sqlite3.connect(path, isolation_level=None, timeout=0)) as a,
        closing(sqlite3.connect(path, isolation_level=None, timeout=0)) as b,
    ):
        a.executescript("""
            CREATE TABLE stock(id INTEGER PRIMARY KEY, free INTEGER NOT NULL CHECK(free BETWEEN 0 AND 3));
            CREATE TABLE booking(k TEXT PRIMARY KEY NOT NULL, qty INTEGER NOT NULL CHECK(qty BETWEEN 1 AND 9));
            INSERT INTO stock VALUES (1, 3);
        """)
        require(book(a, "K1", 2) == "BOOKED" and not a.in_transaction, "首笔应成功提交。")
        snapshot(b, [("K1", 2)])
        require(book(b, "X", 2) == "FULL" and not b.in_transaction, "整笔拒绝并结束事务。")
        snapshot(a, [("K1", 2)])

        a.execute("""CREATE TRIGGER fail_write AFTER INSERT ON booking WHEN NEW.k='F'
                     BEGIN SELECT RAISE(ABORT, 'write failed'); END""")
        try:
            book(b, "F", 1)
        except sqlite3.IntegrityError as exc:
            require("write failed" in str(exc), "应保留插入失败的原始异常。")
        else:
            require(False, "插入出错时应抛出异常。")
        require(not b.in_transaction, "插入失败后事务仍未结束。")
        snapshot(a, [("K1", 2)])

        # 确定性交错：让 A 持有未提交的最后一席，B 立即尝试写入。
        a.execute("BEGIN IMMEDIATE")
        a.execute("UPDATE stock SET free = free - 1 WHERE id = 1 AND free >= 1")
        a.execute("INSERT INTO booking VALUES ('K2', 1)")
        snapshot(b, [("K1", 2)])
        try:
            book(b, "K3", 1)
        except sqlite3.OperationalError as exc:
            require(exc.sqlite_errorcode == sqlite3.SQLITE_BUSY, "应报告 SQLITE_BUSY。")
        else:
            require(False, "写锁忙时不能直接判为 FULL 或 BOOKED。")
        require(not b.in_transaction, "锁忙后不应遗留事务。")
        a.execute("COMMIT" if commit else "ROLLBACK")
        result = book(b, "K3", 1)
        expected = "FULL" if commit else "BOOKED"
        require(result == expected and not b.in_transaction, f"重试应返回 {expected} 并结束事务。")
        snapshot(a, [("K1", 2), ("K2" if commit else "K3", 1)])


def grade(path):
    sys.path.insert(0, str(TOOLS))
    from check_practice import check

    try:
        functions = runpy.run_path(str(path))
        for count, (log, expected) in enumerate(logs(), 1):
            check(functions, "first_error", (log,), expected)
        print(f"PASS M05 first_error 通过 {count} 组。")
        require(callable(functions.get("book")), "请定义 book(db, key, qty)。")
        with TemporaryDirectory() as folder:
            for commit in (True, False):
                exercise(functions["book"], Path(folder) / f"{commit}.db", commit)
        print("PASS M16 book 通过扣减、拒绝、写入失败回滚及两种最后一席竞争。")
    except EOFError:
        raise SystemExit("请从函数参数读取数据，移除 input()。")
    except SystemExit as exc:
        if exc.code in (None, 0):
            raise SystemExit("程序提前退出，请用 return 返回结果。")
        raise


def run(path, capture=False):
    cmd = [sys.executable, "-I", "-X", "utf8", "-B", __file__, "--worker", str(path)]
    try:
        return subprocess.run(cmd, stdin=subprocess.DEVNULL, timeout=5,
                              capture_output=capture, encoding="utf-8")
    except subprocess.TimeoutExpired:
        raise SystemExit("检查超时，请核对循环及锁忙处理。")


def self_test():
    text = (TOOLS.parent / "answers" / "P1-state.md").read_text(encoding="utf-8")
    blocks = re.findall(r"^```python\n(.*?)^```", text, re.S | re.M)
    if len(blocks) != 1:
        raise SystemExit("P1-state 答案页应有一个独立 Python 代码块。")
    mistakes = [
        ("first_error", "log", "return None"),
        ("first_error", "log", "return original(log) if len(log) < 2 else None"),
        ("book", "db, key, qty", "return 'BOOKED'"),
        ("book", "db, key, qty", "try: return original(db, key, qty)\n    except Exception: return 'FULL'"),
        ("book", "db, key, qty", "import sqlite3\n    try: return original(db, key, qty)\n    except sqlite3.OperationalError: return 'FULL'"),
    ]
    with TemporaryDirectory() as folder:
        path = Path(folder) / "state.py"
        path.write_text(blocks[0], encoding="utf-8")
        result = run(path, capture=True)
        if result.returncode or "PASS M16" not in result.stdout:
            raise SystemExit(f"参考实现未通过。{result.stdout}{result.stderr}")
        print(result.stdout.strip())
        for name, args, body in mistakes:
            source = blocks[0] + f"\noriginal = {name}\ndef {name}({args}):\n    {body}\n"
            path.write_text(source, encoding="utf-8")
            result = run(path, capture=True)
            if not result.returncode or name not in result.stderr:
                raise SystemExit(f"未识别 {name} 错例。{result.stderr}")
    print(f"PASS 检出 {len(mistakes)} 个错例。")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    choice = parser.add_mutually_exclusive_group(required=True)
    choice.add_argument("practice", nargs="?", type=Path, help="本机作答文件，如 state.py")
    choice.add_argument("--self-test", action="store_true", help="核对参考实现和错例")
    parser.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.self_test:
        self_test()
    elif not args.practice.is_file():
        parser.error(f"找不到 {args.practice}，请检查当前目录。")
    elif args.worker:
        grade(args.practice)
    else:
        return run(args.practice).returncode


if __name__ == "__main__":
    sys.exit(main())
