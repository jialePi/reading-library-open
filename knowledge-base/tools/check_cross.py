"""Finite recognizer and minimal projection lab for trusted submissions."""
from copy import deepcopy
from itertools import product
import re

from project_checks import need, run

PATTERN = re.compile(r"[A-Za-z_][A-Za-z_0-9]*|[0-9]+|==?")


def check(work):
    count = 0
    for n in range(5):
        for chars in product("aZ_0= １\n", repeat=n):
            text = "".join(chars)
            need(work["accept"](text) is bool(PATTERN.fullmatch(text)), repr(text))
            count += 1
    for text in ("9"*10000, "a0_"*5000, "9"*10000+"a"):
        need(work["accept"](text) is bool(PATTERN.fullmatch(text)), "长输入")
    rows = [dict(id="M03", status="需复习", due="2025-01-02", review=True),
            dict(id="P3", status="未开始", due="", review=False)]
    original = [row | {"evidence":"example", "private_note":{"contact":"example"}} for row in rows]
    copy = deepcopy(original)
    got = work["agenda"](copy)
    need(copy == original and got == rows and work["agenda"]([]) == [], "字段、次序或输入被改动")
    return f"{count} 个短串、3 个长串与最小字段集合"


def demo(work):
    for s in ("a9","9a","==","===","_0","0_"):
        print(s,work["accept"](s))


if __name__ == "__main__":
    run("cross", check, demo, [
        ('"0" <= c <= "9"', "c.isdigit()"),
        ('("id", "status", "due", "review")', '("id", "status", "due", "review", "private_note")'),
    ])
