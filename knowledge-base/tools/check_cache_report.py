"""Independent timestamp oracle plus hand-derived cases; no performance claim."""
import importlib.util
import itertools
from pathlib import Path

root = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('cache_report', root/'examples/cache_report/run.py')
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


def oracle(trace, capacity, policy):
    stamps = {}
    misses = 0
    for t, key in enumerate(trace):
        if key not in stamps:
            misses += 1
            if len(stamps) == capacity:
                del stamps[min(stamps, key=stamps.get)]
            stamps[key] = t
        elif policy == 'LRU':
            stamps[key] = t
    return misses


cases = 0
for n in range(8):
    for trace in itertools.product(range(3), repeat=n):
        for capacity in (1, 2, 3):
            for policy in ('FIFO', 'LRU'):
                assert m.simulate(trace, capacity, policy) == oracle(trace, capacity, policy)
                cases += 1
cycle = [1,2,3,4,1,2,5,1,2,3,4,5]
assert [m.simulate(cycle,c,p) for c,p in [(3,'FIFO'),(3,'LRU'),(4,'FIFO'),(4,'LRU')]] == [9,10,10,8]
assert m.simulate([1,2,3,1,4,1],3,'FIFO') == 5
assert m.simulate([1,2,3,1,4,1],3,'LRU') == 4
for bad in (0, -1, 1.5, True):
    try:
        m.simulate([],bad,'FIFO')
    except ValueError:
        pass
    else:
        raise AssertionError('invalid capacity accepted')
assert m.run() == m.run()
print(f'PASS: {cases} independent-oracle comparisons; hand cases; invalid capacities; repeatability')
