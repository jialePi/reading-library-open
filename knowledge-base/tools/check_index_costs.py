"""Finite pedagogical index models; no database performance claim."""
from bisect import bisect_left
keys = [(t, x) for t in (7, 8) for x in (10, 20, 30, 40)]
assert keys[bisect_left(keys, (7, 20)):bisect_left(keys, (7, 40))] == [(7, 20), (7, 30)]
positions = [i for i, (_, x) in enumerate(keys) if 20 <= x < 40]
assert positions == [1, 2, 5, 6]
assert positions != list(range(min(positions), max(positions)+1))
assert max(m for m in range(1001) if 3+4*m < 1000) == 249
assert [3+4*m for m in (10, 249, 250, 300)] == [43, 999, 1003, 1203]
old = {'a': (1, 1), 'b': (2, 2)}
new = {'a': (3, 3), 'b': (4, None)}
def read(runs, key):
    versions = [r[key] for r in runs if key in r]
    return max(versions, key=lambda v: v[0])[1] if versions else None
bad = {k: v for k, v in new.items() if v[1] is not None}
assert read([old, new], 'b') is None
assert read([old, bad], 'b') == 2  # demonstrates resurrection
merged = {}
for key in old.keys() | new.keys():
    version = max((r[key] for r in (old, new) if key in r), key=lambda v: v[0])
    if version[1] is not None:
        merged[key] = version
assert merged == {'a': (3, 3)}
assert all(read([old, new], k) == read([merged], k) for k in ('a', 'b', 'missing'))
assert (100+100+300)/100 == 5
assert (100+300)/100 == 4
assert (100+100+500)/100 == 7
assert 10*4+10 == 50 > 30
print('PASS: composite ranges, cost boundary, tombstone counterexample, current-view merge, amplification')
