"""Same observable storage contract, two independent implementations."""
import sqlite3
class Conflict(Exception):pass
class Memory:
 def __init__(self):self.rows={}
 def put(self,key,total):
  if key in self.rows:
   if self.rows[key]!=total:raise Conflict(key)
   return False
  self.rows[key]=total;return True
 def get(self,key):return self.rows.get(key)
class SQL:
 def __init__(self):
  self.db=sqlite3.connect(':memory:');self.db.execute('create table orders(id text primary key,total integer not null)')
 def put(self,key,total):
  with self.db:
   inserted=self.db.execute('insert or ignore into orders values(?,?)',(key,total)).rowcount
   if self.get(key)!=total:raise Conflict(key)
   return bool(inserted)
 def get(self,key):
  row=self.db.execute('select total from orders where id=?',(key,)).fetchone()
  return None if row is None else row[0]
def place(store,key,unit,qty):
 if not isinstance(key,str) or not key or type(unit) is not int or type(qty) is not int or unit<0 or not 1<=qty<=100:raise ValueError('invalid order')
 total=unit*qty
 if total>1_000_000_000:raise ValueError('total limit')
 return store.put(key,total)
def suite(factory):
 s=factory();assert s.get('x') is None
 assert place(s,'x',125,3) is True and s.get('x')==375
 assert place(s,'x',125,3) is False
 try:place(s,'x',125,4)
 except Conflict:pass
 else:raise AssertionError('missing conflict')
 assert s.get('x')==375
 for args in [('',1,1),(1,1,1),(True,1,1),('bad',-1,1),('bad',1,0),('bad',True,1),('bad',10**9,2)]:
  try:place(s,*args)
  except ValueError:pass
  else:raise AssertionError('missing validation')
 assert all(s.get(key) is None for key in ('bad','',1,'1'))
if __name__=='__main__':
 for f in [Memory,SQL]:suite(f)
 print('passed same contract against Memory and SQLite: create/retry/conflict/missing/invalid-input nonmutation')
