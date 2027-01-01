"""Check full and truncated objectives separately."""
from math import isclose,tanh

def full(w):
 h=0
 for x in [1,2,0]:h=w*h+x
 return h*h/2

def cut(w):return (w*4)**2/2
assert full(2)==cut(2)==32
for eps in [1e-4,1e-5,1e-6]:
 assert isclose((full(2+eps)-full(2-eps))/(2*eps),48,rel_tol=1e-7)
 assert isclose((cut(2+eps)-cut(2-eps))/(2*eps),32,rel_tol=1e-7)
 assert isclose((full(1+eps)-full(1-eps))/(2*eps),12,rel_tol=1e-7)
assert full(1)==4.5
assert (2*0+0)**2/2==0
c=.75*2+.2*.5
assert isclose(c,1.6)
assert isclose(.5*tanh(c),.46083427720323566)
# A zero padding input still changes a recurrent state.
assert 2*3+0!=3
print('Full48 versus truncated32 gradients, reset, LSTM scalar and padding examples passed')
