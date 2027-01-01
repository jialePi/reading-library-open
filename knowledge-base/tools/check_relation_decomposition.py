from itertools import combinations

def closure(x,f):
    result=set(x)
    while True:
        old=result.copy()
        for left,right in f:
            if set(left)<=result:result.update(right)
        if old==result:return result

def keys(attrs,f):
    found=[]
    for n in range(len(attrs)+1):
        for parts in combinations(attrs,n):
            s=set(parts)
            if closure(s,f)==set(attrs) and not any(k<=s for k in found):found.append(s)
    return found
assert keys('ENDL',[('E','ND'),('D','L')])==[{'E'}]
assert keys('ABC',[('AB','C'),('C','B')])==[{'A','B'},{'A','C'}]
assert closure('AB',[('C','B')])=={'A','B'}
original={(1,'林',10,'东楼'),(2,'陈',10,'东楼'),(3,'林',20,'西楼')}
employees={row[:3] for row in original};departments={(row[2],row[3]) for row in original}
joined={(e,n,d,l) for e,n,d in employees for dept,l in departments if d==dept}
assert joined==original
r={('a1','b','c1'),('a2','b','c2')}
ab={(a,b) for a,b,c in r};bc={(b,c) for a,b,c in r}
spurious={(a,b,c) for a,b in ab for b2,c in bc if b==b2}
assert len(spurious)==4 and len(spurious-r)==2
cb={('c1','b'),('c2','b')};ac={('a','c1'),('a','c2')}
assert len({c for c,b in cb})==len(cb) # C determines B locally
joined={(a,b,c) for a,c in ac for c2,b in cb if c==c2}
assert len({(a,b) for a,b,c in joined})==1 and len({c for a,b,c in joined})==2
print('candidate keys, lossless instance, spurious join and dependency counterexample passed')
