"""A deterministic two-publisher schedule for P1 and lecture 133.

Only the trusted P1 reference is executed. The two processes must read the
same unsent row before either can deliver it. Neither sends an acknowledgement.
"""
from contextlib import closing
import multiprocessing
import os
from pathlib import Path
import platform
import runpy
import sqlite3
from tempfile import TemporaryDirectory

from project_checks import block, need, fails
from check_p1 import audit
from p1 import lab
import order_message_handoff as orders


def apply_bad(db, event_id, delta):
    # Counterexample: ignoring the duplicate insert does not skip the next line.
    with db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("INSERT OR IGNORE INTO applied VALUES (?,?)", (event_id, delta))
        db.execute("UPDATE stock SET free=free+?", (delta,))


def publisher(control, mode, source, sink, reference):
    if mode == "orders":
        with closing(orders.order_database(source)) as db:
            event = orders.event_for(db, "K")
    else:
        with closing(lab.connect(source)) as db:
            event = db.execute("SELECT id,delta FROM outbox WHERE sent=0 ORDER BY rowid LIMIT 1").fetchone()

    control.send(event)
    need(control.poll(15) and control.recv() == "send", "未收到两端已准备的信号")
    if mode == "orders":
        with closing(orders.receiver_database(sink)) as db:
            result = orders.receive(db, event["event_id"], event["request_key"], event["amount"])
    else:
        accept = apply_bad if mode == "bad" else runpy.run_path(str(reference))["accept"]
        with closing(lab.connect(sink)) as db:
            accept(db, *event)
            need(not db.in_transaction, "显示端未提交")
        result = "accepted"

    # Only the test observer sees this diagnostic. The source learns nothing.
    control.send(result)
    control.close()
    os._exit(72)


def race(mode, source, sink, expected, reference=None):
    ctx = multiprocessing.get_context("spawn")
    children = []

    def read(pipe):
        need(pipe.poll(15), f"{mode} 子进程没有按时回复")
        try:
            return pipe.recv()
        except EOFError as exc:
            raise RuntimeError(f"{mode} 子进程在报告状态前退出") from exc

    try:
        for _ in range(2):
            parent, child = ctx.Pipe()
            process = ctx.Process(target=publisher, args=(child, mode, source, sink, reference))
            process.start()
            child.close()
            children.append((process, parent))
        selected = [read(pipe) for _, pipe in children]
        need(selected == [expected, expected], f"两个发布者必须先取得同一条待发事件，得到 {selected}")
        for _, pipe in children:
            pipe.send("send")
        replies = sorted(read(pipe) for _, pipe in children)
        for process, _ in children:
            process.join(15)
            need(process.exitcode == 72, f"预期提交后退出 72，实得 {process.exitcode}")
        return replies
    finally:
        for process, pipe in children:
            pipe.close()
            if process.is_alive():
                process.terminate()
            process.join()
            process.close()


def booking(folder, mode):
    source, sink = lab.setup(folder)
    reference = Path(folder) / "answer.py"
    reference.write_text(block("P1"), encoding="utf-8")
    work = runpy.run_path(str(reference))
    with closing(lab.connect(source)) as db:
        for command in ("BOOK A 1", "BOOK B 1"):
            need(work["handle"](db, command, lambda: None) == "BOOKED", command)
    need(audit(source, sink)[:2] == (1, 3), "预约后应有两条待发事件")
    need(race(mode, source, sink, ("A", -1), reference) == ["accepted"] * 2, "未完成两次投递")

    with closing(lab.connect(sink)) as db, closing(lab.connect(source)) as src:
        free = src.execute("SELECT free FROM stock").fetchone()[0]
        shown = db.execute("SELECT free FROM stock").fetchone()[0]
        need(src.execute("SELECT id,sent FROM outbox ORDER BY rowid").fetchall() == [("A", 0), ("B", 0)],
             "两个发布者都在确认前退出，主库不应标记成功")
        need(db.execute("SELECT id,delta FROM applied").fetchall() == [("A", -1)], "显示端应仅有 A 的记录")
        need((free, shown) == (1, 1 if mode == "bad" else 2), "故障对照失效")
        print(mode, "两人各发 A 一次，退出码均为 72，主库/屏幕", free, shown, "已应用记录 A，待发 A、B")
    if mode == "bad":
        fails(audit, source, sink)
        return

    # Resume in insertion order, with a budget of two deliveries plus an empty poll.
    with closing(lab.connect(sink)) as db:
        fails(work["accept"], db, "A", -2)
    need(audit(source, sink)[:2] == (1, 2), "同号不同增量不得改变显示")
    for status, shown, sent in (("ACK", 2, (1, 0)), ("ACK", 1, (1, 1)), ("EMPTY", 1, (1, 1))):
        result = lab.relay(source, sink, work["accept"])
        free, display, _, _, events = audit(source, sink)
        flags = (events["A"][1], events["B"][1])
        need((result, free, display, flags) == (status, 1, shown, sent), f"恢复轨迹有误 {result} {events}")
        print("恢复", result, "主库/屏幕", free, display, "A、B 确认位", flags)


def reconcile(order, receiver):
    """Read-only reconciliation for the single K fixture, with publishers stopped."""
    request = order.execute("SELECT key,amount,state FROM requests").fetchall()
    sent = order.execute("SELECT event_id,request_key,amount,sent FROM outbox").fetchall()
    inbox = receiver.execute("SELECT event_id,request_key,amount FROM inbox").fetchall()
    charges = receiver.execute("SELECT request_key,amount FROM charges").fetchall()
    if len(request) != 1 or len(sent) != 1:
        return "review"
    key, amount, state = request[0]
    event = ("event:" + key, key, amount)
    if sent[0][:3] != event:
        return "review"
    pending = state == "PENDING" and sent[0][3] == 0
    complete = state == "CONFIRMED" and sent[0][3] == 1
    if pending and not inbox and not charges:
        return "pending"
    if inbox == [event] and charges == [(key, amount)]:
        if pending:
            return "lost_ack"
        if complete:
            return "matched"
    return "review"


def ledger(folder):
    source, sink = Path(folder) / "orders.db", Path(folder) / "receiver.db"
    with closing(orders.order_database(source)) as db, closing(orders.receiver_database(sink)) as receiver:
        orders.submit(db, "K", 25)
        need(reconcile(db, receiver) == "pending", "空收件箱应等待投递")
    event = {"event_id": "event:K", "request_key": "K", "amount": 25, "sent": False}
    replies = race("orders", source, sink, event)
    need(replies == ["applied", "duplicate"], f"期望一次入账和一次同参重放，得到 {replies}")
    with closing(orders.order_database(source)) as db, closing(orders.receiver_database(sink)) as receiver:
        need(reconcile(db, receiver) == "lost_ack", "重开后应查到待确认的既有入账")
        fails(orders.receive, receiver, "event:K", "K", 26)
        need(orders.deliver(db, receiver, "K") == "confirmed", "重投未获确认")
        need(reconcile(db, receiver) == "matched", "恢复后两边未对平")
        # Change only an amount, leaving row counts intact.
        with receiver:
            receiver.execute("UPDATE charges SET amount=26 WHERE request_key='K'")
        need(reconcile(db, receiver) == "review", "漏检同号异额")
    print("K/25", *replies, "pending → lost_ack → matched，故意把实收改成 26 → review")


if __name__ == "__main__":
    print(platform.system(), platform.machine(), "Python", platform.python_version(), "SQLite", sqlite3.sqlite_version)
    for scenario in ("bad", "guarded"):
        with TemporaryDirectory() as directory:
            booking(directory, scenario)
    with TemporaryDirectory() as directory:
        ledger(directory)
    print("PASS 双发布者、确认丢失、顺序恢复与逐笔对账")
