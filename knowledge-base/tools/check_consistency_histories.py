"""Exhaustive linearization search for tiny complete register histories."""
from itertools import permutations
# op=(kind,value,start,end); write always acknowledged, read value recorded.
def witness(h):
    for order in permutations(range(len(h))):
        pos={x:i for i,x in enumerate(order)}
        if any(h[i][3]<h[j][2] and pos[i]>pos[j] for i in order for j in order):continue
        state=0
        for i in order:
            kind,v,_,_=h[i]
            if kind=='w':state=v
            elif state!=v:break
        else:return order
    return None

def main():
    assert witness([('w',1,0,1),('r',1,2,3)]) is not None
    assert witness([('w',1,0,1),('r',0,2,3)]) is None
    for v in [0,1]: assert witness([('w',1,0,4),('r',v,1,2)]) is not None
    assert witness([('w',1,0,8),('r',1,1,2),('r',0,3,4)]) is None
    assert witness([('w',1,0,8),('r',0,1,2),('r',1,3,4)]) is not None
    # A session minimum version refuses to serve from a lagging replica.
    replicas=[(0,0),(1,10)]
    def read(replica,minimum):return replica if replica[0]>=minimum else None
    assert read(replicas[0],1) is None and read(replicas[1],1)==(1,10)
    # Eventual LWW convergence under all permutations, including duplicate delivery.
    updates=[((1,'A'),10),((1,'B'),20),((2,'A'),30)]
    for delivery in permutations(updates+[updates[0]]):
        state=((0,''),0)
        for u in delivery:state=max(state,u,key=lambda x:x[0])
        assert state==((2,'A'),30)
    print('passed6 register histories; session version gate;24 duplicate/reordered eventual merge schedules')
if __name__=='__main__':main()
