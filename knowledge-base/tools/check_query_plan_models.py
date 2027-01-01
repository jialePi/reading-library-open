"""Count actual synthetic data; do not claim to test PostgreSQL's planner."""
import sqlite3
from collections import Counter, defaultdict
c = sqlite3.connect(':memory:')
c.execute('create table addr(city text, zip text)')
c.executemany('insert into addr values (?,?)', [('A','X')]*100+[('B','Y')]*9900)
count = lambda cond: c.execute('select count(*) from addr where '+cond).fetchone()[0]
assert count("city='A'") == count("zip='X'") == 100
assert count("city='A' and zip='X'") == 100
assert count("city='A' and zip='Y'") == 0
assert 100*100/10000 == 1
assert 500*500/10000 == 25
orders = [(oid, oid//100) for oid in range(10000)]
lines = [(lid, lid//10) for lid in range(100000)]
by_order = defaultdict(list)
for lid, oid in lines:
    by_order[oid].append(lid)
customer_for = dict(orders)
for targets in ({0}, set(range(5))):
    first = [(oid, cid) for oid, cid in orders if cid in targets]
    route_a = [(cid, oid, lid) for oid, cid in first for lid in by_order[oid]]
    intermediate_b = [(customer_for[oid], oid, lid) for lid, oid in lines]
    route_b = [row for row in intermediate_b if row[0] in targets]
    assert len(first) == 100*len(targets)
    assert len(intermediate_b) == 100000
    assert len(route_a) == 1000*len(targets)
    assert Counter(route_a) == Counter(route_b)
nested = lambda n: 5+4*n
hashed = lambda n: 120+n
assert nested(1) < hashed(1) and nested(100) > hashed(100)
assert max(n for n in range(1000) if nested(n) < hashed(n)) == 38
assert (nested(39), hashed(39)) == (161,159)
assert 10*100 == 1000 and 3*200 == 600
print('PASS: SQLite',sqlite3.sqlite_version,'joint counts; exact join multiset equality and cardinalities; cost crossover; loops')
