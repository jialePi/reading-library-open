"""Independent finite tests for the note's Num/Bool/let calculus, not a proof."""
import random
N=lambda n: ('num',n)
B=lambda b: ('bool',b)
X=lambda x: ('var',x)
def value(e): return e[0] in ('num','bool')
def typeof(e,g=None):
    g={} if g is None else g
    k,*a=e
    if k=='num': return 'Num'
    if k=='bool': return 'Bool'
    if k=='var':
        if a[0] not in g: raise TypeError('unbound')
        return g[a[0]]
    if k=='add':
        if typeof(a[0],g)!= 'Num' or typeof(a[1],g)!='Num': raise TypeError('add')
        return 'Num'
    if k=='if':
        c,t,f=a
        if typeof(c,g)!='Bool': raise TypeError('condition')
        u,w=typeof(t,g),typeof(f,g)
        if u!=w: raise TypeError('branches')
        return u
    if k=='let':
        x,r,b=a
        return typeof(b,{**g,x:typeof(r,g)})
    raise ValueError(k)
def subst(e,x,v):
    assert value(v) # all values in this language are closed
    k,*a=e
    if value(e): return e
    if k=='var': return v if a[0]==x else e
    if k=='let':
        y,r,b=a
        return ('let',y,subst(r,x,v),b if y==x else subst(b,x,v))
    return (k,*(subst(z,x,v) for z in a))
def step(e):
    k,*a=e
    if value(e) or k=='var': return None
    if k=='let':
        x,r,b=a
        if value(r): return subst(b,x,r)
        s=step(r)
        return None if s is None else ('let',x,s,b)
    if k=='if':
        c,t,f=a
        if c[0]=='bool': return t if c[1] else f
        s=step(c)
        return None if s is None else ('if',s,t,f)
    l,r=a
    if not value(l):
        s=step(l)
        return None if s is None else ('add',s,r)
    if not value(r):
        s=step(r)
        return None if s is None else ('add',l,s)
    return N(l[1]+r[1]) if l[0]==r[0]=='num' else None

def evaluate(e):
    t=typeof(e)
    for _ in range(1000):
        if value(e): return e
        e=step(e)
        assert e is not None, 'progress failure'
        assert typeof(e)==t, 'preservation failure'
    raise AssertionError('test fuel exhausted')

rng=random.Random(160)
def generate(depth):
    if depth==0: return rng.choice([N(0),N(2),B(True),B(False),X('x'),X('y')])
    k=rng.randrange(4)
    if k==0: return generate(0)
    if k==1: return ('add',generate(depth-1),generate(depth-1))
    if k==2: return ('if',*(generate(depth-1) for _ in range(3)))
    return ('let',rng.choice(['x','y']),generate(depth-1),generate(depth-1))

def main():
    example=('let','x',('add',N(1),N(2)),('if',B(True),('add',X('x'),N(4)),N(0)))
    assert evaluate(example)==N(7)
    shadow=('let','x',N(1),('let','x',('add',X('x'),N(1)),X('x')))
    assert evaluate(shadow)==N(2)
    assert subst(('let','x',X('x'),X('x')),'x',N(9))==('let','x',N(9),X('x'))
    for bad in [('add',B(True),N(1)),('if',N(0),N(1),N(2)),('if',B(True),N(1),B(False)),X('x')]:
        try: typeof(bad)
        except TypeError: pass
        else: raise AssertionError('accepted ill-typed term')
    assert step(('add',B(True),N(1))) is None
    assert evaluate(('if',B(True),N(1),('add',N(2),N(3))))==N(1)
    typed=substitutions=0
    for _ in range(12000):
        e=generate(4)
        try: typeof(e)
        except TypeError: pass
        else:
            typed+=1; evaluate(e)
        for v in [N(3),B(False)]:
            g={'y':'Bool','x':typeof(v)}
            try: t=typeof(e,g)
            except TypeError: continue
            assert typeof(subst(e,'x',v),{'y':'Bool'})==t
            substitutions+=1
    assert typed>1000 and substitutions>3000
    print(f'passed: {typed} closed typed terms; {substitutions} substitution cases; shadowing and rejection cases')
if __name__=='__main__': main()
