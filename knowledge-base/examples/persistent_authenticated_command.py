"""SQLite-backed teaching receiver for the existing public-keyless HMAC quota command."""

import argparse
import hashlib
import hmac
import os
from pathlib import Path
import sqlite3

from authenticated_command import Packet, message_bytes


def _stored_sequence(sequence):
    """Represent a validated uint64 using SQLite's signed 64-bit INTEGER."""
    return sequence if sequence < 2**63 else sequence - 2**64


def _unsigned_sequence(stored):
    # Decode before comparison. Raw SQL signed ordering would be incorrect.
    return stored if stored >= 0 else stored + 2**64


def connect(path):
    db = sqlite3.connect(path, isolation_level=None, timeout=10)
    db.execute("PRAGMA busy_timeout=10000")
    db.execute("PRAGMA foreign_keys=ON")
    return db


class PersistentReceiver:
    def __init__(self, path):
        self.path = str(path)
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        db = connect(self.path)
        try:
            db.execute("PRAGMA journal_mode=WAL")
            db.executescript("""
                CREATE TABLE IF NOT EXISTS principals (
                    principal TEXT PRIMARY KEY,
                    highest_sequence INTEGER NOT NULL DEFAULT 0,
                    quota_limit INTEGER NOT NULL DEFAULT 0);
                CREATE TABLE IF NOT EXISTS keys (
                    key_id TEXT PRIMARY KEY,
                    principal TEXT NOT NULL REFERENCES principals(principal),
                    secret BLOB NOT NULL, active INTEGER NOT NULL);
            """)
        finally:
            db.close()

    def provision(self, key_id, principal, secret):
        message_bytes(key_id, 1, principal, 0)
        if not isinstance(secret, bytes) or len(secret) < 16:
            raise ValueError("invalid demo secret")
        db = connect(self.path)
        try:
            db.execute("BEGIN IMMEDIATE")
            if db.execute("SELECT 1 FROM keys WHERE key_id=?", (key_id,)).fetchone():
                raise ValueError("key ID already exists")
            db.execute("INSERT OR IGNORE INTO principals(principal) VALUES(?)", (principal,))
            db.execute("INSERT INTO keys VALUES(?,?,?,1)", (key_id, principal, secret))
            db.execute("COMMIT")
        except Exception:
            db.execute("ROLLBACK")
            raise
        finally:
            db.close()

    def process(self, packet, crash=None):
        if crash not in (None, "before_commit", "after_commit"):
            raise ValueError("unknown crash point")
        try:
            encoded = message_bytes(packet.key_id, packet.sequence,
                                    packet.target, packet.limit)
        except (ValueError, TypeError, AttributeError):
            return "FORMAT"
        db = connect(self.path)
        try:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT principal,secret,active FROM keys WHERE key_id=?",
                             (packet.key_id,)).fetchone()
            if row is None or not row[2]:
                result = "KEY"
            elif not isinstance(packet.tag, bytes) or not hmac.compare_digest(
                    hmac.new(row[1], encoded, hashlib.sha256).digest(), packet.tag):
                result = "AUTH"
            elif packet.target != row[0]:
                result = "DENIED"
            else:
                highest = db.execute("SELECT highest_sequence FROM principals WHERE principal=?",
                                     (row[0],)).fetchone()[0]
                if packet.sequence <= _unsigned_sequence(highest):
                    result = "REPLAY"
                else:
                    db.execute("UPDATE principals SET highest_sequence=?,quota_limit=? "
                               "WHERE principal=?", (_stored_sequence(packet.sequence),
                                                     packet.limit, row[0]))
                    if crash == "before_commit":
                        os._exit(73)
                    result = "APPLIED"
            db.execute("COMMIT")
            if result == "APPLIED" and crash == "after_commit":
                os._exit(74)
            return result
        except Exception:
            db.execute("ROLLBACK")
            raise
        finally:
            db.close()

    def rotate(self, old_key_id, new_key_id, new_secret):
        if not isinstance(new_secret, bytes) or len(new_secret) < 16:
            raise ValueError("invalid demo secret")
        message_bytes(new_key_id, 1, "placeholder", 0)
        db = connect(self.path)
        try:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT principal,active FROM keys WHERE key_id=?",
                             (old_key_id,)).fetchone()
            if row is None or not row[1]:
                raise ValueError("old key not active")
            if db.execute("SELECT 1 FROM keys WHERE key_id=?", (new_key_id,)).fetchone():
                raise ValueError("new key ID already exists")
            db.execute("UPDATE keys SET active=0 WHERE key_id=?", (old_key_id,))
            db.execute("INSERT INTO keys VALUES(?,?,?,1)",
                       (new_key_id, row[0], new_secret))
            db.execute("COMMIT")
        except Exception:
            db.execute("ROLLBACK")
            raise
        finally:
            db.close()

    def state(self):
        db = connect(self.path)
        try:
            principals = db.execute("SELECT principal,highest_sequence,quota_limit "
                                    "FROM principals ORDER BY principal").fetchall()
            keys = db.execute("SELECT key_id,principal,active FROM keys ORDER BY key_id").fetchall()
            return {"principals": {p: {"highest_sequence": _unsigned_sequence(n), "limit": limit}
                                   for p, n, limit in principals},
                    "keys": {key_id: {"principal": principal, "active": bool(active)}
                             for key_id, principal, active in keys}}
        finally:
            db.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--db", required=True)
    parser.add_argument("--key-id", required=True)
    parser.add_argument("--sequence", required=True, type=int)
    parser.add_argument("--target", required=True)
    parser.add_argument("--limit", required=True, type=int)
    parser.add_argument("--tag-hex", required=True)
    parser.add_argument("--crash", choices=("before_commit", "after_commit"))
    args = parser.parse_args()
    try:
        tag = bytes.fromhex(args.tag_hex)
    except ValueError:
        tag = b""
    packet = Packet(args.key_id, args.sequence, args.target, args.limit, tag)
    print(PersistentReceiver(args.db).process(packet, crash=args.crash), flush=True)


if __name__ == "__main__":
    main()
