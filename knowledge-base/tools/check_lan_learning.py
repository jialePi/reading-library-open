import ipaddress
from fractions import Fraction
from itertools import product
net=ipaddress.ip_network('192.0.2.0/24')
def next_hop(dst):return dst if ipaddress.ip_address(dst) in net else '192.0.2.1'
assert next_hop('192.0.2.20')=='192.0.2.20'
assert next_hop('198.51.100.8')=='192.0.2.1'
table={};ports={1,2,3}
def frame(src,dst,ingress):
    table[src]=ingress
    if dst=='broadcast' or dst not in table:return ports-{ingress}
    return {table[dst]}-{ingress}
assert frame('A','B',1)=={2,3} and table=={'A':1}
assert frame('B','A',2)=={1}
assert frame('C','B',3)=={2}
assert frame('A','broadcast',1)=={2,3}
assert frame('C','B',2)==set() and table['C']==2
remaining=5
for free in [True,True,False,False,False]:
    if free:remaining-=1
assert remaining==3
for slots in [8,16]:
    matches=sum(a==b for a,b in product(range(slots),repeat=2))
    assert Fraction(matches,slots**2)==Fraction(1,slots)
    assert Fraction(sum(range(slots)),slots)==Fraction(slots-1,2)
print('ARP next-hop, MAC learning/flooding and simplified backoff checks passed')
