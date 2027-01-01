"""Compare vector clocks against graph reachability, not another clock formula."""
import random

def check(events,n):
    last=[None]*n;lc=[0]*n;vc=[[0]*n for _ in range(n)];hist=[];anc=[]
    for i,(p,sender) in enumerate(events):
        parents=[] if last[p] is None else [last[p]]
        if sender is not None:
            assert sender<i;parents.append(sender)
            lc[p]=max(lc[p],hist[sender][0])
            vc[p]=[max(a,b) for a,b in zip(vc[p],hist[sender][1])]
        lc[p]+=1;vc[p][p]+=1
        a=set(parents)
        for q in parents:a.update(anc[q])
        anc.append(a);hist.append((lc[p],tuple(vc[p])));last[p]=i
    for i in range(len(events)):
      for j in range(len(events)):
        v,w=hist[i][1],hist[j][1]
        less=all(a<=b for a,b in zip(v,w)) and v!=w
        assert less==(i in anc[j])
        if i in anc[j]:assert hist[i][0]<hist[j][0]
    return hist,anc

def main():
    e=[(0,None),(2,None),(0,None),(1,2),(0,None),(1,None),(2,5)]
    h,a=check(e,3)
    assert h==[(1,(1,0,0)),(1,(0,0,1)),(2,(2,0,0)),(3,(2,1,0)),(3,(3,0,0)),(4,(2,2,0)),(5,(2,2,2))]
    assert h[1][0]<h[5][0] and 1 not in a[5] and 5 not in a[1]
    assert 4 not in a[6] and 6 not in a[4]
    rng=random.Random(110)
    for _ in range(100):
        es=[]
        for i in range(40):
            p=rng.randrange(4)
            candidates=[j for j,(q,_) in enumerate(es) if q!=p]
            sender=rng.choice(candidates) if candidates and rng.random()<.5 else None
            es.append((p,sender))
        check(es,4)
    print('passed: exact7-event trace; Lamport converse counterexample;100 graphs/160000 ordered event-pair checks')
if __name__=='__main__':main()
