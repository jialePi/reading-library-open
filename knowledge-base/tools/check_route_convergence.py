import heapq, math
G={'A':{'B':1,'C':4},'B':{'A':1,'C':2,'D':6},'C':{'A':4,'B':2,'D':1},'D':{'B':6,'C':1}}
d={u:0 if u=='D' else G[u].get('D',math.inf) for u in G}
history=[d.copy()]
for _ in range(3):
    d={u:0 if u=='D' else min(c+d[v] for v,c in G[u].items()) for u in G}
    history.append(d.copy())
assert [h['A'] for h in history]==[math.inf,5,4,4]
assert [h['B'] for h in history]==[6,3,3,3]
def shortest(start):
    dist={start:0};q=[(0,start)]
    while q:
        cost,u=heapq.heappop(q)
        if cost!=dist[u]:continue
        for v,w in G[u].items():
            if cost+w<dist.get(v,math.inf):
                dist[v]=cost+w;heapq.heappush(q,(cost+w,v))
    return dist['D']
assert d=={u:shortest(u) for u in G}
a,b=math.inf,2;trace=[]
for i in range(14):
    if i%2==0:a=min(16,b+1);trace.append(a)
    else:b=min(16,a+1);trace.append(b)
assert trace==list(range(3,17))
def walk(table):
    node='A';seen=[]
    while node!='D':
        if node in seen:return seen+[node],True
        seen.append(node);node=table[node]
    return seen+['D'],False
assert walk({'A':'B','B':'A'})==(['A','B','A'],True)
assert walk({'A':'D','B':'A'})==(['A','D'],False)
print('distance-vector/Dijkstra agreement and two routing-loop counterexamples passed')
