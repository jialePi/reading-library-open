"""Two SQLite connections, visible commit, busy retry and ambiguous reply simulation."""
from pathlib import Path
from tempfile import TemporaryDirectory
import sqlite3
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'examples'))
from reservation_db import connect, create_schema, reserve_or_get, summary


def expect(error_type, operation):
    try:
        operation()
    except error_type as exc:
        return exc
    raise AssertionError(f'expected {error_type.__name__}')


with TemporaryDirectory() as temporary:
    database = str(Path(temporary) / 'overlap.sqlite')
    a, b = connect(database), connect(database)
    create_schema(a)
    a.execute('INSERT INTO books VALUES (1, ?, 1)', ('算法入门',))
    b.execute('PRAGMA busy_timeout = 0')  # deterministic immediate busy instead of a wait

    # A stages exactly the two writes of the reservation workflow, then pauses.
    a.execute('BEGIN IMMEDIATE')
    assert a.execute('UPDATE books SET stock=stock-1 WHERE book_id=1 AND stock>=1').rowcount == 1
    a.execute('INSERT INTO reservations VALUES (?, 1, 1)', ('rA',))
    assert summary(a) == [(1, '算法入门', 0, 1)]
    assert summary(b) == [(1, '算法入门', 1, 0)]  # B cannot see partial A writes.
    busy = expect(sqlite3.OperationalError, lambda: reserve_or_get(b, 'rB', 1, 1))
    assert busy.sqlite_errorcode == sqlite3.SQLITE_BUSY
    assert not b.in_transaction
    a.execute('COMMIT')
    assert summary(b) == [(1, '算法入门', 0, 1)]

    # After a full retry, stale stock expectations cannot produce another reservation.
    expect(ValueError, lambda: reserve_or_get(b, 'rB', 1, 1))
    assert not b.in_transaction
    assert reserve_or_get(b, 'rA', 1, 1) == ('existing', 1, 1)
    assert summary(b) == [(1, '算法入门', 0, 1)]
    a.close(); b.close()
    reopened = connect(database)
    assert summary(reopened) == [(1, '算法入门', 0, 1)]
    assert reopened.execute('SELECT request_id, book_id, qty FROM reservations').fetchall() == [('rA', 1, 1)]
    reopened.close()

    # The COMMIT succeeds, but the caller does not receive/use the result.
    database2 = str(Path(temporary) / 'ack_lost.sqlite')
    first = connect(database2)
    create_schema(first)
    first.execute('INSERT INTO books VALUES (1, ?, 2)', ('系统入门',))
    reserve_or_get(first, 'same', 1, 1)  # response deliberately discarded
    first.close()
    retry = connect(database2)
    assert reserve_or_get(retry, 'same', 1, 1) == ('existing', 1, 1)
    expect(ValueError, lambda: reserve_or_get(retry, 'same', 1, 2))
    assert not retry.in_transaction
    assert summary(retry) == [(1, '系统入门', 1, 1)]
    assert reserve_or_get(retry, 'new', 1, 1) == ('created', 1, 1)
    assert summary(retry) == [(1, '系统入门', 0, 2)]
    retry.close()

    # A write that is rolled back must be absent from a fresh connection.
    database3 = str(Path(temporary) / 'rolled_back.sqlite')
    x, y = connect(database3), connect(database3)
    create_schema(x)
    x.execute('INSERT INTO books VALUES (1, ?, 1)', ('数据库入门',))
    x.execute('BEGIN IMMEDIATE')
    x.execute('UPDATE books SET stock=0 WHERE book_id=1')
    x.execute('INSERT INTO reservations VALUES (?, 1, 1)', ('aborted',))
    assert summary(y) == [(1, '数据库入门', 1, 0)]
    x.execute('ROLLBACK')
    assert reserve_or_get(y, 'aborted', 1, 1) == ('created', 1, 1)
    assert summary(y) == [(1, '数据库入门', 0, 1)]
    x.close(); y.close()

print(f'PASS: Python {sys.version.split()[0]}, SQLite {sqlite3.sqlite_version}; two-connection visibility, SQLITE_BUSY/full retry, rollback, lost reply and keyed replay')
