"""Mathematical teaching checks, not a deployment or framework test."""
from fractions import Fraction as F
from math import sqrt,isclose
# Independent two-path unit normalization; catch incorrect raw-cent input.
train=lambda dollars:2*((dollars-10)/5)+1
serve=lambda cents:2*((cents/100-10)/5)+1
assert train(20)==serve(2000)==5
assert train(2000)==797
# Event minute, available minute, amount. Decision at minute 600.
rows=[(540,541,10),(570,605,20),(610,610,40)]
assert sum(v for e,a,v in rows if 540<=e<600 and a<=600)==10
assert sum(v for e,a,v in rows if 540<=e<600)==30
A=lambda p:p*F(9,10)+(1-p)*F(1,2)
B=lambda p:p*F(22,25)+(1-p)*F(4,5)
assert A(F(95,100))==F(88,100)>B(F(95,100))==F(876,1000)
assert A(F(1,2))==F(7,10)<B(F(1,2))==F(84,100)
se=sqrt(.1*.9/1000+.12*.88/1000)
assert .02-1.96*se<0<.02+1.96*se
# Gradient means must be weighted by sample count.
grads=[F(0),F(0),F(0),F(-4)]
full=sum(grads)/4
weighted=F(3,4)*(sum(grads[:3])/3)+F(1,4)*grads[3]
assert full==weighted==-1
assert ((sum(grads[:3])/3)+grads[3])/2==-2
assert F(10,2)*(1-F(1,4)*10)**2==F(45,4)
v1=F(2);v2=F(9,10)*v1-1
assert v2==F(4,5)
clipped=[F(3)*F(2,5),F(4)*F(2,5)]
assert sum(x*x for x in clipped)==4
assert (0+8)/2==4 and (0**2+8**2)/2==32 and 4**2==16
assert [(x-1)/sqrt(1) for x in [0,2]]==[-1,1]
assert [(x-0)/sqrt(4) for x in [0,2]]==[0,1]
print('Lifecycle and training-scale examples passed')
print('Online difference 95% illustrative interval:',.02-1.96*se,.02+1.96*se)
