"""Independent desired-set and rolling update model; no Kubernetes API use."""
def reconcile(actual,desired):
    # deterministic resource IDs make retried creates idempotent
    return actual|desired, desired-actual

def rollout(state,n=3):
    old=[i for i,p in enumerate(state) if p[0]=='old']
    new=sum(p[0]=='new' for p in state)
    if new<n and len(state)<n+1:return state+[('new',False)],'create'
    if old and sum(p[1] for p in state)>n:
        out=state[:];out.pop(old[0]);return out,'delete'
    return state[:],'wait'

def probe(started,live,ready):
    if not started:return 'startup'
    if not live:return 'restart-after-threshold'
    return 'serve' if ready else 'remove-from-routing'

def main():
    desired={'owned-0','owned-1','owned-2'}
    actual,created=reconcile({'foreign'},desired)
    assert len(created)==3
    # lost response: repeated request changes nothing and preserves foreign resources
    again,created=reconcile(actual,desired);assert again==actual and not created
    actual.remove('owned-1');actual,created=reconcile(actual,desired);assert created=={'owned-1'}
    state=[('old',True)]*3
    state,action=rollout(state);assert action=='create' and len(state)==4
    for _ in range(5):
        state,action=rollout(state);assert action=='wait' and sum(p[0]=='old' for p in state)==3
    for _ in range(20):
        state=[(v,True) for v,_ in state]
        state,action=rollout(state)
        assert len(state)<=4 and sum(p[1] for p in state)>=3
        if state==[('new',True)]*3:break
    assert state==[('new',True)]*3
    assert probe(False,False,False)=='startup'
    assert probe(True,True,False)=='remove-from-routing'
    assert probe(True,False,True)=='restart-after-threshold'
    # Pod identity is independent from a persistent volume handle.
    volume={'claim':'pvc1','data':[42]};pod={'uid':'old','claim':'pvc1'}
    pod={'uid':'replacement','claim':'pvc1'}
    assert pod['claim']==volume['claim'] and volume['data']==[42]
    print('passed retried create/drift/ownership; blocked then successful rollout; probe decisions; separate pod/volume lifetime model')
if __name__=='__main__':main()
