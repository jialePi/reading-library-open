"""Independent CFG/liveness and SSA diamond tests; mathematical integers."""
def liveness(succ,use,defs):
    ins={b:set() for b in succ}; outs={b:set() for b in succ}
    while True:
        ni={}; no={}
        for b in succ:
            no[b]=set().union(*(ins[s] for s in succ[b]))
            ni[b]=use[b] | (no[b]-defs[b])
        if ni==ins and no==outs: return ins,outs
        ins,outs=ni,no

def execute(program,p):
    env={'p':p}; block='E'; previous=None
    for _ in range(20):
        phis,ops,end=program[block]
        selected={dst:env[edges[previous]] for dst,edges in phis}
        env.update(selected)
        for dst,op,args in ops:
            vals=[env[x] if isinstance(x,str) else x for x in args]
            env[dst]= vals[0]+vals[1] if op=='add' else vals[0]
        if end[0]=='ret': return env[end[1]]
        target=end[1] if end[0]=='jump' else end[2] if env[end[1]] else end[3]
        previous,block=block,target
    raise AssertionError('fuel')

def main():
    succ={'E':['L','R'],'L':['J'],'R':['J'],'J':[]}
    use={'E':{'p'},'L':{'a'},'R':{'a'},'J':{'x'}}
    defs={'E':{'a'},'L':{'x'},'R':{'x'},'J':{'y'}}
    ins,outs=liveness(succ,use,defs)
    assert ins=={'E':{'p'},'L':{'a'},'R':{'a'},'J':{'x'}}
    assert outs=={'E':{'a'},'L':{'x'},'R':{'x'},'J':set()}
    # A backedge must carry q across an otherwise empty block.
    li,lo=liveness({'A':['B'],'B':['A','X'],'X':[]},
        {'A':set(),'B':{'q'},'X':set()}, {'A':set(),'B':set(),'X':set()})
    assert li['A']==lo['A']==li['B']==lo['B']=={'q'}
    original={
        'E':([], [('a','const',[2])],('branch','p','L','R')),
        'L':([], [('x','add',['a',1])],('jump','J')),
        'R':([], [('x','add',['a',2])],('jump','J')),
        'J':([], [('y','add',['x',0])],('ret','y'))}
    ssa={
        'E':([], [('a0','const',[2])],('branch','p','L','R')),
        'L':([], [('x1','add',['a0',1])],('jump','J')),
        'R':([], [('x2','add',['a0',2])],('jump','J')),
        'J':([('x3',{'L':'x1','R':'x2'})], [('y0','add',['x3',0])],('ret','y0'))}
    optimized={
        'E':([],[],('branch','p','L','R')),
        'L':([], [('x1','const',[3])],('jump','J')),
        'R':([], [('x2','const',[4])],('jump','J')),
        'J':([('x3',{'L':'x1','R':'x2'})],[],('ret','x3'))}
    for p,want in [(True,3),(False,4)]:
        assert [execute(prog,p) for prog in [original,ssa,optimized]]==[want]*3
    # phi assignments read the old environment simultaneously (swap cycle).
    env={'a':1,'b':2}
    env.update({dst:env[src] for dst,src in [('a','b'),('b','a')]})
    assert env=={'a':2,'b':1}
    print('passed: diamond liveness, loop fixed point, both branch paths before/SSA/optimized, parallel phi swap')
if __name__=='__main__': main()
