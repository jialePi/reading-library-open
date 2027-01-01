from collections import Counter
from math import log,exp,isclose
corpus=[(list('abab'),2),(list('abac'),1)]
def counts(c):
 out=Counter()
 for seq,n in c:
  for pair in zip(seq,seq[1:]):out[pair]+=n
 return out
def merge(seq,pair):
 out=[];i=0
 while i<len(seq):
  if tuple(seq[i:i+2])==pair:out.append(''.join(pair));i+=2
  else:out.append(seq[i]);i+=1
 return out
assert counts(corpus)=={('a','b'):5,('b','a'):3,('a','c'):1}
corpus=[(merge(s,('a','b')),n) for s,n in corpus]
assert counts(corpus)[('ab','ab')]==2
assert merge(merge(list('ababc'),('a','b')),('ab','ab'))==['abab','c']
s=['BOS','A','B','EOS']
assert list(zip(s[:-1],s[1:]))==[('BOS','A'),('A','B'),('B','EOS')]
a=-sum(log(p) for p in [.5,.25,.5]);b=-log(.125)
assert isclose((a+b)/4,7*log(2)/4)
assert (a+b)/6<(a+b)/4<(a/3+b)/2
assert isclose(exp((a+b)/4),2**1.75)
print('BPE frequencies, fixed merges, shift and effective-token losses passed')
