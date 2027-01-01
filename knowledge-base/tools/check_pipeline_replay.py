import sqlite3

def valid(e):
    s,i,t,a,v=e
    return bool(s) and isinstance(s,str) and bool(i) and isinstance(i,str) and type(t) is int and t>=0 and type(a) is int and a>=0 and v==1
seen={};late=[];total=0;wm=0

def ingest(e):
    global total
    if not valid(e):return 'invalid'
    key=e[:2]
    if key in seen:return 'duplicate' if seen[key]==e else 'conflict'
    end=(e[2]//10+1)*10
    if wm>=end+2:
        late.append(e);return 'late'
    seen[key]=e;total+=e[3];return 'accepted'
a=('S','a',1,100,1);b=('S','b',8,200,1);cc=('S','c',4,50,1);d=('S','d',6,25,1)
assert [ingest(e) for e in (a,b,a)]==['accepted','accepted','duplicate']
wm=10;panes=[(1,total)];assert total==300
assert ingest(cc)=='accepted';panes.append((2,total));assert total==350
wm=12;assert ingest(d)=='late' and total==350
assert ingest(('S','a',1,101,1))=='conflict'
assert ingest(('S','x',2,'25',1))=='invalid'
assert 10//10==1
sink=(0,0)
for version,amount in panes+[panes[1],panes[0]]:
    if version>sink[0]:sink=(version,amount)
assert sink==(2,350)
raw=[a,b,a,cc,d];unique={e[:2]:e for e in raw}
assert len(unique)==4 and sum(e[3] for e in unique.values())==375
assert 375-total==sum(e[3] for e in late)==25
c=sqlite3.connect(':memory:')
c.executescript('create table events(id text primary key);create table agg(n integer);insert into agg values(0);')
def apply(fail=False):
    with c:
        added=c.execute("insert or ignore into events values('a')").rowcount
        if fail:raise RuntimeError('injected between writes')
        if added:c.execute('update agg set n=n+100')
try:apply(True)
except RuntimeError:pass
assert c.execute('select count(*) from events').fetchone()[0]==0
apply();apply()
assert c.execute('select n from agg').fetchone()[0]==100
state=(7,350)
def publish(expected,value):
    global state
    if state[0]!=expected:return False
    state=(expected+1,value);return True
assert publish(7,375) and state==(8,375)
assert not publish(7,375) and state==(8,375)
assert publish(8,375) and state==(9,375)
print('PASS: late/replay/schema/conflict/panes/backfill; SQLite',sqlite3.sqlite_version,'atomic dedup; generation guard model')
