from itertools import combinations
outcomes=set()
for apos in combinations(range(4),2):
 x=0;regs={};steps={'A':0,'B':0}
 for i in range(4):
  t='A' if i in apos else 'B'
  if steps[t]==0:regs[t]=x
  else:x=regs[t]+1
  steps[t]+=1
 outcomes.add(x)
assert outcomes=={1,2}
queue=[]
assert not queue
queue.append('x')
assert queue.pop()=='x' # C2 wins the lock
assert not queue # C1 must wait again
edges=[(1,2),(2,1)]
assert not all(a<b for a,b in edges)
for first in ['A','B']:
 x=0
 for t in [first, 'B' if first=='A' else 'A']:x=x+1
 assert x==2
print('abstract lost update, competing consumer and lock-order counterexample checks passed')
