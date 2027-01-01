"""Independent exact k-means cases and one fixed-variance EM step."""
from fractions import Fraction as F
from itertools import product
from math import exp, log, pi, isclose

def cost(groups, centers):
    return sum((F(x)-m)**2 for g,m in zip(groups,centers) for x in g)
assert cost([[0],[2,8,10]],[F(0),F(2)])==100
assert cost([[0],[2,8,10]],[F(0),F(20,3)])==F(104,3)
assert cost([[0,2],[8,10]],[F(0),F(20,3)])==F(152,9)
assert cost([[0,2],[8,10]],[F(1),F(9)])==4
x=[0,4,5,9]
assert all(min(range(2),key=lambda k:(v-[2,7][k])**2)==i//2 for i,v in enumerate(x))
assert cost([[0,4],[5,9]],[F(2),F(7)])==16
values=[]
for labels in product(range(2),repeat=4):
    groups=[[v for v,k in zip(x,labels) if k==j] for j in range(2)]
    if all(groups):values.append(cost(groups,[F(sum(g),len(g)) for g in groups]))
assert min(values)==14

def density(x,m):return exp(-(x-m)**2/2)/(2*pi)**.5
xs=[0.,2.];means=[0.,2.];weights=[.5,.5]
resp=[]
for v in xs:
    scores=[w*density(v,m) for w,m in zip(weights,means)]
    resp.append([s/sum(scores) for s in scores])
assert all(isclose(sum(row),1.) for row in resp)
nk=[sum(row[k] for row in resp) for k in range(2)]
newmeans=[sum(row[k]*v for row,v in zip(resp,xs))/nk[k] for k in range(2)]
newweights=[n/len(xs) for n in nk]
def ll(ms,ws):return sum(log(sum(w*density(v,m) for m,w in zip(ms,ws))) for v in xs)
old,new=ll(means,weights),ll(newmeans,newweights)
assert new>old
assert isclose(newmeans[0],.2384058440442351)
print('K-means exact costs and suboptimal fixed point passed')
print('EM means:',newmeans,'log likelihood:',old,'->',new)
