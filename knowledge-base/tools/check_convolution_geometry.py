"""Exact convolution geometry and information-loss examples."""
def valid(x,w,s=1):
    return [sum(a*b for a,b in zip(x[i:i+len(w)],w)) for i in range(0,len(x)-len(w)+1,s)]
assert valid([1,2,4,7,11],[1,-1])==[-1,-2,-3,-4]
assert valid([1,2,4,7,11],[1,-1],2)==[-1,-3]
assert 4*3*3*3+4==112
assert 192*144+144==27792
first=[set(range(i,i+3)) for i in range(0,5,2)]
assert set.union(*first)==set(range(7))
def circ(x,w):return [sum(w[u]*x[(t+u)%len(x)] for u in range(len(w))) for t in range(len(x))]
def shift(x,a):return [x[(i-a)%len(x)] for i in range(len(x))]
x=[1,4,2,7,3,8];w=[2,-1,3]
for a in range(len(x)):assert circ(shift(x,a),w)==shift(circ(x,w),a)
pulse=[1,0,0,0,0,0]
assert pulse[::2]==[1,0,0]
assert shift(pulse,1)[::2]==[0,0,0]
def pool(x):return [max(x[i:i+2]) for i in range(0,len(x),2)]
assert pool([1,3,2,0])==pool([3,1,0,2])==[3,2]
assert pool([0,1,0,0])==[1,0] and pool([0,0,1,0])==[0,1]
print('Convolution outputs, receptive field, equivariance and pooling counterexamples passed')
