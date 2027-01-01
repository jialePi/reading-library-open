"""Finite value-log crash model: atomic pages, intact log prefixes, no concurrency."""
from itertools import combinations
base = dict(A=100, B=50, C=20)
log = [('T1','A',100,90),('T1','B',50,60),('T1','COMMIT'),('T2','C',20,99)]
def recover(disk, records):
    out = dict(disk)
    committed = {r[0] for r in records if r[1]=='COMMIT'}
    for r in records:
        if r[1]!='COMMIT':out[r[1]]=r[3]
    for r in reversed(records):
        if r[1]!='COMMIT' and r[0] not in committed:out[r[1]]=r[2]
    return out
cases=0
for prefix in range(5):
    records=log[:prefix]
    updates=[r for r in records if r[1]!='COMMIT']
    for size in range(len(updates)+1):
        for subset in combinations(updates,size):
            disk=dict(base)
            for r in subset:disk[r[1]]=r[3]
            expected=dict(A=90,B=60,C=20) if prefix>=3 else base
            result=recover(disk,records)
            assert result==expected
            assert recover(result,records)==result
            cases+=1
assert cases==19
assert recover(dict(A=90,B=50,C=20),[]) != base # data before WAL
assert recover(base,log[:2]) != dict(A=90,B=60,C=20) # premature ACK
multi=[('T2','C',20,30),('T2','C',30,40)]
assert recover(dict(C=40),multi)==dict(C=20)
wrong=40
for r in multi:wrong=r[2]
assert wrong==30
# Frozen checkpoint after T1: no active writer and no T2 yet.
assert recover(dict(A=90,B=60,C=20),[])==dict(A=90,B=60,C=20)
assert recover(dict(A=90,B=50,C=20),[])!=dict(A=90,B=60,C=20)
print('PASS:',cases,'legal crash states; repeat recovery; WAL/ACK counterexamples; reverse undo; checkpoint publication')
