"""Bounded tests of selected Raft rules, not a full consensus implementation."""
from itertools import combinations
class Voter:
 def __init__(self,last=(0,0)):self.term=0;self.vote=None;self.last=last
 def request(self,term,candidate,last):
  if term>self.term:self.term=term;self.vote=None
  ok=term==self.term and last>=self.last and self.vote in (None,candidate)
  if ok:self.vote=candidate
  return ok
 def recover(self):
  v=Voter(self.last);v.term=self.term;v.vote=self.vote;return v

def commit(log,acks,term,old=0):
 ready=[i for i in range(1,len(log)+1) if sum(a>=i for a in acks)>=len(acks)//2+1 and log[i-1][0]==term]
 return max([old]+ready)
def append(log,prefix,prevterm,suffix,committed):
 if prefix>len(log) or (prefix and log[prefix-1][0]!=prevterm):return None
 out=log[:]
 for i,e in enumerate(suffix,prefix):
  if i<len(out) and out[i]!=e:
   assert i>=committed,'committed prefix overwrite'
   out=out[:i]
  if i==len(out):out.append(e)
 return out

def main():
 for n in [3,5,7]:
  qs=list(combinations(range(n),n//2+1))
  assert all(set(a)&set(b) for a in qs for b in qs)
 v=Voter((2,4));assert not v.request(3,'A',(1,100))
 assert v.request(3,'B',(2,4));assert not v.recover().request(3,'C',(3,9))
 assert v.request(4,'C',(3,1));assert not v.request(3,'B',(9,9))
 log=[(1,'x'),(3,'y')]
 assert commit(log,[2,1,0],3)==0
 assert commit(log,[2,2,0],3)==2
 assert commit([(1,'x')],[1,1,1],3)==0
 assert append([(1,'x'),(2,'old')],1,1,[(3,'new')],1)==[(1,'x'),(3,'new')]
 assert append(log,1,9,[(3,'z')],1) is None
 assert append(log,1,1,[(3,'y')],1)==log
 print('passed quorum intersections n3/5/7; durable vote/freshness/term rules; current-term commit; suffix conflict/idempotence')
if __name__=='__main__':main()
