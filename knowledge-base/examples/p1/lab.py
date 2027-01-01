"""One-shot loopback workers and two local SQLite files for the P1 classroom lab."""

from contextlib import closing
from multiprocessing import get_context
import os
from pathlib import Path
import runpy
import socket
import sqlite3


def connect(path):
    return sqlite3.connect(path, isolation_level=None, timeout=4)


def setup(folder):
    """The caller supplies a fresh temporary directory."""
    source, sink = Path(folder) / "room.db", Path(folder) / "display.db"
    for path in (source, sink):
        with closing(connect(path)) as db:
            db.executescript("""
                CREATE TABLE stock(free INTEGER NOT NULL CHECK(free BETWEEN 0 AND 3));
                INSERT INTO stock VALUES(3);
            """)
    with closing(connect(source)) as db:
        db.executescript("""
            CREATE TABLE live(id TEXT PRIMARY KEY, n INTEGER NOT NULL CHECK(n BETWEEN 1 AND 3));
            CREATE TABLE receipts(id TEXT PRIMARY KEY, body TEXT NOT NULL, result TEXT NOT NULL);
            CREATE TABLE outbox(id TEXT PRIMARY KEY, delta INTEGER NOT NULL,
                                sent INTEGER NOT NULL DEFAULT 0 CHECK(sent IN (0,1)));
        """)
    with closing(connect(sink)) as db:
        db.execute("CREATE TABLE applied(id TEXT PRIMARY KEY, delta INTEGER NOT NULL)")
    return source, sink


def relay(source, sink, accept, *, lose_ack=False):
    """Send one message in insertion order. Only one relay is active in this lab."""
    with closing(connect(source)) as db:
        event = db.execute("SELECT id, delta FROM outbox WHERE sent=0 ORDER BY rowid LIMIT 1").fetchone()
        if event is None:
            return "EMPTY"
        with closing(connect(sink)) as display:
            accept(display, *event)
            if display.in_transaction:
                raise ValueError("接收端尚未结束事务")
        if lose_ack:
            return "UNKNOWN"
        db.execute("UPDATE outbox SET sent=1 WHERE id=?", (event[0],))
        return "ACK"


def _serve(port, path, submission, fault):
    # This function runs only in a disposable child. One connection, one command.
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        listener.listen(1)
        listener.settimeout(6)
        port.send(listener.getsockname()[1])
        port.close()
        client, _ = listener.accept()
        with client:
            client.settimeout(6)
            with client.makefile("rb") as stream:
                line = stream.read(33)  # The sender half-closes after its request.
            result = "INVALID"
            if len(line) <= 32 and line.endswith(b"\n") and line.count(b"\n") == 1 and line.isascii():
                def staged():
                    if fault == "before":
                        os._exit(71)  # Simulate process loss with an open transaction.

                handle = runpy.run_path(str(submission))["handle"]
                with closing(connect(path)) as db:
                    result = handle(db, line[:-1].decode("ascii"), staged)
                    if db.in_transaction:
                        raise ValueError("handle 返回时事务仍未结束")
                    if fault == "after":
                        os._exit(72)  # No reply is sent after the commit.
            client.sendall((result + "\n").encode("ascii"))


def request(path, submission, line, fault=None):
    """Use a new process and TCP connection. Exit codes are observer evidence only."""
    if fault not in (None, "before", "after"):
        raise ValueError("未知故障点")
    ctx = get_context("spawn")
    reader, writer = ctx.Pipe(duplex=False)
    child = ctx.Process(target=_serve, args=(writer, path, submission, fault))
    child.start()
    writer.close()
    try:
        if not reader.poll(8):
            raise TimeoutError("本地服务未能在限时内启动")
        with socket.create_connection(("127.0.0.1", reader.recv()), timeout=8) as client:
            client.sendall(line)
            client.shutdown(socket.SHUT_WR)
            with client.makefile("rb") as reply:
                data = reply.read(64)
        child.join(8)
        if child.exitcode not in (0, 71, 72):
            raise RuntimeError(f"服务异常退出 {child.exitcode}")
        if not data:
            return "UNKNOWN", child.exitcode
        if not data.endswith(b"\n") or data.count(b"\n") != 1:
            raise ValueError("回复格式错误")
        return data[:-1].decode("ascii"), child.exitcode
    finally:
        reader.close()
        if child.is_alive():
            child.kill()
        child.join()
        child.close()
