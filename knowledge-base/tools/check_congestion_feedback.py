from fractions import Fraction as F
budget=lambda c,r,f:max(0,min(c,r)-f)
assert [budget(12000,8000,5000),budget(12000,20000,5000),budget(4000,20000,5000)]==[3000,7000,0]
capacity=10_000_000
base=F(40,1000)
bdp=capacity*base/8
assert bdp==50000
assert F(20000)*8/base==4_000_000
queue=100000-bdp
rtt=base+queue*8/capacity
assert rtt==F(80,1000) and F(100000)*8/rtt==capacity
assert max(8000//2,2*1000)==4000
x,y=F(2),F(6)
x+=1;y+=1
assert (x,y)==(3,7)
x/=2;y/=2
assert (x,y)==(F(3,2),F(7,2))
addition=(10-x-y)/2
x+=addition;y+=addition
assert (x,y)==(4,6)
x/=2;y/=2
assert (x,y)==(2,3)
def jain(values):
    denominator=len(values)*sum(v*v for v in values)
    return F(sum(values)**2,denominator) if denominator else None
assert jain([2,6])==F(4,5)
assert jain([4,6])==F(25,26)
assert jain([1,1])==jain([5,5])==1
assert jain([0,0]) is None
print('window budget, queue approximation, AIMD and fairness checks passed')
