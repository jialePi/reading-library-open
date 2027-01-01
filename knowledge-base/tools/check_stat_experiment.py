"""Checks exact test against independent hypergeometric counts and input failures."""
import importlib.util
from itertools import combinations, product
from math import comb
from pathlib import Path
import sys
spec = importlib.util.spec_from_file_location('stat_experiment', Path(__file__).resolve().parents[1]/'examples/stat_experiment/run.py')
m = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = m
spec.loader.exec_module(m)
assert m.run()['result'] == {'treated_successes':3,'control_successes':1,'treated_n':3,'control_n':3,'difference':'2/3','extreme_assignments':4,'possible_assignments':20,'one_sided_sharp_null_p':'1/5'}
count=0
ids=[str(i) for i in range(6)]
for outcomes in product((0,1), repeat=6):
 rows=[{'id':i,'outcome':y} for i,y in zip(ids,outcomes)]
 K=sum(outcomes)
 for group in combinations(ids,3):
  result=m.analyze(rows,group)
  k=result['treated_successes']
  oracle=sum(comb(K,j)*comb(6-K,3-j) for j in range(k,min(K,3)+1) if 0<=3-j<=6-K)
  assert result['extreme_assignments']==oracle
  assert result['possible_assignments']==20
  count+=1
for rows,treated in [([{'id':'a','outcome':1},{'id':'a','outcome':0}],['a']),([{'id':'a','outcome':1},{'id':'b','outcome':0}],['a','a']),([{'id':'a','outcome':1},{'id':'b','outcome':0}],['c']),([{'id':'a','outcome':True},{'id':'b','outcome':0}],['a'])]:
 try:m.analyze(rows,treated)
 except ValueError:pass
 else:raise AssertionError('invalid design accepted')
variant=[{'id':i,'outcome':y} for i,y in zip(ids,[1,0,1,0,1,0])]
assert m.analyze(variant,['0','2','4'])['one_sided_sharp_null_p']=='1/20'
print(f'PASS: {count} independent hypergeometric comparisons, worked case, variant and invalid-design cases')
