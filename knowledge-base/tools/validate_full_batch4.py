"""Incremental batch4 verification; skip only matching previously checked file hashes."""
import hashlib
import itertools
import json
import re
from pathlib import Path

KB = Path(__file__).resolve().parents[1]
OUT = KB / 'index/full-library-batch4-checks.json'
report = json.loads(OUT.read_text()) if OUT.exists() else {'batch': 4, 'units': {}}
path = 'topics/竞赛算法与刷题/前缀和与区间边界.md'
note = KB / path
digest = hashlib.sha256(note.read_bytes()).hexdigest()
old = report['units'].get('ALG-RANGE', {})
if old.get('sha256') != digest or old.get('status') != 'passed':
    env = {}
    for block in re.findall(r'```python\n(.*?)```', note.read_text(), re.S):
        exec(compile(block, str(note), 'exec'), env)
    cases = 0
    for n in range(9):
        a = [i % 3 - 1 for i in range(n)]
        tree = env['Fenwick'](a)
        for step in range(n + 1):
            if step < n:
                tree.add(step, -2)
                a[step] -= 2
            prefix = env['prefix_sums'](a)
            for left in range(n + 1):
                for right in range(left, n + 1):
                    assert tree.query(left, right) == env['range_sum'](prefix, left, right) == sum(a[left:right])
                    cases += 1
    for op, args in [('add', (-1, 1)), ('add', (2, 1)), ('query', (2, 1)), ('prefix', (3,))]:
        try:
            getattr(env['Fenwick']([1, 2]), op)(*args)
        except ValueError:
            pass
        else:
            raise AssertionError('bad bounds accepted')
    report['units']['ALG-RANGE'] = {'path': path, 'sha256': digest, 'status': 'passed', 'cases': cases, 'checks': 'Actual prefix and Fenwick code versus direct sum, lengths0..8 with updates and all intervals; invalid bounds.', 'limit': 'Not a generic segment tree implementation or fixed-width arithmetic test.'}

path = 'topics/数据结构与算法基础/前缀函数与KMP回退.md'
note = KB / path
if note.exists():
    digest = hashlib.sha256(note.read_bytes()).hexdigest()
    old = report['units'].get('ALG-STRING', {})
    if old.get('sha256') != digest or old.get('status') != 'passed':
        env = {}
        for block in re.findall(r'```python\n(.*?)```', note.read_text(), re.S):
            exec(compile(block, str(note), 'exec'), env)
        def strings(limit):
            return [''.join(s) for n in range(limit + 1) for s in itertools.product('ab', repeat=n)]
        cases = 0
        for pattern in strings(4):
            for i, value in enumerate(env['prefix_function'](pattern)):
                assert value == max(k for k in range(i + 1) if pattern[:k] == pattern[i+1-k:i+1])
            for text in strings(6):
                assert env['kmp_all'](text, pattern) == [i for i in range(len(text)+1) if text.startswith(pattern, i)]
                cases += 1
        report['units']['ALG-STRING'] = {'path': path, 'sha256': digest, 'status': 'passed', 'cases': cases, 'checks': 'Binary patterns0..4 and texts0..6 versus startswith, proper borders enumerated independently.', 'limit': 'Exact code-point matching, no normalization or byte-offset guarantee.'}

path = 'topics/数据结构与算法基础/三路分区与整数排序前提.md'
note = KB / path
if note.exists():
    digest = hashlib.sha256(note.read_bytes()).hexdigest()
    old = report['units'].get('ALG-SORT', {})
    if old.get('sha256') != digest or old.get('status') != 'passed':
        env = {}
        for block in re.findall(r'```python\n(.*?)```', note.read_text(), re.S):
            exec(compile(block, str(note), 'exec'), env)
        cases = 0
        for n in range(7):
            for values in itertools.product(range(3), repeat=n):
                actual = list(values)
                env['quicksort'](actual)
                assert actual == sorted(values)
                assert env['counting_sort'](values, 3) == sorted(values)
                cases += 1
        for values, bound in [([-1], 3), ([3], 3), ([], -1)]:
            try:
                env['counting_sort'](values, bound)
            except ValueError:
                pass
            else:
                raise AssertionError('invalid counting range accepted')
        report['units']['ALG-SORT'] = {'path': path, 'sha256': digest, 'status': 'passed', 'cases': cases, 'checks': 'All sequences0..6 over0..2, both sorts versus sorted; invalid counting bounds.', 'limit': 'No random-pivot expected-time or stable-record guarantee.'}

# Persist tests for the two final notes, including rejected input contracts.
import math
for key, filename in [('CP-NUMBER', '模运算与逆元条件'), ('CP-METHOD', '约束估算与暴力对照')]:
    path = f'topics/竞赛算法与刷题/{filename}.md'
    note = KB / path
    digest = hashlib.sha256(note.read_bytes()).hexdigest()
    env = {}
    for block in re.findall(r'```python\n(.*?)```', note.read_text(), re.S):
        exec(compile(block, str(note), 'exec'), env)
    cases = 0
    if key == 'CP-NUMBER':
        for a in range(-12, 13):
            for b in range(-12, 13):
                assert env['gcd'](a, b) == math.gcd(a, b)
                cases += 1
            for m in range(1, 13):
                for e in range(10):
                    assert env['modpow'](a, e, m) == pow(a, e, m)
                    cases += 1
            for m in range(2, 13):
                if math.gcd(a, m) == 1:
                    x = env['inverse'](a, m)
                    assert 0 <= x < m and a*x % m == 1
                else:
                    try: env['inverse'](a, m)
                    except ValueError: pass
                    else: raise AssertionError('nonunit accepted')
                cases += 1
        for name, args in [('modpow', (2, -1, 3)), ('modpow', (2, 1, 0)), ('inverse', (2, 1)), ('inverse', (2, -1))]:
            try: env[name](*args)
            except ValueError: pass
            else: raise AssertionError('invalid domain accepted')
        checks = '3900 gcd/modpow/inverse comparisons; four invalid-domain cases; note assertions.'
    else:
        for n in range(7):
            for values in itertools.product((-1, 0, 1), repeat=n):
                actual = list(values)
                assert env['brute'](actual) == env['fast'](actual)
                assert actual == list(values)
                cases += 1
        checks = '1093 arrays, lengths0..6 over -1,0,1; independent quadratic oracle, input unchanged; hand-worked assertions.'
    for target in re.findall(r'\]\(([^)]+)\)', note.read_text()):
        if '://' not in target:
            assert (note.parent / target.split('#')[0]).exists(), target
    report['units'][key] = {'path': path, 'sha256': digest, 'status': 'passed', 'cases': cases, 'checks': checks, 'limit': 'Finite Python integer tests; not a proof or fixed-width overflow/performance validation.'}

expected = ['ALG-RANGE', 'ALG-STRING', 'ALG-SORT', 'CP-METHOD', 'CP-NUMBER']
report['pending_units'] = [key for key in expected if report['units'].get(key, {}).get('status') != 'passed']
report['status'] = 'partial' if report['pending_units'] else 'passed'
OUT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
print('Batch4:', report['status'], '; verified hashes preserve existing test evidence.')
