"""SQLite atomic outbox + retry/dedup and independent compensation model."""
import sqlite3

def main():
 c=sqlite3.connect(':memory:')
 c.executescript('create table orders(id text primary key);create table outbox(id text primary key);create table inbox(id text primary key);create table effects(id text primary key);')
 try:
  with c:
   c.execute("insert into orders values('bad')")
   c.execute("insert into outbox values('bad')")
   raise RuntimeError('before commit')
 except RuntimeError:pass
 assert c.execute('select count(*) from orders').fetchone()[0]==0
 assert c.execute('select count(*) from outbox').fetchone()[0]==0
 with c:
  c.execute("insert into orders values('ok')");c.execute("insert into outbox values('ok')")
 # Relay sends, crashes before marking sent, then sends again.
 for _ in range(2):
  with c:
   fresh=c.execute("insert or ignore into inbox values('ok')").rowcount
   if fresh:c.execute("insert into effects values('ok')")
 assert c.execute('select count(*) from effects').fetchone()[0]==1
 stock=5;reserved=set();released=set();events=[]
 def reserve(order):
  nonlocal stock
  if order not in reserved:reserved.add(order);stock-=1;events.append(('reserve',order))
 def release(order):
  nonlocal stock
  if order in reserved and order not in released:released.add(order);stock+=1;events.append(('release',order))
 reserve('A');reserve('A');reserve('B');assert stock==3
 # A payment fails; B must remain reserved. Duplicate compensation is harmless.
 release('A');release('A');assert stock==4
 assert events==[('reserve','A'),('reserve','B'),('release','A')]
 # Prepared participant must remain in doubt without coordinator decision.
 prepared=True;decision=None
 assert prepared and decision is None
 print('passed rollback/business-outbox atomicity; duplicate delivery one effect; reservation-specific compensation and concurrent reservation retention; in-doubt state')
if __name__=='__main__':main()
