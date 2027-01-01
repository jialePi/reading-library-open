from math import isclose
assert isclose(1-.2+.2/2,.9)
for b,wantvar in [(.1,144),(.5,16)]:
 contribution=4/b;mean=b*contribution
 var=b*(contribution-mean)**2+(1-b)*mean**2
 assert isclose(mean,4) and isclose(var,wantvar)
assert isclose(.9**10,.3486784401)
assert 10-20*.1>5
for threshold,reward in [(.02,6),(.05,7.5)]:
 p=threshold/.1
 assert isclose(5+5*p,reward)
 assert isclose(.1*p,threshold)
print('coverage counterexample parameters, IS moments and risk constraint calculations passed')
