from pathlib import Path
import json,re,hashlib,itertools
from urllib.parse import unquote
b=Path(__file__).resolve().parents[1]; d=json.loads((b/'index/pilot-run20.json').read_text()); results=[]
for item in d['items'][15:]:
 p=b/item['path']; t=p.read_text(); ns={}
 for code in re.findall(r'```python\n(.*?)```',t,re.S): exec(compile(code,str(p),'exec'),ns)
 count=0
 if item['order']==16:
  from fractions import Fraction as F
  assert ns['arrival'](4000,[2000000,1000000],[F(3,1000)]*2)==F(12,1000)
  assert ns['arrival'](8000,[2000000,1000000],[F(0),F(3,1000)])==F(15,1000); count=5
 elif item['order']==17:
  for ttl in range(10):
   for elapsed in range(12):
    got=ns['cache_lookup'](('x',100,ttl),100+elapsed)
    assert got==(('x',ttl-elapsed) if elapsed<ttl else None); count+=1
 elif item['order']==18:
  routes=ns['routes']
  for perm in itertools.permutations(routes):
   for addr,expected in [('10.2.3.0','C'),('10.2.3.255','C'),('10.2.4.0','B'),('10.255.255.255','A'),('11.0.0.0','D')]:
    assert ns['next_hop'](addr,perm)==expected; count+=1
  assert ns['next_hop']('10.2.3.9',routes+[('10.2.3.9/32','H')])=='H'
  for invalid in [[('10.2.3.9/24','X')],routes+routes]:
   try: ns['next_hop']('10.2.3.9',invalid)
   except ValueError: pass
   else: raise AssertionError('invalid route accepted')
 elif item['order']==19:
  vertices='ABCD'; pool=list(itertools.combinations(vertices,2))
  for mask in range(64):
   edges=[e for i,e in enumerate(pool) if mask>>i&1]; parent={v:v for v in vertices}
   def root(v):
    while parent[v]!=v: v=parent[v]
    return v
   cycle=False
   for u,v in edges:
    a,c=root(u),root(v)
    if a==c: cycle=True
    else: parent[a]=c
   oracle=not cycle and len({root(v) for v in vertices})==1
   assert ns['is_tree'](vertices,edges)==oracle; count+=1
 else:
  for a,c,o,m in itertools.product((False,True),repeat=4):
   expected=False
   if a:
    if c:
     if o: expected=True
     elif m: expected=True
   assert ns['allow_read'](a,c,o,m)==expected; count+=1
 for link in re.findall(r'\]\(([^)]+)\)',t):
  if '://' not in link: assert (p.parent/unquote(link.split('#')[0])).exists(),link
 results.append({'order':item['order'],'path':item['path'],'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'cases':count,'result':'passed'})
(b/'index/pilot-run20-batch4-checks.json').write_text(json.dumps({'results':results,'methods':['16 exact rational calculations and exercise results','17 TTL expiry boundaries 120 cases','18 all table permutations, prefix boundaries, /32 and invalid inputs','19 independent union-find connectivity/cycle oracle on all 64 four-node graphs','20 all 16 policy truth-table combinations'],'limitations':['No live DNS, router, STP or TLS deployment tested; these are explicit educational models.','Internet source locations were checked during authoring; local link checks do not revalidate external availability.']},ensure_ascii=False,indent=2)+'\n'); print('Batch 4 passed',[(r['order'],r['cases']) for r in results])
