"""Deterministic PY-OBJECT behavior and resource-lifetime checks."""

import sys


original = [[1], [2]]
alias = original
shallow = original.copy()
assert alias is original and shallow is not original and shallow[0] is original[0]
shallow[0].append(3)
assert original == [[1, 3], [2]]

iterator = iter([1, 2, 3])
assert next(iterator) == 1
assert list(iterator) == [2, 3]
assert list(iterator) == []

events = []


def records():
    events.append("open")
    try:
        for value in (10, 20, 30):
            events.append(f"yield:{value}")
            yield value
    finally:
        events.append("close")


gen = records()
assert events == []  # body not entered on function call
assert next(gen) == 10 and events == ["open", "yield:10"]
gen.close()
assert events[-1] == "close"
try:
    next(gen)
except StopIteration:
    pass
else:
    raise AssertionError("closed generator resumed")
print(f"PY-OBJECT: alias, shallow copy, iterator consumption and explicit close passed on {sys.version.split()[0]}")
