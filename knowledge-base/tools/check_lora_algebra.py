from fractions import Fraction as F
W=[[F(1),F(0)],[F(0),F(1)]];A=[F(1),F(2)];B=[F(3),F(4)];x=[F(1),F(-1)];s=F(1,2)
AB=[[a*b for b in B] for a in A]
merged=[[W[i][j]+s*AB[i][j] for j in range(2)] for i in range(2)]
branch=[sum(x[i]*W[i][j] for i in range(2))+s*sum(x[i]*A[i] for i in range(2))*B[j] for j in range(2)]
assert branch==[sum(x[i]*merged[i][j] for i in range(2)) for j in range(2)]==[F(-1,2),F(-3)]
assert AB[0][0]*AB[1][1]-AB[0][1]*AB[1][0]==0
assert merged[0][0]*merged[1][1]-merged[0][1]*merged[1][0]==F(13,2)
def grad(a,b):return ((a*b-1)*b,(a*b-1)*a)
assert grad(0,0)==(0,0) and grad(1,0)==(0,-1)
assert 2*(8+6)==28<8*6
rows=[('P',i) for i in range(5)]+[('Q',0)]
train=[r for r in rows if r[0]=='P'];test=[r for r in rows if r[0]=='Q']
assert not {r[0] for r in train}&{r[0] for r in test}
print('Merged update, full-rank base, initialization gradients and group split passed')
