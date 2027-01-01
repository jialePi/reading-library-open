from fractions import Fraction as F
ranked=['D3','D2','D1','D4']
assert 'D1' not in ranked[:2] and 'D1' in ranked[:3]
metadata={'D1':('X2',2026,'before'),'D2':('X2',2026,'after'),'D3':('X2',2023,'before'),'D4':('X3',2026,'before')}
assert [d for d in ranked if metadata[d]==('X2',2026,'before')]==['D1']
relevant={'A','C'};retrieved=['A','B','D'];hits=len(relevant&set(retrieved))
assert F(hits,len(retrieved))==F(1,3)
assert F(hits,len(relevant))==F(1,2)
def rr(order):return next((F(1,i+1) for i,x in enumerate(order) if x in relevant),F(0))
assert rr(retrieved)==1 and rr(['B','D','A'])==F(1,3)
assert 1000-200-300==500
assert 300+180<=500<300+250
print('Candidate ceiling, scope filtering, retrieval metrics and context budget passed')
