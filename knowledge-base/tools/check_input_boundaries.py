"""Harmless local SQL/HTML boundary checks for SEC-WEBINPUT."""

import html
import sqlite3
from html.parser import HTMLParser


db = sqlite3.connect(":memory:")
db.execute("CREATE TABLE submissions(owner TEXT, title TEXT)")
title = "O'Reilly <b>notice</b>"
db.execute("INSERT INTO submissions VALUES (?,?)", ("alice", title))
db.execute("INSERT INTO submissions VALUES (?,?)", ("bob", "other"))
unsafe_sql = "SELECT title FROM submissions WHERE title = '" + title + "' AND owner = 'alice'"
try:
    db.execute(unsafe_sql).fetchall()
except sqlite3.OperationalError:
    pass
else:
    raise AssertionError("naive concatenation unexpectedly parsed")
safe_sql = "SELECT title FROM submissions WHERE title = ? AND owner = ?"
assert db.execute(safe_sql, (title, "alice")).fetchall() == [(title,)]
assert db.execute(safe_sql, (title, "bob")).fetchall() == []


class Tags(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags = []
        self.data = []

    def handle_starttag(self, tag, attrs):
        self.tags.append(tag)

    def handle_data(self, data):
        self.data.append(data)


raw = Tags()
raw.feed("<div>" + title + "</div>")
assert "b" in raw.tags
encoded = Tags()
encoded.feed("<div>" + html.escape(title, quote=True) + "</div>")
assert encoded.tags == ["div"]
assert "".join(encoded.data) == title
print("SEC-WEBINPUT: SQLite value binding and HTML text boundary checks passed")
