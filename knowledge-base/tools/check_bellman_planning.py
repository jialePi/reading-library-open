"""Exact tiny MDP enumeration versus Bellman iteration."""
from itertools import product
from math import isclose

def evaluate(a,b):
    vb=3 if b=='stop' else 4
    return (2 if a=='stop' else .5*vb,vb)
values=[evaluate(a,b) for a,b in product(['stop','go'],['stop','stay'])]
assert max(v[0] for v in values)==2 and max(v[1] for v in values)==4
T=lambda v:(max(2,.5*v[1]),max(3,2+.5*v[1]))
v=(0,0)
for want in [(2,3),(2,3.5),(2,3.75),(2,3.875)]:
    v=T(v);assert v==want
res=max(abs(a-b) for a,b in zip(T(v),v))
err=max(abs(a-b) for a,b in zip((2,4),v))
assert res==.0625 and err==res/.5
assert isclose(10/3,2.5+.25*(10/3))
assert evaluate('stop','stop')==(2,3)
assert evaluate('stop','stay')==(2,4)
print('policy enumeration, value trajectory, stochastic evaluation and residual bound passed')
