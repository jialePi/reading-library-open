"""Compare dynamic programs with exhaustive tiny examples."""
from itertools import product
from math import exp,isclose
E=[[3,2],[0,3],[3,0]]
def score(y):return sum(E[t][j] for t,j in enumerate(y))+sum(2*(a==b) for a,b in zip(y,y[1:]))
scores=[score(y) for y in product(range(2),repeat=3)]
assert scores==[10,5,9,8,7,2,10,9]
d=E[0][:];z=[exp(v) for v in d]
for row in E[1:]:
 d=[row[j]+max(d[i]+2*(i==j) for i in range(2)) for j in range(2)]
 z=[exp(row[j])*sum(z[i]*exp(2*(i==j)) for i in range(2)) for j in range(2)]
assert d==[10,9]
assert max(d)==max(scores) and isclose(sum(z),sum(map(exp,scores)))
for right in [1,2,3]:
 w={(0,2):2,(1,3):right,(0,3):0};c={(i,i+1):0 for i in range(3)}
 for length in [2,3]:
  for i in range(4-length):
   j=i+length;c[i,j]=w[i,j]+max(c[i,k]+c[k,j] for k in range(i+1,j))
 assert c[0,3]==max(2,right)
print('chain best score, partition sum and CKY ambiguity checks passed')
