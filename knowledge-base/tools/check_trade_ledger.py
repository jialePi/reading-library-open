import importlib.util
import sys
from pathlib import Path
spec=importlib.util.spec_from_file_location('trade_ledger',Path(__file__).resolve().parents[1]/'examples/trade_ledger.py')
m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m)
f1=m.Fill('e1',4,60,1002,12);f2=m.Fill('e2',5,30,1005,8)
r=m.report()
assert r['ledger']['history']==[{'id':'e1','cash_cents':139868,'position':60},{'id':'e2','cash_cents':109710,'position':90}]
assert (r['equity_cents'],r['paper_equity_cents'],r['shortfall_cents'])==(200430,200800,370)
assert (r['price_cost_cents'],r['opportunity_cents'],r['fees_cents'])==(270,80,20)
assert m.replay([f1,f2])==m.replay([f1,f1,f2,f2])
for fills,kw in [([f1],{'available':4}),([m.Fill('x',2,1,1000,0)],{}),([f1,m.Fill('e1',4,61,1002,12)],{}),([m.Fill('x',4,101,1000,0)],{}),([f1],{'initial_cash':100}),([m.Fill('x',4,1,1000,-1)],{})]:
 try:m.replay(fills,**kw)
 except ValueError:pass
 else:raise AssertionError('bad input accepted')
# Independent portfolio-wealth identity over varying fills and terminal marks.
for q in range(101):
 for price in (990,1000,1010):
  for mark in (950,1000,1050):
   fills=[] if q==0 else [m.Fill('x',4,q,price,7)]
   a=m.replay(fills);fees=7 if q else 0
   actual=a['cash_cents']+q*mark
   ideal=200000-100*1000+100*mark
   assert ideal-actual==q*(price-1000)+(100-q)*(mark-1000)+fees
print('PASS: ledger hand values, duplicate/conflict/time/cash/quantity failures, 909 wealth identities')
