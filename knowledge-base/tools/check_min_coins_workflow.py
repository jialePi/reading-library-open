"""Compare optimized solver to independent exhaustive count vectors and CLI behavior."""
import importlib.util
import itertools
from pathlib import Path
import subprocess
import sys

root = Path(__file__).resolve().parents[1]
path = root / 'examples/min_coins_workflow.py'
spec = importlib.util.spec_from_file_location('coin_workflow', path)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

cases = 0
for flags in itertools.product((False, True), repeat=6):
    coins = [i + 1 for i, present in enumerate(flags) if present]
    for target in range(16):
        expected = m.brute_min_count(coins, target)
        count, witness = m.min_coins_with_witness(coins, target)
        assert count == expected, (coins, target, count, expected)
        if count is None:
            assert witness == []
        else:
            assert len(witness) == count and sum(witness) == target
            assert witness == sorted(witness) and all(c in coins for c in witness)
        cases += 1

assert m.min_coins_with_witness([1, 3, 4], 6) == (2, [3, 3])
assert m.min_coins_with_witness([6, 4], 3) == (None, [])
assert m.min_coins_with_witness([], 0) == (0, [])
assert m.min_coins_with_witness([4, 4, 6], 8) == (2, [4, 4])
for coins, target in [([0, 1], 3), ([-1, 2], 3), ([True, 2], 3), ([1.0], 3), ([1], -1), ([1], True), ('123', 3), ([1], m.MAX_TARGET + 1)]:
    try:
        m.min_coins_with_witness(coins, target)
    except ValueError:
        pass
    else:
        raise AssertionError('bad library input accepted')


def process(data):
    return subprocess.run([sys.executable, str(path)], input=data, text=True, capture_output=True, check=False)

for data, output in [('3 6 1 3 4\n', '2\n3 3\n'), ('2 3 4 6\n', 'impossible\n'), ('0 0\n', '0\n'), ('3 8 4 4 6\n', '2\n4 4\n')]:
    p = process(data)
    assert (p.returncode, p.stdout, p.stderr) == (0, output, ''), (data, p)
for data in ['3 6 1 3\n', '2 3 4 6 8\n', '1 -1 3\n', '1 2 0\n', '1 2 word\n', '1 2 1_0\n', '', '1 200001 1\n']:
    p = process(data)
    assert p.returncode == 2 and p.stdout == '' and p.stderr.startswith('input error:'), (data, p)
print(f'PASS: {cases} exhaustive differential cases, witness invariants, library and process boundaries')
