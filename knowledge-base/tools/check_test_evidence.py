"""Evidence boundary demonstration, real SQLite rollback and weak oracle mutant."""
import sqlite3
from itertools import product

def reserve(stock,q):
 if type(q) is not int or q<=0:raise ValueError('quantity')
 if q>stock:raise LookupError('insufficient')
 return stock-q

def transaction(db,q,fail=False):
 with db:
  changed=db.execute('update stock set n=n-? where n>=?',(q,q)).rowcount
  if not changed:raise LookupError('insufficient')
  db.execute('insert into reservations(q) values(?)',(q,))
  if fail:raise RuntimeError('after insert')

def main():
 cases=0
 for s,q in product(range(11),range(-1,13)):
  try:r=reserve(s,q)
  except (ValueError,LookupError):assert q<=0 or q>s
  else:assert r>=0 and r+q==s;cases+=1
 db=sqlite3.connect(':memory:')
 db.executescript('create table stock(n integer check(n>=0));insert into stock values(5);create table reservations(q integer);')
 try:transaction(db,3,True)
 except RuntimeError:pass
 assert db.execute('select n from stock').fetchone()[0]==5
 assert db.execute('select count(*) from reservations').fetchone()[0]==0
 transaction(db,3)
 try:transaction(db,3)
 except LookupError:pass
 else:raise AssertionError('oversold')
 assert db.execute('select n from stock').fetchone()[0]==2
 assert db.execute('select sum(q) from reservations').fetchone()[0]==3
 # Sortedness alone passes a mutant that drops duplicates.
 wrong=lambda xs:sorted(set(xs))
 xs=[2,1,2];assert wrong(xs)==sorted(wrong(xs))
 assert sorted(wrong(xs))!=sorted(xs)
 print(f'passed154 stock input cases/{cases} successes;SQLite rollback and over-reserve;weak sortedness oracle counterexample')
if __name__=='__main__':main()
