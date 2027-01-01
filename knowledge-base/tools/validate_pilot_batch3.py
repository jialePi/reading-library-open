from pathlib import Path
import json,re,hashlib,itertools
from urllib.parse import unquote
b=Path(__file__).resolve().parents[1]; d=json.loads((b/'index/pilot-run20.json').read_text()); report=[]
for item in d['items'][10:15]:
 p=b/item['path']; t=p.read_text(); ns={}
 for code in re.findall(r'```python\n(.*?)```',t,re.S): exec(compile(code,str(p),'exec'),ns)
 count=0
 if item['order']==11:
  for n in range(5):
   for a in itertools.product((-2,0,3),repeat=n):
    sums={sum(a[i] for i in range(n) if mask>>i&1) for mask in range(1<<n)}
    for target in range(-9,14): assert ns['subset_sum'](a,target)==(target in sums); count+=1
 elif item['order']==12:
  pool=list(itertools.combinations(range(5),2))
  for mask in range(1<<len(pool)):
   a=[x for i,x in enumerate(pool) if mask>>i&1]; best=0
   for m in range(1<<len(a)):
    s=sorted(x for i,x in enumerate(a) if m>>i&1)
    if all(s[i][1]<=s[i+1][0] for i in range(len(s)-1)): best=max(best,len(s))
   assert len(ns['schedule'](a))==best; count+=1
 elif item['order']==13:
  for mask in range(512):
   g=[[v for v in range(3) if mask>>(u*3+v)&1] for u in range(3)]
   reach=[[v in g[u] for v in range(3)] for u in range(3)]
   for k in range(3):
    for u in range(3):
     for v in range(3): reach[u][v] |= reach[u][k] and reach[k][v]
   assert ns['has_cycle'](g)==any(reach[i][i] for i in range(3)); count+=1
 elif item['order']==14:
  edges=[(u,v) for u in 'ABC' for v in 'ABC' if u!=v]
  for weights in itertools.product((None,0,2),repeat=6):
   g={u:[] for u in 'ABC'}; dist={(u,v):(0 if u==v else float('inf')) for u in 'ABC' for v in 'ABC'}
   for (u,v),w in zip(edges,weights):
    if w is not None: g[u].append((v,w)); dist[u,v]=w
   for k in 'ABC':
    for u in 'ABC':
     for v in 'ABC': dist[u,v]=min(dist[u,v],dist[u,k]+dist[k,v])
   for u in 'ABC':
    for v in 'ABC': assert ns['ucs'](g,u,v)==(None if dist[u,v]==float('inf') else dist[u,v]); count+=1
  try: ns['ucs']({'S':[('G',-1)]},'S','G')
  except ValueError: pass
  else: raise AssertionError('negative not rejected')
 else: count=2
 for link in re.findall(r'\]\(([^)]+)\)',t):
  if '://' not in link: assert (p.parent/unquote(link.split('#')[0])).exists(),link
 report.append({'order':item['order'],'path':item['path'],'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'cases':count,'result':'passed'})
(b/'index/pilot-run20-batch3-checks.json').write_text(json.dumps({'results':report,'methods':['11: exhaustive subset oracle, signed values and zero','12: exhaustive compatible subset maximum','13: transitive closure cycle oracle including self-loops','14: Floyd-Warshall distance oracle, zero edges and disconnection; negative rejection','15: two prescribed augmentations with capacity/conservation assertions'],'limitations':['Finite exhaustive domains do not prove all inputs.','Flow example tests augmentation only, not a general max-flow search.']},ensure_ascii=False,indent=2)+'\n')
print([(x['order'],x['cases']) for x in report])
