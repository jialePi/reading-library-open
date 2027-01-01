from math import exp,log,isclose
sig=lambda t:1/(1+exp(-t))
t=log(1/3);p=sig(t);h=1e-5
finite=(2*sig(t+h)-2*sig(t-h))/(2*h)
assert isclose(finite,.375,abs_tol=1e-9)
for b,var in [(0,.421875),(.5,.1875),(1.5,0)]:
 g1=(2-b)*(1-p);g0=(-b)*(-p);mean=p*g1+(1-p)*g0
 variance=p*(g1-mean)**2+(1-p)*(g0-mean)**2
 assert isclose(mean,finite,abs_tol=1e-9) and isclose(variance,var,abs_tol=1e-12)
assert [0+.5*4-1.5,1+.5*0-1.5]==[.5,-.5]
assert [0+.5*0-1.5,1+.5*4-1.5]==[-1.5,1.5]
print('new p',sig(t+.1125));print('policy gradient finite difference, baseline variance and critic error checks passed')
