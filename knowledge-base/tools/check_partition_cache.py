"""Deterministic partition pressure, migration boundary, cache race models."""
from collections import Counter

def main():
    # 9000 requests to key0,1000 spread over keys1..1000.
    counts=Counter({0:9000});counts.update(range(1,1001))
    loads=Counter()
    for k,n in counts.items():loads[k%4]+=n
    assert loads=={0:9250,1:250,2:250,3:250}
    assert sum(k%4!=k%5 for k in range(1000))==800
    # Fixed16 buckets: transfer4 buckets while leaving other routes unchanged.
    old={b:b//4 for b in range(16)};new=old|{b:4 for b in [3,7,11,15]}
    assert sum(old[b]!=new[b] for b in old)==4
    # Snapshot + ordered changelog catchup before switching authoritative owner.
    src={'k':(1,'old')};dst=src.copy();src['k']=(2,'new')
    for k,value in src.items():
        if value[0]>dst[k][0]:dst[k]=value
    assert dst==src
    # Invalidation alone permits late stale fill.
    db=(1,'old');pending=db;db=(2,'new');cache=None;cache=pending
    assert cache[0]<db[0]
    # A per-key generation gate rejects reads started before invalidation.
    generation=0;ticket=generation;pending=(1,'old')
    generation+=1;cache=None
    if ticket==generation:cache=pending
    assert cache is None
    # New read is admitted, under the model's serialized generation check/store.
    ticket=generation;pending=db
    if ticket==generation:cache=pending
    assert cache==db
    q=10000;hit=.99
    assert round(q*(1-hit))==100
    print('passed hotspot9250/250/250/250;modulo800/1000 remaps;4/16bucket moves;snapshot catchup;stale-fill counterexample/generation repair;cold miss100x')
if __name__=='__main__':main()
