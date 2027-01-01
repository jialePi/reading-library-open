"""Small release model: pinned inputs, schema compatibility, staged health gates."""
import hashlib
import sqlite3


def build(source, deps, compiler):
    payload = '\0'.join((source, deps, compiler)).encode()
    return hashlib.sha256(payload).hexdigest()


def old_read(db, order_id):
    return db.execute('select total_cents from orders where id=?', (order_id,)).fetchone()[0]


def new_read(db, order_id):
    return db.execute('select total_cents,total_minor from orders where id=?', (order_id,)).fetchone()


def gate(baseline, canary, max_error_delta=.01, max_latency_ratio=1.25):
    if canary['requests'] < 100:
        return 'hold: insufficient sample'
    if canary['error_rate'] - baseline['error_rate'] > max_error_delta:
        return 'stop: errors'
    if canary['p95_ms'] > baseline['p95_ms'] * max_latency_ratio:
        return 'stop: latency'
    return 'advance'


def main():
    assert build('src-v1','dep-sha-7','compiler-2') == build('src-v1','dep-sha-7','compiler-2')
    assert build('src-v1','dep-sha-7','compiler-2') != build('src-v1','dep-sha-8','compiler-2')
    db=sqlite3.connect(':memory:')
    db.execute('create table orders(id text primary key,total_cents integer not null)')
    db.execute("insert into orders values('A',125)")
    db.execute('alter table orders add column total_minor integer')
    db.execute('update orders set total_minor=total_cents where total_minor is null')
    # Old and new binaries overlap: dual-write new data so either reader works.
    db.execute("insert into orders values('B',250,250)")
    assert old_read(db,'B')==250 and new_read(db,'B')==(250,250)
    db.execute("update orders set total_cents=375,total_minor=375 where id='A'")
    assert old_read(db,'A')==375 and new_read(db,'A')==(375,375)
    # Dropping the old column while old binaries still run breaks rollback.
    db.execute('alter table orders drop column total_cents')
    try:old_read(db,'B')
    except sqlite3.OperationalError:pass
    else:raise AssertionError('destructive migration escaped')
    baseline={'requests':10000,'error_rate':.01,'p95_ms':100}
    assert gate(baseline,{'requests':50,'error_rate':0,'p95_ms':80}).startswith('hold')
    assert gate(baseline,{'requests':500,'error_rate':.03,'p95_ms':90})=='stop: errors'
    assert gate(baseline,{'requests':500,'error_rate':.01,'p95_ms':140})=='stop: latency'
    assert gate(baseline,{'requests':500,'error_rate':.012,'p95_ms':110})=='advance'
    print('passed pinned build hashes; expand/dual-write/backfill mixed-version reads; destructive-migration counterexample; four staged gates')
if __name__=='__main__':main()
