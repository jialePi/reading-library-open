"""Checks application model, not validity of blockchain snapshots."""
import importlib.util
from pathlib import Path
spec=importlib.util.spec_from_file_location('chain_receipt',Path(__file__).resolve().parents[1]/'examples/chain_receipt.py')
m=importlib.util.module_from_spec(spec)
# dataclasses resolves the defining module through sys.modules.
import sys
sys.modules[spec.name]=m
spec.loader.exec_module(m)
rows=m.demonstration()
assert [r['depth'] for r in rows]==[1,2,2,2,0,2]
assert [r['review_required'] for r in rows]==[False,False,False,False,True,False]
a=[m.Block('a',('pay',)),m.Block('b',())]
r=m.Receipt('pay')
try:r.fulfill(a[:1])
except ValueError:pass
else:raise AssertionError('premature delivery')
assert r.fulfill(a)
assert r.observe(a[:1])['review_required']  # retained transaction but reduced depth
assert r.observe([])['review_required']
assert not r.fulfill(a)
for chain in [[m.Block('a',()),m.Block('a',())],[m.Block('a',('pay','pay'))]]:
 try:r.observe(chain)
 except ValueError:pass
 else:raise AssertionError('ambiguous snapshot accepted')
# Every position in a complete branch gives the independently derived height difference.
for length in range(1,21):
 for pos in range(length):
  chain=[m.Block(str(i),('pay',) if i==pos else ()) for i in range(length)]
  assert m.Receipt('pay').observe(chain)['depth']==length-pos
print('PASS: 210 depth cases, premature/duplicate delivery, reorg/removal/depth loss, malformed snapshots')
