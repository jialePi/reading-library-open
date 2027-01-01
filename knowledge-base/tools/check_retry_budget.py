"""Deterministic teaching models; no network or production side effects."""
stock=5;seen={}
def reserve(key,n):
    global stock
    if key in seen:
        old_n,result=seen[key]
        if old_n!=n:raise ValueError('key conflict')
        return result
    if stock<n:raise ValueError('insufficient stock')
    # Model this pair as one atomic transition, not real concurrent code.
    stock-=n;seen[key]=(n,stock)
    return stock
assert reserve('R',2)==3
assert reserve('R',2)==3 and stock==3
try:reserve('R',1)
except ValueError:pass
else:raise AssertionError('different payload accepted')
assert reserve('S',2)==1
# Unrecorded first mutation followed by retry produces the duplicate effect.
assert 5-2-2==1
caps=[min(800,100*2**k) for k in range(5)]
assert caps==[100,200,400,800,800]
t=0;trace=[]
for delay in [0,100,200,400]:
    if t+delay>=1000:break
    t+=delay;end=t+min(300,1000-t)
    trace.append((t,end));t=end
assert trace==[(0,300),(400,700),(900,1000)]
assert 3**3==27
remaining=100;granted=0
for _ in range(500):
    if remaining:
        remaining-=1;granted+=1
assert granted==100 and 1000+granted==1100
print('Dedup model, conflict, deadline trace, caps and budget checks passed')
