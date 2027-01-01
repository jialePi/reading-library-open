from math import exp,log,isclose

def sm(z):
 m=max(z);e=[exp(x-m) for x in z];return [x/sum(e) for x in e]
z=[log(4),log(2),0]
p=sm(z);cold=sm([x*2 for x in z])
assert all(isclose(a,b) for a,b in zip(p,[4/7,2/7,1/7]))
assert all(isclose(a,b) for a,b in zip(cold,[16/21,4/21,1/21]))
def nucleus(p,t):
 ids=sorted(range(len(p)),key=lambda i:-p[i]);out=[];s=0
 for i in ids:
  out.append(i);s+=p[i]
  if s>=t:break
 return out
assert nucleus(p,.8)==[0,1] and nucleus(p,.5)==[0]
assert nucleus(p,.7)==[0,1] and nucleus(cold,.7)==[0]
assert .6*.5<.4*.9
x=[1,2,3]
full=sum(a*(v+1) for a,v in zip(sm([3*2*v for v in x]),x))
cache=[(2*v,v+1) for v in x[:2]];cache.append((6,4))
actual=sum(a*v for a,(_,v) in zip(sm([3*k for k,v in cache]),cache))
assert isclose(full,actual)
assert 2*12*2*1024*4*64*2==24*1024**2
print('Sampling, greedy counterexample, cached head and 24MiB accounting passed')
