def trace(addresses,C,B,E):
 sets=[[] for _ in range(C//(B*E))];out=[]
 for a in addresses:
  q=a//B;s=sets[q%len(sets)];hit=q in s;out.append(hit)
  if hit:s.remove(q)
  elif len(s)==E:s.pop(0)
  s.append(q)
 return out
seq=[0,8,32,0,8,32]
assert trace(seq,32,8,2)==[False,False,False,True,True,True]
assert trace(seq,32,8,1)==[False,False,False,False,True,False]
assert sum(not x for x in trace([4*(4*r+c) for r in range(4) for c in range(4)],32,16,2))==4
assert sum(not x for x in trace([4*(4*r+c) for c in range(4) for r in range(4)],32,16,2))==16
assert trace([0,16,0,32,16],32,8,2)==[False,False,True,False,False]
print('cache mapping, LRU conflict and matrix trace checks passed')
