"""Small SQLite reservation workflow for the database learning unit.

The example deliberately rejects a repeated request key. It demonstrates an
atomic rollback, not a complete API-level idempotent retry protocol.
"""

import sqlite3


def connect(path: str) -> sqlite3.Connection:
    # Explicit SQL BEGIN/COMMIT below; isolation_level=None leaves no implicit
    # transaction open. Foreign-key checking is a per-connection setting.
    conn = sqlite3.connect(path, isolation_level=None)
    conn.execute("PRAGMA foreign_keys = ON")
    assert conn.execute("PRAGMA foreign_keys").fetchone()[0] == 1
    return conn


def create_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        CREATE TABLE books (
            book_id INTEGER PRIMARY KEY,
            title TEXT NOT NULL,
            stock INTEGER NOT NULL CHECK (stock >= 0)
        );
        CREATE TABLE reservations (
            request_id TEXT PRIMARY KEY NOT NULL,
            book_id INTEGER NOT NULL REFERENCES books(book_id),
            qty INTEGER NOT NULL CHECK (qty > 0)
        );
        """
    )


def reserve(conn: sqlite3.Connection, request_id: str, book_id: int, qty: int) -> None:
    """Commit one stock decrement and reservation, or leave both unchanged."""
    if not request_id or qty <= 0:
        raise ValueError("request_id must be nonempty and qty must be positive")

    conn.execute("BEGIN IMMEDIATE")
    try:
        updated = conn.execute(
            "UPDATE books SET stock = stock - ? "
            "WHERE book_id = ? AND stock >= ?",
            (qty, book_id, qty),
        )
        if updated.rowcount != 1:
            raise ValueError("unknown book or insufficient stock")
        conn.execute(
            "INSERT INTO reservations (request_id, book_id, qty) VALUES (?, ?, ?)",
            (request_id, book_id, qty),
        )
        conn.execute("COMMIT")
    except BaseException:
        conn.execute("ROLLBACK")
        raise


def reserve_or_get(
    conn: sqlite3.Connection, request_id: str, book_id: int, qty: int
) -> tuple[str, int, int]:
    """Create once or return a matching committed request after a complete retry.

    The caller must retry the whole call after a transient SQLITE_BUSY. A returned
    status describes the database result, not whether the caller saw an earlier reply.
    """
    if (type(request_id) is not str or not request_id
            or type(book_id) is not int or type(qty) is not int or qty <= 0):
        raise ValueError("nonempty request_id, integer book_id and positive integer qty required")

    # Acquire SQLite's writer reservation before inspecting the request key.
    # If another writer holds it, BEGIN may raise SQLITE_BUSY before a transaction opens.
    conn.execute("BEGIN IMMEDIATE")
    try:
        existing = conn.execute(
            "SELECT book_id, qty FROM reservations WHERE request_id = ?", (request_id,)
        ).fetchone()
        if existing is not None:
            if existing != (book_id, qty):
                raise ValueError("request_id already belongs to different input")
            conn.execute("COMMIT")
            return ("existing", book_id, qty)

        updated = conn.execute(
            "UPDATE books SET stock = stock - ? "
            "WHERE book_id = ? AND stock >= ?",
            (qty, book_id, qty),
        )
        if updated.rowcount != 1:
            raise ValueError("unknown book or insufficient stock")
        conn.execute(
            "INSERT INTO reservations (request_id, book_id, qty) VALUES (?, ?, ?)",
            (request_id, book_id, qty),
        )
        conn.execute("COMMIT")
        return ("created", book_id, qty)
    except BaseException:
        if conn.in_transaction:
            conn.execute("ROLLBACK")
        raise


def summary(conn: sqlite3.Connection) -> list[tuple[int, str, int, int]]:
    # Aggregate at the reservation grain before joining to one book row.
    rows = conn.execute(
        """
        SELECT b.book_id, b.title, b.stock, COALESCE(r.reserved, 0)
        FROM books AS b
        LEFT JOIN (
            SELECT book_id, SUM(qty) AS reserved
            FROM reservations GROUP BY book_id
        ) AS r ON r.book_id = b.book_id
        ORDER BY b.book_id
        """
    ).fetchall()
    return [(int(a), str(b), int(c), int(d)) for a, b, c, d in rows]
