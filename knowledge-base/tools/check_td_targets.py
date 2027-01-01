from math import isclose
v={'A':1.,'B':2.,'T':0.}
for s,r,n in [('A',0,'B'),('B',4,'T')]:v[s]+=.5*(r+.5*v[n]-v[s])
assert v['A']==1 and v['B']==3
mc=[1+.5*(2-1),2+.5*(4-2)]
assert mc==[1.5,3]
returns=[0,4];mean=sum(returns)/2
assert mean==2 and sum((x-mean)**2 for x in returns)/2==4
sarsa=1+.9*0;q=1+.9*4;expected=1+.9*(.9*4+.1*0)
for target,want in [(sarsa,1.5),(q,3.3),(expected,3.12),(1,1.5)]:
 assert isclose(2+.5*(target-2),want)
assert isclose(.9*q+.1*sarsa,expected)
print('TD/MC trace, return variance, SARSA/Q/expected targets and terminal checks passed')
