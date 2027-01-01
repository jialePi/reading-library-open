"""Finite checks of an independent arithmetic semantics and its derivations."""
from itertools import product
N=lambda n:('n',n)
def ev(e):
    if e[0]=='n':return e[1]
    a,b=ev(e[1]),ev(e[2]);return a+b if e[0]=='+' else a*b
def derive(e):
    if e[0]=='n':return (e,e[1],())
    a,b=derive(e[1]),derive(e[2]);return (e,a[1]+b[1] if e[0]=='+' else a[1]*b[1],(a,b))
def valid(d):
    e,n,kids=d
    if e[0]=='n':return not kids and n==e[1]
    if len(kids)!=2 or not all(valid(k) for k in kids):return False
    a,b=kids
    return a[0]==e[1] and b[0]==e[2] and n==(a[1]+b[1] if e[0]=='+' else a[1]*b[1])
def opt(e):
    if e[0]=='n':return e
    a,b=opt(e[1]),opt(e[2])
    return b if e[0]=='+' and a==N(0) else (e[0],a,b)
def small(e):
    if e[0]=='n':return None
    op,a,b=e
    if a[0]!='n':return (op,small(a),b)
    if b[0]!='n':return (op,a,small(b))
    return N(a[1]+b[1] if op=='+' else a[1]*b[1])
def main():
    terms=[N(0),N(1),N(2)]
    for _ in range(2):terms=[N(0),N(1),N(2)]+[(op,a,b) for op in ['+','*'] for a,b in product(terms,repeat=2)]
    for e in terms:
        d=derive(e);assert valid(d) and d[1]==ev(e)
        assert not valid((e,d[1]+1,d[2]))
        assert ev(opt(e))==ev(e)
        t=e
        while t[0]!='n':
            u=small(t);assert ev(u)==ev(t);t=u
        assert t[1]==ev(e)
    assert opt(('+',N(0),('*',N(2),('+',N(0),N(3)))))==('*',N(2),N(3))
    print(f'passed {len(terms)} terms: derivation checking/forgery rejection, evaluator agreement, optimization, small-step consistency')
if __name__=='__main__':main()
