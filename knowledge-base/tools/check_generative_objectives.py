"""Analytical teaching examples; standard library only."""
from math import log,sqrt,exp,isclose

def kl(mu,v,m2,v2):
    return .5*(log(v2/v)+(v+(mu-m2)**2)/v2-1)
def elbo(mu,v):
    return -.5*log(2*3.141592653589793)-.5*((1-mu)**2+v)-kl(mu,v,0,1)
logp=-.5*log(4*3.141592653589793)-.25
for mu,v in [(0,1),(.5,.5),(-1,2)]:
    assert isclose(logp-elbo(mu,v),kl(mu,v,.5,.5),abs_tol=1e-12)
assert isclose(logp,elbo(.5,.5))
def game(g):
    d=[.5/(.5+x) for x in g]
    return sum(.5*log(y)+x*log(1-y) for x,y in zip(g,d))
assert game([.5,.5])<game([.9,.1])
a=log(.01/.99);h=1e-5
sig=lambda a:1/(1+exp(-a))
for f,target in [(lambda a:log(1-sig(a)),-.01),(lambda a:-log(sig(a)),-.99)]:
    assert isclose((f(a+h)-f(a-h))/(2*h),target,abs_tol=1e-8)
a1=a2=.8;abar=a1*a2;xt=sqrt(abar)*2+sqrt(1-abar)*-1
e=-.5;xhat=(xt-sqrt(1-abar)*e)/sqrt(abar)
mean=(xt-.2/sqrt(1-abar)*e)/sqrt(a2)
assert isclose(xt,1) and isclose(xhat,1.625)
assert isclose((xhat-2)**2,.140625)
assert isclose(.2*(1-a1)/(1-abar),1/9)
print('ELBO',elbo(0,1),elbo(.5,.5),'GAN',game([.9,.1]),'reverse mean',mean)
print('generative objectives: all checks passed')
