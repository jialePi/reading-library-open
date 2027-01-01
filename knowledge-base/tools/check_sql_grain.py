import sqlite3
c=sqlite3.connect(':memory:')
c.executescript('''
CREATE TABLE orders(id INTEGER PRIMARY KEY, amount INTEGER);
CREATE TABLE payments(id INTEGER PRIMARY KEY, order_id INTEGER, status TEXT);
INSERT INTO orders VALUES(1,100),(2,100),(3,50);
INSERT INTO payments VALUES(11,1,'ok'),(12,1,'fail'),(13,2,'fail');
CREATE TABLE sales(id INTEGER PRIMARY KEY, day INTEGER, amount INTEGER);
INSERT INTO sales VALUES(1,1,10),(2,1,20),(3,2,5);
''')
q=lambda sql:c.execute(sql).fetchall()
assert q('SELECT NULL=NULL, NOT(NULL=3), 0 AND NULL, 1 OR NULL')==[(None,None,0,1)]
assert q('SELECT 3 WHERE 3 NOT IN (1,NULL)')==[]
assert q('SELECT 3 WHERE NOT EXISTS(SELECT 1 WHERE NULL=3)')==[(3,)]
assert q("SELECT o.id,p.id FROM orders o LEFT JOIN payments p ON p.order_id=o.id AND p.status='ok' ORDER BY o.id")==[(1,11),(2,None),(3,None)]
assert q("SELECT o.id,p.id FROM orders o LEFT JOIN payments p ON p.order_id=o.id WHERE p.status='ok' ORDER BY o.id")==[(1,11)]
assert q("SELECT o.id,COUNT(*),COUNT(p.id) FROM orders o LEFT JOIN payments p ON p.order_id=o.id AND p.status='ok' GROUP BY o.id ORDER BY o.id")==[(1,1,1),(2,1,0),(3,1,0)]
assert q('SELECT SUM(o.amount),SUM(DISTINCT o.amount) FROM orders o LEFT JOIN payments p ON p.order_id=o.id')==[(350,150)]
assert q('SELECT SUM(amount) FROM orders')==[(250,)]
assert q("SELECT SUM(amount) FROM orders o WHERE EXISTS(SELECT 1 FROM payments p WHERE p.order_id=o.id AND status='ok')")==[(100,)]
assert q('SELECT id, SUM(amount) OVER(ORDER BY day),SUM(amount) OVER(ORDER BY day,id ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) FROM sales ORDER BY day,id')==[(1,30,10),(2,30,30),(3,35,35)]
print('SQLite',sqlite3.sqlite_version,'NULL, join grain, aggregation and window checks passed')
