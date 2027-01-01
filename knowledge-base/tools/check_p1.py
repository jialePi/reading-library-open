"""P1 local booking lab. Run only your own trusted Python submissions."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
import re
import runpy
import sqlite3
import sys
from tempfile import TemporaryDirectory
from threading import Barrier

KB = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KB / "examples" / "p1"))
import lab


def reference(folder):
    page = (KB / "answers" / "P1.md").read_text(encoding="utf-8")
    source, = re.findall(r"^```python\n(.*?)^```", page, re.M | re.S)
    path = Path(folder) / "reference.py"
    path.write_text(source, encoding="utf-8")
    return path


def require(condition, message):
    if not condition:
        raise ValueError(message)


def audit(source, sink):
    with closing(lab.connect(source)) as db, closing(lab.connect(sink)) as display:
        free, = db.execute("SELECT free FROM stock").fetchone()
        shown, = display.execute("SELECT free FROM stock").fetchone()
        live = dict(db.execute("SELECT id,n FROM live"))
        receipts = dict(db.execute("SELECT id,result FROM receipts"))
        events = {k: (d, sent) for k, d, sent in db.execute("SELECT id,delta,sent FROM outbox")}
        applied = dict(display.execute("SELECT id,delta FROM applied"))
        require(free + sum(live.values()) == 3, "活跃预约与余量不守恒")
        require(free == 3 + sum(d for d, sent in events.values()), "主库事件与库存不符")
        require(shown == 3 + sum(applied.values()), "显示端去重记录与余量不符")
        for key, delta in applied.items():
            require(key in events and events[key][0] == delta, f"{key} 显示端事件与主库不符")
        require(all(not sent or k in applied for k, (d, sent) in events.items()),
                "显示端未收到事件，发送端却标记成功")
    return free, shown, live, receipts, events


def step(source, sink, path, accept, text):
    if text in ("sync", "drop"):
        reply = lab.relay(source, sink, accept, lose_ack=text == "drop")
        code = None
    else:
        fault = None
        if text.startswith(("before ", "after ")):
            fault, text = text.split(" ", 1)
        reply, code = lab.request(source, path, (text + "\n").encode("utf-8"), fault)
    return reply, code, audit(source, sink)


def describe(text, observation):
    reply, code, (free, shown, live, receipts, events) = observation
    pending = [k for k, (_, sent) in events.items() if not sent]
    print(f"{text:21} → {reply:10} | 主库 {free}  显示 {shown}  活跃 {live}  待发 {pending}"
          + (f"  子进程退出 {code}" if code else ""))


def rehearse(path, *, verbose=False):
    accept = runpy.run_path(str(path))["accept"]
    trace = []
    # Repeated requests cross real process boundaries. The client sees no exit code.
    script = [
        ("before BOOK A 2", "UNKNOWN", 71, 3, 3),
        ("STATUS A", "ABSENT", 0, 3, 3),
        ("after BOOK A 2", "UNKNOWN", 72, 1, 3),
        ("STATUS A", "BOOKED", 0, 1, 3),
        ("BOOK A 2", "BOOKED", 0, 1, 3),
        ("BOOK A 1", "CONFLICT", 0, 1, 3),
        ("drop", "UNKNOWN", None, 1, 1),
        ("sync", "ACK", None, 1, 1),
        ("BOOK B 2", "FULL", 0, 1, 1),
        ("after CANCEL C A", "UNKNOWN", 72, 3, 1),
        ("CANCEL C A", "CANCELLED", 0, 3, 1),
        ("CANCEL D A", "NOT_ACTIVE", 0, 3, 1),
        ("BOOK B 2", "FULL", 0, 3, 1),
        ("BOOK A 2", "BOOKED", 0, 3, 1),
        ("sync", "ACK", None, 3, 3),
        ("sync", "EMPTY", None, 3, 3),
    ]
    with TemporaryDirectory() as folder:
        source, sink = lab.setup(folder)
        for text, reply, code, free, shown in script:
            obs = step(source, sink, path, accept, text)
            _, _, live, _, events = obs[2]
            trace.append(dict(command=text, reply=obs[0], exit=obs[1], free=obs[2][0],
                              shown=obs[2][1], live=live,
                              pending=[k for k, (_, sent) in events.items() if not sent]))
            if verbose:
                describe(text, obs)
            require(obs[:2] == (reply, code) and obs[2][:2] == (free, shown),
                    f"{text} 预期 {reply}，退出 {code}，主库 {free} 显示 {shown}，实际 {obs}")
            if text == "drop":
                require(obs[2][4] == {"A": (-2, 0)}, "确认丢失时，发送端应保留未确认事件")
        require(audit(source, sink) == (3, 3, {},
                {"A": "BOOKED", "B": "FULL", "C": "CANCELLED", "D": "NOT_ACTIVE"},
                {"A": (-2, 1), "C": (2, 1)}), "最终回执、活跃预约或事件不符")
    return trace


def contest(handle):
    """Start two calls together, without assuming which SQLite writer wins."""
    with TemporaryDirectory() as folder:
        source, sink = lab.setup(folder)

        def pair(one, two):
            ready = Barrier(2, timeout=5)

            def write(command):
                with closing(lab.connect(source)) as db:
                    ready.wait()
                    return handle(db, command, lambda: None)

            with ThreadPoolExecutor(max_workers=2) as pool:
                replies = list(pool.map(write, (one, two)))
            return replies

        require(pair("BOOK A 2", "BOOK A 2") == ["BOOKED", "BOOKED"],
                "并发重放同一编号应返回同一回执")
        require(audit(source, sink)[2] == {"A": 2}, "同键重放只能扣一次")
        replies = pair("BOOK B 1", "BOOK C 1")
        require(sorted(replies) == ["BOOKED", "FULL"], "最后一席必须恰有一人成功")
        winner = ("B", "C")[replies.index("BOOKED")]
        require(audit(source, sink)[2] == {"A": 2, winner: 1}, "抢座结果与活跃表不一致")
        require(sorted(pair("CANCEL D A", "CANCEL E A")) == ["CANCELLED", "NOT_ACTIVE"],
                "对一笔预约的并发取消只能返还一次")
        free, _, live, receipts, events = audit(source, sink)
        require(free == 2 and live == {winner: 1} and len(receipts) == 5 and len(events) == 3,
                "并发运行后应剩 2 席、5 条回执、3 个事件")


def exercise(path):
    work = runpy.run_path(str(path))
    handle, accept = work["handle"], work["accept"]
    with TemporaryDirectory() as folder:
        source, sink = lab.setup(folder)
        with closing(lab.connect(source)) as db:
            def call(command, expected, *, new=False):
                stages = []

                def staged():
                    if new:
                        token = command.split()[1]
                        receipt = db.execute("SELECT body,result FROM receipts WHERE id=?", (token,)).fetchone()
                        require(receipt == (command, expected), "staged 前必须写入完整回执")
                        pending = db.execute("SELECT sent FROM outbox WHERE id=?", (token,)).fetchone()
                        changed = expected in ("BOOKED", "CANCELLED")
                        require(pending == ((0,) if changed else None), "检查库存变化和待发事件的对应关系")
                    stages.append(db.in_transaction)

                result = handle(db, command, staged)
                require(result == expected, f"{command!r} 应返回 {expected}，得到 {result!r}")
                require(stages == ([True] if new else []) and not db.in_transaction,
                        f"{command!r} 核对 staged 调用时机和事务边界")
                audit(source, sink)

            for bad in ("", "BOOK  X 1", "book X 1", "BOOK X 0", "BOOK X 01", "BOOK X 10",
                        "BOOK X １", "BOOK A12345678 1", "BOOK a 1", "CANCEL C", "STATUS 1"):
                call(bad, "INVALID")
            call("STATUS X", "ABSENT")
            require(audit(source, sink) == (3, 3, {}, {}, {}), "无效请求和查询不能写入")
            # Fail the event write, then try the same request again on this connection.
            db.execute("""CREATE TEMP TRIGGER stop BEFORE INSERT ON outbox
                          BEGIN SELECT RAISE(ABORT, 'event write failed'); END""")
            try:
                handle(db, "BOOK X 3", lambda: None)
            except sqlite3.IntegrityError as exc:
                require("event write failed" in str(exc), "仅应触发指定的写失败")
            else:
                raise ValueError("请传播事件写入异常")
            require(not db.in_transaction and audit(source, sink) == (3, 3, {}, {}, {}),
                    "事件写失败必须回滚整笔预约")
            db.execute("DROP TRIGGER stop")
            call("CANCEL N X", "NOT_ACTIVE", new=True)
            call("BOOK X 3", "BOOKED", new=True)
            call("CANCEL N X", "NOT_ACTIVE")
            call("CANCEL X X", "CONFLICT")
            call("CANCEL Y X", "CANCELLED", new=True)
            call("CANCEL Y Z", "CONFLICT")
            call("BOOK A1234567 9", "FULL", new=True)
            call("STATUS Y", "CANCELLED")
            call("STATUS A1234567", "FULL")
        with closing(lab.connect(sink)) as db:
            db.execute("""CREATE TEMP TRIGGER fail_display BEFORE UPDATE ON stock
                          BEGIN SELECT RAISE(ABORT, 'display failed'); END""")
            try:
                accept(db, "X", -3)
            except sqlite3.IntegrityError as exc:
                require("display failed" in str(exc), "请检查显示端库存更新")
            else:
                raise ValueError("请传播显示端写入异常")
            require(not db.in_transaction and not db.execute("SELECT 1 FROM applied").fetchone()
                    and audit(source, sink)[1] == 3, "显示失败时去重和余量必须一起回滚")
            db.execute("DROP TRIGGER fail_display")
            accept(db, "X", -3)
            accept(db, "X", -3)
            try:
                accept(db, "X", 1)
            except ValueError:
                pass
            else:
                raise ValueError("同事件号不同增量应抛 ValueError")
            require(not db.in_transaction and audit(source, sink)[1] == 0, "冲突不能改写显示端")
        for expected in ("ACK", "ACK", "EMPTY"):
            require(lab.relay(source, sink, accept) == expected, "检查事件投递次序")
        require(audit(source, sink)[:3] == (3, 3, {}), "恢复后的两库状态有误")
    contest(handle)


def play(path):
    accept = runpy.run_path(str(path))["accept"]
    with TemporaryDirectory() as folder:
        source, sink = lab.setup(folder)
        print("输入 BOOK A 2、CANCEL C A、STATUS A、sync 或 drop。")
        print("新写请求前加 before 或 after 可模拟进程退出。quit 退出并清理临时两库。")
        while True:
            try:
                text = input("> ")
            except EOFError:
                break
            if text == "quit":
                break
            describe(text, step(source, sink, path, accept, text))


def main():
    cli = argparse.ArgumentParser(description="P1 本机预约实验。只运行自己的可信作答。")
    choice = cli.add_mutually_exclusive_group(required=True)
    choice.add_argument("submission", type=Path, nargs="?")
    choice.add_argument("--demo", action="store_true", help="展示参考实现的故障轨迹")
    cli.add_argument("--play", action="store_true", help="手动向临时服务发送请求")
    args = cli.parse_args()
    with TemporaryDirectory() as folder:
        path = reference(folder) if args.demo else args.submission.resolve()
        if args.play:
            play(path)
            return
        exercise(path)
        rehearse(path, verbose=True)
        print("PASS 输入、两端写失败回滚、并发争用、回执、进程恢复与两库投递。还需提交独立测试和解释。")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, OSError, sqlite3.Error, RuntimeError) as exc:
        raise SystemExit(f"P1 检查失败：{exc}")
