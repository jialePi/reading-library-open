"""Verify the reservation database teaching workflow with the local SQLite runtime."""

from pathlib import Path
import sqlite3
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "examples"))
from reservation_db import connect, create_schema, reserve, summary


def expect_error(error_type, operation) -> None:
    try:
        operation()
    except error_type:
        return
    raise AssertionError(f"expected {error_type.__name__}")


with TemporaryDirectory() as temporary:
    database = str(Path(temporary) / "example.sqlite")
    conn = connect(database)
    create_schema(conn)
    conn.execute("INSERT INTO books VALUES (?, ?, ?)", (1, "算法入门", 2))
    conn.execute("INSERT INTO books VALUES (?, ?, ?)", (2, "系统入门", 1))

    assert summary(conn) == [(1, "算法入门", 2, 0), (2, "系统入门", 1, 0)]
    reserve(conn, "request-1", 1, 1)
    assert summary(conn) == [(1, "算法入门", 1, 1), (2, "系统入门", 1, 0)]

    before = summary(conn)
    expect_error(sqlite3.IntegrityError, lambda: reserve(conn, "request-1", 1, 1))
    assert summary(conn) == before  # UPDATE before failed INSERT was rolled back.

    expect_error(ValueError, lambda: reserve(conn, "request-2", 1, 2))
    assert summary(conn) == before
    expect_error(ValueError, lambda: reserve(conn, "request-2", 1, 0))
    assert summary(conn) == before

    expect_error(
        sqlite3.IntegrityError,
        lambda: conn.execute("INSERT INTO reservations VALUES (?, ?, ?)", ("bad-fk", 999, 1)),
    )
    assert summary(conn) == before

    unusual_key = "r'); DROP TABLE books; --"
    reserve(conn, unusual_key, 2, 1)
    assert conn.execute("SELECT request_id FROM reservations WHERE book_id=2").fetchone()[0] == unusual_key
    assert summary(conn) == [(1, "算法入门", 1, 1), (2, "系统入门", 0, 1)]

    conn.close()
    reopened = connect(database)
    assert summary(reopened) == [(1, "算法入门", 1, 1), (2, "系统入门", 0, 1)]
    reopened.close()

print(f"reservation workflow passed on Python {sys.version.split()[0]}, SQLite {sqlite3.sqlite_version}")
print("checked success, duplicate-key rollback, insufficient stock, invalid quantity, foreign key, parameter binding, reopen")
