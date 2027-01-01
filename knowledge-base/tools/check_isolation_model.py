"""State-model checks: this is not a database concurrency test."""
from itertools import permutations
initial={'A':True,'B':True}
# Both transactions decide using pre-commit snapshots.
snapshots=[initial.copy(),initial.copy()]
result=initial.copy()
for who,snap in zip(['A','B'],snapshots):
    if sum(snap.values())>1:result[who]=False
assert sum(result.values())==0
# Shared coordination plus a fresh read is modeled by serial transitions.
for order in permutations(['A','B']):
    state=initial.copy()
    for who in order:
        if sum(state.values())>1:state[who]=False
    assert sum(state.values())==1
# Acquiring a lock after taking a stale decision does not repair that decision.
stale_decisions=[sum(s.values())>1 for s in snapshots]
assert all(stale_decisions)
print('Write skew, both serial schedules, and stale-decision counterexample passed')
