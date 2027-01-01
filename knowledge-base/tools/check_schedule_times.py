from collections import deque
from math import isclose

def rr(durations,q):
 remain=list(durations);queue=deque(range(len(remain)));t=0;first={};done={}
 while queue:
  i=queue.popleft();first.setdefault(i,t);use=min(q,remain[i]);t+=use;remain[i]-=use
  if remain[i]:queue.append(i)
  else:done[i]=t
 return [first[i] for i in range(len(remain))],[done[i] for i in range(len(remain))]
assert rr([6,2,2],2)==([0,2,4],[10,4,6])
assert rr([6,2,2],99)==([0,6,8],[6,8,10])
assert rr([3,3,3],1)==([0,1,2],[7,8,9])
assert rr([3,3,3],99)==([0,3,6],[3,6,9])
assert isclose(.1/(2+.1),1/21)
assert isclose(.1/(.2+.1),1/3)
print('FCFS/RR response, turnaround and overhead checks passed')
