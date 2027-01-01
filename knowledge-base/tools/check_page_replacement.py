"""Small explicit replacement models, not kernel instrumentation."""
from fractions import Fraction as F

def simulate(seq,capacity,lru):
    queue=[];misses=0;trace=[]
    for page in seq:
        hit=page in queue
        if not hit:
            misses+=1
            if len(queue)==capacity:queue.pop(0)
            queue.append(page)
        elif lru:
            queue.remove(page);queue.append(page)
        trace.append((hit,''.join(queue)))
    return misses,trace
assert simulate('ABACAB',2,False)==(5,[(False,'A'),(False,'AB'),(True,'AB'),(False,'BC'),(False,'CA'),(False,'AB')])
assert simulate('ABACAB',2,True)==(4,[(False,'A'),(False,'AB'),(True,'BA'),(False,'AC'),(True,'CA'),(False,'AB')])
assert simulate('ABACB',2,False)[0]==3
assert simulate('ABACB',2,True)[0]==4
for lru in [False,True]:
 assert simulate('ABAB',2,lru)[0]==2
 assert simulate('ABACAB',3,lru)[0]==3
assert (0x1234//256,0x1234%256)==(0x12,0x34)
assert 0xAB*256+0x34==0xAB34
assert 100+F(1,10000)*2000000==300
assert 100+F(1,20000)*2000000==200
print('Replacement traces, counterexample, capacities, address and cost checks passed')
