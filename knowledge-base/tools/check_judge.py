"""用临时浏览器和进度记录核对第一周离线练习器。"""

from http.server import ThreadingHTTPServer
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Thread
from unittest.mock import patch

from check_week1_practice import INVALID, VALID
from project_checks import KB, need

sys.path.insert(0, str(KB.parent))
import reader
import reader_assets
import study


def check_worker(page, reference):
    """Compare both values and types with the local checker, including every invalid case."""
    summary = [str(row[1]) for row in VALID] + ["ValueError"] * len(INVALID)
    positions = [str(row[2]) for row in VALID] + ["ValueError"] * len(INVALID)
    inputs = [row[0] for row in VALID] + INVALID
    for task, expected in (("summarize", summary), ("first_peak", positions)):
        rows = page.evaluate("""async ({task, inputs, code}) => {
          const worker = new Worker("/judge-worker.js");
          try {
            const results = [];
            for (const input of inputs) {
              const answer = await new Promise((resolve, reject) => {
                worker.onmessage = e => resolve(e.data);
                worker.onerror = () => reject(Error("worker"));
                worker.postMessage({code, input, task, mode:"run"});
              });
              if (!answer.passed || answer.actual !== answer.expected) throw Error(JSON.stringify(answer));
              results.push(answer.actual);
            }
            return results;
          } finally { worker.terminate(); }
        }""", {"task": task, "inputs": inputs, "code": reference})
        need(rows == expected, f"{task} 与本机自测不符")
    print("PASS 两个函数与本机第一周自测的 7 组合法、17 组非法输入逐项一致")


def check_semantics(page):
    """Only these fixed, synthetic snippets run on CPython. Never pass editor text here."""
    samples = [
        "print('  ab  '.lstrip(), '  ab  '.rstrip(), 'xxabxx'.lstrip('x'), 'xxabxx'.rstrip('x'))",
        "print('abc'.removesuffix('bc'), 'abc'.removesuffix(''), 'abc'.removeprefix('ab'), 'abc'.removeprefix(''))",
        "print('hello'.startswith(('he', 'wo')), 'hello'.endswith(('lo', 'x')), 'hello'.startswith('el', 1, 3), 'hello'.endswith('ll', 0, 4))",
        "print('a\\nb\\r\\nc\\rd\\n'.splitlines(), 'a\\nb\\r\\nc\\rd\\n'.splitlines(keepends=True), ''.splitlines(), '\\n'.splitlines())",
        "print('aaa'.replace('a', 'b', 2), 'ab'.replace('', '-'), 'ab'.replace('', '-', 2), 'AbC'.lower())",
        "'abc'.removesuffix(123)",
        "'abc'.startswith([1])",
        "'abc'.replace('a', 1)",
        "print(repr(1 / 2), repr(6 / 3), repr(-0.0), repr(0.0), repr(float('inf')), repr(float('-inf')), repr(float('nan')))",
        "print(repr(1e15), repr(1e16), repr(1e-4), repr(1e-5), repr(1e20), repr(104 / 3))",
        "print(1 == 1.0, 0 == -0.0, float('nan') == float('nan'), float('nan') != float('nan'), float('nan') < 1, float('nan') <= 1, float('nan') >= 1, float('nan') > 1)",
        "x = float('nan')\nprint(x == x, x != x)",
        "print(repr(7.5 // 2), repr(-7.5 // 2), repr(7.5 % 2), repr(-7.5 % 2), repr(7 // 2.0), repr(7 % 2.0), repr(-7.0 // 2.0))",
        "print(repr(round(0.5)), repr(round(1.5)), repr(round(2.5)), repr(round(-0.5)), repr(round(-1.5)), repr(round(-2.5)))",
        "print(repr(round(2.675, 2)), repr(round(1.25, 1)), repr(round(1.35, 1)), repr(round(123, -1)), repr(round(125, -1)), repr(round(135, -1)), repr(round(1.5, 0)), repr(round(1.0, None)))",
        "print(int(3.9), int(-3.9), int(0.0), repr(float()), repr(float(' 3.5 ')), repr(float('1_000.5')), repr(float('Infinity')), repr(float('-NaN')))",
        "print(bool(0.0), bool(-0.0), bool(0.1), bool(float('nan')), repr(abs(-3.5)), repr(abs(-0.0)))",
        "print({1: 'a', 1.0: 'b', 1.5: 'c'}, {'a': 1, **{'b': 2, 'a': 3}}, {**{'x': 1}, 'y': 2})",
        "{'a': 1, **[1, 2]}",
        "print(2 ** 10, (-2) ** 3, -2 ** 2, 2 ** 0, repr(2 ** -1), repr(4.0 ** 0.5), 0 ** 0, repr(0.0 ** 0), 2 ** 3 ** 2)",
        "x = 5\nx /= 2\ny = 3\ny **= 2\nprint(repr(x), y)",
        "print(float('1_.0'))",
        "print(float('_1'))",
        "print(int(float('inf')))",
        "print(int(float('nan')))",
        "print(round(float('inf')))",
        "print(round(float('nan')))",
        "print(0 ** -1)",
        "print(1.0 // 0)",
        "print(1.0 % 0)",
        "print(1e308 / 0.1)",
        "print(1e308 ** 2)",
        "print({}, {'a': 1}, {'a': 1,}, {1: 'a', True: 'b'}, dict(), dict([('a', 1)], b=2), dict({'a': 1}, a=2))",
        "print({k: k * 2 for k in range(3)}, {k: v for k, v in [('x', 1), ('y', 2)] if v > 1})",
        "def mark(x):\n    print(x)\n    return x\nd = {mark('k1'): mark('v1'), mark('k2'): mark('v2')}\nc = {mark(k): mark(k * 2) for k in [1, 2]}\nprint(d, c)",
        "d = {'a': 1}\nd['a'] += 2\nd['b'] = 5\nprint(d, d['a'], d.get('c'), d.get('c', 9), d.setdefault('c', 7), d.setdefault('c', 8), d)",
        "d = {'a': 1, 'b': 2}\nprint(d.pop('a'), d.pop('z', 9), d)",
        "d = {'a': 1}\nprint(d.pop('z'))",
        "d = {'a': 1}\nprint(d['z'])",
        "print(str(KeyError('x')), str(KeyError(1)), repr(KeyError('x')))",
        "d = {'a': 1}\nd.update({'b': 2}, c=3)\nd.update([('d', 4)])\ncp = d.copy()\ncp.clear()\nprint(d, cp)",
        "d = {'a': 1, 'b': 2}\nks, vs, it = d.keys(), d.values(), d.items()\nd['c'] = 3\nprint(list(ks), list(vs), list(it), len(ks), bool(ks), list(reversed(d)), list(reversed(it)))",
        "d = {'a': 1, 'b': 2}\nprint('a' in d, 'z' not in d, 'a' in d.keys(), 2 in d.values(), ('a', 1) in d.items(), [] in d.items(), ('a', []) in {'a': []}.items())",
        "print([] in {}.keys())",
        "print(([], 1) in {}.items())",
        "print([] in {})",
        "print([] in set())",
        "v = {'a': 1}.values()\nprint({'a': 1}.keys() == {'a'}, {'a': 1}.items() == {('a', 1)}, {'a': 1}.values() == {'a': 1}.values(), v == v, {'a': 1}.keys() == {'a': 2}.keys(), {'a': 1}.items() == {'a': 1}.items())",
        "d = {'a': []}\nprint(d.items() == {'a': []}.items(), d.items() == {('a', 1)})",
        "print(sorted({'a': 1}.keys() | {'b'}), sorted({'a': 1}.keys() & {'a', 'b'}), sorted({'a': 1}.keys() - {'a'}), sorted({'a': 1}.keys() ^ {'a', 'b'}), sorted({'a': 1}.keys() | ['b']))",
        "d1 = {'a': 1}\nd2 = {'b': 2, 'a': 3}\nprint(d1 | d2, d1)\nd1 |= d2\nd1 |= [('c', 4)]\nprint(d1)",
        "print({'a': 1} | [('b', 2)])",
        "d = {}\nd['self'] = d\nprint(repr(d), d == d)",
        "d = {[1]: 2}",
        "d = {(1, [2]): 3}",
        "d = {'a': 1}\nit = iter(d)\nd['a'] = 2\nprint(list(it))",
        "d = {'a': 1}\ntry:\n    for k in d:\n        d['b'] = 2\nexcept RuntimeError:\n    print('dict-mut')",
        "print(dict(123))",
        "print(dict([('a',)]))",
        "print(set(), {1, 2, 1}, {1,}, {1, True}, sorted({x % 3 for x in range(5)}), len({1, 2, 2}))",
        "s = set()\ns.add('b')\ns.add('a')\ns.discard('c')\ns.discard('a')\nprint(sorted(s), 'b' in s, 'a' not in s, len(s), bool(s), bool(set()))",
        "s = {1}\nprint(s.pop(), s)",
        "set().pop()",
        "{1}.remove(2)",
        "set().discard([1])",
        "s = {1, 2}\ns.update([3], (4,))\ncp = s.copy()\ncp.clear()\nprint(sorted(s), cp, sorted(s.union([5], (6,))), sorted(s.intersection([2, 3], {2})), sorted(s.difference([1, 4])))",
        "print({1}.issubset([1, 2]), {1}.issuperset([1]), {1} <= {1, 2}, {1} < {1, 2}, {1} < {1}, {1, 2} >= {1}, {1, 2} > {1}, {1} <= {2})",
        "print(sorted({1, 2} | {2, 3}), sorted({1, 2} & {2, 3}), sorted({1, 2} - {2}), sorted({1, 2} ^ {2, 3}))",
        "s = {1, 2}\ns |= {3}\ns &= {2, 3, 4}\ns -= {2}\ns ^= {3, 5}\nprint(sorted(s))",
        "s = set()\ns |= [1]",
        "print({1, 2} < [1, 2, 3])",
        "print({1}[0])",
        "print(reversed({1, 2}))",
        "s = {[1]}",
        "s = {1, 2}\ntry:\n    for x in s:\n        s.add(3)\nexcept RuntimeError:\n    print('set-mut')",
        "print(6 | 3, 6 & 3, 6 ^ 3, True | False)",
        "{}.append(int('bad'))",
        "[].add(int('bad'))",
        "set().get(int('bad'))",
        "rows = [('Math', 20), ('Reading', 0), ('Math', 15)]\ntotals = {}\ncounts = {}\nfor sub, mins in rows:\n    totals[sub] = totals.get(sub, 0) + mins\n    counts[sub] = counts.get(sub, 0) + 1\nprint([(k, counts[k], totals[k]) for k in totals])",
        "{('a', 1)} == {'a': []}.items()",
        "print(sorted({'b': 1, 'a': 2}), ','.join({'x': 1, 'y': 2}), sorted({3, 1, 2}))",
        "a, b = {'x': 1, 'y': 2}\nprint(a, b)",
        "print(repr(True | False), repr(True & False), repr(True ^ False), repr(True | 0))",
        "{'a': 1}.index('a')",
        "{1}.count(1)",
        "print(repr(1), repr('a'), repr([1]))",
        "repr(object=1)",
        "from collections import deque\nprint(deque(), deque([1, 2]), deque([1, 2, 3], maxlen=2), deque(maxlen=0), deque(maxlen=True), deque.__name__)",
        "from collections import deque as dq\nd = dq([1, 2])\nprint(d, dq.__name__, len(d), bool(d), bool(dq()))",
        "def make_q():\n    from collections import deque\n    q = deque()\n    q.append(1)\n    q.appendleft(0)\n    return q\nprint(make_q())",
        "from collections import deque\nprint(deque([1], maxlen=-1))",
        "from collections import deque\nd = deque([1, 2])\nd.append(3)\nd.appendleft(0)\nprint(d.pop(), d.popleft(), list(d), d[0], d[-1])\nd[-1] = 9\nprint(d)",
        "from collections import deque\nd = deque([1, 2], maxlen=2)\nd.append(3)\nd.appendleft(0)\nprint(d, len(d))",
        "from collections import deque\nd = deque([1, 2])\nd.pop(0)",
        "from collections import deque\nd = deque()\nd.pop()",
        "from collections import deque\nd = deque()\nd.popleft()",
        "from collections import deque\nd = deque([1, 2])\nd.extend([3, 4])\nd.extendleft([0, -1])\nprint(d)\nd.extend(d)\nd.extendleft(d)\nprint(d)",
        "from collections import deque\nd = deque([1, 2, 3])\nd.rotate(1)\nprint(d)\nd.rotate(-2)\nprint(d)\nd.rotate(1000000000000)\nprint(d)\nd2 = d.copy()\nd2.reverse()\nd.clear()\nprint(d, d2, d2.count(d2[0]), d2.index(d2[1], 0, 3))",
        "from collections import deque\nd = deque([1, 2])\nprint(d[0:1])",
        "from collections import deque\nprint(deque([1]) == [1], deque([1]) == deque([1]), deque([1]) < deque([2]), deque([1, 2]) > deque([1]))",
        "from collections import deque\nprint(deque([1]) < [2])",
        "from collections import deque\nd = deque([1, 2])\nd2 = deque([3, 4], maxlen=1)\nprint(d + d2, d * 2, 2 * d, d2 + d, d2 * 3, d * -1)\nd += [5]\nd *= 2\nprint(d)\nd2 += d2\nd2 *= 5\nprint(d2)",
        "from collections import deque\nd = deque([1, 2, 3])\nprint(list(reversed(d)), 2 in d, 9 not in d)\nd.append(d)\nprint(d)",
        "from collections import deque\nd = deque([1, 2, 3])\ntry:\n    for x in d:\n        d.append(4)\nexcept RuntimeError:\n    print('mut')",
        "from collections import deque\nd = deque([1, 2])\nit = reversed(d)\nnext(it)\nd.append(3)\ntry:\n    next(it)\nexcept RuntimeError:\n    print('rev-mut')",
        "from collections import deque\n[].popleft(int('bad'))",
        "from collections import deque\ndeque().sort(int('bad'))",
        "from collections import deque\ndeque().strip(int('bad'))",
        "x = 17\nx //= 5\ny = -7\ny //= 3\na = [17, 10]\na[0] //= 3\na[1] %= 4\nprint(x, y, a)",
        "x = -7\nx %= 3\ny = 7\ny %= -3\nprint(x, y)",
        "a = [1]\na //= 2",
        "x = 1\nx //= 0",
        "def equal_range(a, x):\n    def boundary(strict=False):\n        lo, hi = 0, len(a)\n        while lo < hi:\n            mid = (lo + hi) // 2\n            if a[mid] < x or (strict and a[mid] == x): lo = mid + 1\n            else: hi = mid\n        return lo\n    return boundary(), boundary(True)\nprint(equal_range([1, 2, 2, 5], 2), equal_range([1, 2, 2, 5], 3), equal_range([], 7))",
        "def make():\n    fns = []\n    for i in range(3):\n        def f(): return i\n        fns.append(f)\n    return [fn() for fn in fns]\nprint(make())",
        "def fact_wrap(n):\n    def fact(k):\n        return 1 if k <= 1 else k * fact(k - 1)\n    return fact(n)\nprint(fact_wrap(5))",
        "def outer():\n    x = 1\n    def inner():\n        x = 2\n        return x\n    return inner(), x\nprint(outer())",
        "def outer():\n    inner()\n    def inner(): return 1\nouter()",
        "def outer():\n    def inner(): return x\n    try: inner()\n    except NameError: print('name')\n    x = 5\n    print(inner())\nouter()",
        "def outer(items):\n    def keep(v): return [n + v for n in items if n > 0]\n    return keep(10)\nprint(outer([-1, 0, 2]))",
        "def mark(v):\n    print(v)\n    return v\ndef f(a, b=mark(1), c=mark(2)): return a, b, c\nprint(f(0), f(3, c=4), f(b=5, a=6))",
        "def add(x, acc=[]):\n    acc.append(x)\n    return acc\nprint(add(1), add(2))",
        "def annotated(x: int = 1, y: int = 2) -> int: return x + y\nprint(annotated(), annotated(10), annotated(y=20))",
        "def f(a, b=2): return a, b\nf(b=3)",
        "def f(a, b=2): return a, b\nf(1, a=2)",
        "def f(a, b=2): return a, b\nf(1, 2, 3)",
        "for x in 1, 2: print(x)",
        "for x in 1,: print(x)",
        "a = [[1], [2]]\nb = a.copy()\nb[0].append(3)\nb.append([4])\nprint(a, b)\nb.clear()\nprint(a, b)",
        "a = [1, 2, 3]\na.reverse()\nprint(a)\na.extend((4, 5))\na.extend(x for x in [6])\nprint(a)\na.extend(a)\nprint(a)",
        "a = [1, 2, 3]\nprint(a.pop(), a.pop(0), a.pop(-1), a)\na.insert(-99, 7)\na.insert(99, 8)\na.insert(1, 9)\na.insert(-1, 6)\nprint(a)",
        "print([].pop())",
        "print([].pop(0))",
        "print([].pop('x'))",
        "print([1].pop(1))",
        "().pop(int('bad'))",
        "range(3).copy(int('bad'))",
        "'abc'.reverse(int('bad'))",
        "def snd(p): return p[1]\n"
        "items = [('a', 1), ('b', 1), ('c', 2), ('d', 2)]\n"
        "print(sorted(items, key=snd), sorted(items, key=snd, reverse=True), items)",
        "print(sorted([3, 1, 2], key=None, reverse=None), sorted([3, 1, 2], reverse=''), sorted([3, 1, 2], reverse='x'), sorted([3, 1, 2], reverse=0), sorted([3, 1, 2], reverse=2))",
        "a = [3, 1, 2]\na.sort(reverse=True)\nprint(a)\na.sort(reverse=None)\nprint(a)",
        "print(sorted([], key=123))",
        "print(sorted([1], key=123))",
        "[1].sort(abs)",
        "print(sorted([1, 'a']))",
        "print(sorted([1], bad=True))",
        "[1].sort(bad=True)",
        "a = [3, 1, 2]\ndef spy(x):\n    print(len(a))\n    return x\na.sort(key=spy)\nprint(a)",
        "a = [3, 1, 2]\ndef mut(x):\n    a.append(9)\n    return x\ntry: a.sort(key=mut)\nexcept ValueError: print(a)",
        "a = [3, 1, 2]\ndef boom(x):\n    if x == 1: raise ZeroDivisionError\n    return x\ntry: a.sort(key=boom)\nexcept ZeroDivisionError: print(a)",
        "print(list(reversed([1, 2, 3])), list(reversed((4, 5))), list(reversed('字🧬0')), list(reversed(range(1, 8, 2))))",
        "a = [1, 2, 3, 4]\nit = reversed(a)\nprint(next(it))\na.pop()\na.pop()\nprint(list(it))",
        "print(reversed(iter([1, 2])))",
        "print(reversed(123))",
        "print(list(filter(None, [0, 1, '', '0', [], [0], None, False, True])))",
        "def even(x): return x % 2 == 0\nit = filter(even, range(6))\nprint(next(it), list(it), list(it))",
        "print(list(filter(123, [])))",
        "print(list(filter(123, [1])))",
        "print(list(filter(None, 123)))",
        "def stop(x): raise StopIteration\nit = filter(stop, [1, 2])\nprint(next(it, 99), list(it))",
        "def parse_pos(x): return int(x) > 0\nit = filter(parse_pos, ['bad', '2', '0', '3'])\ntry: next(it)\nexcept ValueError: print(next(it), list(it))",
        "print(bool(), [bool(v) for v in [None, 0, False, '', [], (), range(0), '0', [0], iter([])]])",
        "print(bool(x=1))",
        "print(bool(1, 2))",
        "print(list(zip()), list(zip('ab')), list(zip(range(3), '中文', [0,1,2])))",
        "print(list(zip([1,2], 'ab', strict=True)), list(zip([], 'ab', strict=[])))",
        "print(list(zip('x', [], strict=True)))",
        "print(list(zip([], [], 'x', strict=True)))",
        "print(list(zip('ab', invalid=True)))",
        "print(zip([1], None))",
        "a = iter([1,2,3])\nb = iter('x')\nz = zip(a, b)\nprint(list(z), list(a), list(b))",
        "a = iter(range(5))\nprint(list(zip(a, a)), list(a))",
        "a = iter('ab')\nb = iter('cd')\nz = zip([], a, b, strict=True)\n"
        "try: next(z)\nexcept ValueError: print(list(a), list(b))",
        "a = iter([1,2,3])\nz = zip(a, [], strict=True)\n"
        "for n in range(4):\n    try: print(next(z, None))\n    except ValueError: print('length')",
        "pairs = zip(range(3), [2,7,8])\nprint(next(pairs), list(pairs), list(pairs))",
        "print(list(map(int, ['10', '03'], [10,10])), list(map(max, [1,9], [2,7], [3])))",
        "def combine(a,b): return 10*a + b\nprint(list(map(combine, range(3), [2,4])))",
        "a = iter([1,2,3])\nz = map(max, a, [4])\nprint(list(z), list(a))",
        "print(list(map(None, [], [1])))",
        "def parse(a,b): return int(a) + int(b)\nit = map(parse, ['x','1'], [10,11])\n"
        "try: next(it)\nexcept ValueError: print(next(it), list(it))",
        "def stop(a,b): raise StopIteration\nit = map(stop, [1,2], [3,4])\nprint(next(it, None), list(it))",
        "print([int(s) for s in ['', '2', 'x', '0'] if s if s.isdigit() if int(s) > 0])",
        "print([(x,y) for x in [2,0,1] if x for y in range(x) if y >= 0 if not y])",
        "print([c for row in [[1,2],[],[3]] for c in row])",
        "print([x for x in [] for y in missing if int('bad')])",
        "print([(x, y, z) for x in range(2) for y in 'ab' for z in range(x)])",
        "print([x for x in [1, 2] if 0 if missing for y in int('bad')])",
        "print([i for i in [0, 3, 7] if i if 0 < 7 // i <= 2])",
        "print([v for row in [[1], [2,3]] for i,v in enumerate(row) if i == 0])",
        "x = 7\nprint([x for x in range(x) for x in range(x) if x == 1], x)",
        "y = 1\nprint([x for x in [1] if y for y in [2]])",
        "y = 1\nprint(list(x for x in [1] if y for y in [2]))",
        "g = (i for n in [2, None] for i in range(n))\nprint(next(g), next(g))\nprint(next(g, 0))",
        "g = (v for row in [[1,2],[3]] for v in row if v)\nprint(any(g), list(g), list(g))",
        "a = [2]\ng = (n + y for n in a for y in a)\na = [3,4]\nprint(list(g))",
        "def mark(x):\n    print(x)\n    return x\n"
        "g = (v for k in mark([0, 2]) if mark(k) for v in mark(range(k)))\n"
        "print('created')\nprint(next(g))\nprint(list(g))",
        "a = [1, 2]\nb = a\na[-1] *= 2\na[False] += 3\nprint(a, b, a is b)",
        "a = [1, 2]\na[1], a[0] = a\nprint(a)\na[0] = a[-1] = 9\nprint(a)",
        "a = [8, 9]\ni = 0\ni, a[i] = 1, 2\nprint(i, a)",
        "a = [[1, 2]]\n(a[0])[1] = 3\na[0][0] -= 5\nprint(a)",
        "a = [1, 2]\ndef set_first(): a[0] = 7\nset_first()\nprint(a)",
        "a = [0]\nfor a[0] in [1, 2]: print(a)\nprint([a[0] for a[0] in 'abc'], a)",
        "a = [1]\ndef rhs():\n    a.append(3)\n    return 4\na[-1] += rhs()\nprint(a)",
        "a = [1]\ndef get():\n    print('get')\n    return a\n"
        "def key():\n    print('key')\n    return 0\n"
        "def rhs():\n    print('rhs')\n    return 2\nget()[key()] = rhs()\nget()[key()] += rhs()\nprint(a)",
        "a = ([1],)\ntry: a[0] += [2]\nexcept TypeError: print(a)",
        "a = [None]\na[0] = a\nprint(a)",
        "a = [0]\na[1] += print('skipped')",
        "a = []\na[-1] = print('done')",
        "a = [1]\na['length'] = 0",
        "a = [1]\na[None] = 2",
        "a = '123'\na[0] = 4",
        "a = range(3)\na[0] = 4",
        "for n in [None, 0, 1, False, True, '', (), []]: print(n is None, n is not None, not n)",
        "for n in [None, 0, 1, False, True]: print(n is True, False is n, n == True, n == False)",
        "a = []\nb = a\nprint(a is b, a is not [], not a is b, [] == a is b is not None)",
        "print(None is not None is missing, None is None is not False, True is (1 in [1]))",
        "def mark():\n    print('once')\n    return None\nprint(None is mark() is not [])",
        "print(list(enumerate(['a','b'], start=1)), list(enumerate(start=-1, iterable='abc')))",
        "number = enumerate\nprint([i for i, x in number('abc', start=3) if x != 'b'])",
        "print(sum((n for n in range(3)), start=10), sum([], start=None))",
        "print('  a  b  '.split(maxsplit=1), 'a,b,c'.split(maxsplit=1, sep=','))",
        "print(str(object=3), int('02', base=10), int('００２', 10), sep='|', end='!')",
        "print('a', 'b', sep=None, end=None)\nprint(end='ok', flush=True)",
        "print(f'max={max([], default=0)}', min([3, -2, 2], key=abs), max('2','10',key=int))",
        "def size(x):\n    print(x)\n    return len(x)\nprint(max(['a', 'bbb', 'ccc'], key=size))",
        "print(max([], default=None, key=1), min([3], key=None, default=0))",
        "def mark(x):\n    print(x)\n    return x\ndef f(a,b): return a,b\nprint(f(b=mark(2),a=mark(1)))",
        "def sum(x,y): return x - y\nsubtract = sum\nprint(subtract(y=1,x=5))",
        "def f(constructor): return constructor\nprint(f(constructor=7))",
        "def f(a, b): pass\nf(1, a=print('second'), b=print('third'))",
        "def f(a, b): pass\nf(b=1)",
        "def f(a): pass\nf(x=1)",
        "print(enumerate('a', 1, start=2))",
        "print(sum(iterable=[1], start=1))",
        "print(max(1, 2, default=0))",
        "print(max([1], key=3))",
        "print(1, sep=1)",
        "print('x'.split(',', sep=','))",
        "print('x'.strip(chars='x'))",
        "print(int(3, base=10))",
        "print(int('1', base=1))",
        "raise ValueError(message='bad')",
        "it = iter([0, 3])\nprint(iter(it) is it, next(it, 9), list(it), next(it, None))",
        "it = iter('🧪好')\nprint(next(it), list(it), next(it, 0))",
        "a = [1]\nit = iter(a)\na.append(2)\nprint(next(it), next(it), next(it, 'end'))",
        "it = iter(range(5))\nprint(next(it), sum(it), list(it))",
        "it = enumerate('ab', start=1)\nprint(next(it), next(it), next(it, False))",
        "g = (n for n in [1, 2, 2] if n > 1)\nprint(next(g), list(g), next(g, 'done'))",
        "print(next(iter([1]), print('default')))",
        "print(next(iter([])))",
        "print(next([1,2], None))",
        "print(iter(1))",
        "try: next(iter(''))\nexcept StopIteration: print('done')",
        "it = map(int, ['bad', '3'])\ntry: next(it, None)\nexcept ValueError: print(next(it))",
        "it = map(next, [iter([]), iter([2])])\nprint(next(it, 0), next(it))",
        "it = map(next, [iter([1]), iter([]), iter([2])])\nprint(list(it), list(it))",
        "g = (next(iter([])) for n in range(2))\nprint(next(g, 0))",
        "g = (next(iter([])) for n in range(2))\ntry: list(g)\nexcept RuntimeError: print(next(g, 0))",
        "print([next(iter([])) for n in range(1)])",
        "(x) = [1]\n(y,) = x\n[z] = x\na, = x\nprint(x, y, z, a)",
        "(i, [a, b]) = (3, [4, 5])\nprint(i, a, b)",
        "for (i, n) in enumerate([3, 4], start=1): print(i, n)",
        "for a, in [[1], [2]]: print(a)",
        "i = 99\nprint([i + a + b for i, (a, b) in enumerate([(1,2), (3,4)])], i)",
        "g = (a + b for [a,b] in [(1,2), (3,4)])\nprint(list(g))",
        "whole = a,b = [3,4]\nprint(whole,a,b)",
        "def pair(n):\n    print(n)\n    return n, n+1\n(a,b) = [c,d] = pair(n=3)\nprint(a,b,c,d)",
        "a = b = 0\ntry: a, (b, c) = 1, [2]\nexcept ValueError: print(a, b)",
        "it = iter(range(5))\ntry: a, b = it\nexcept ValueError: print(list(it))",
        "a = 2\ndef f():\n    print(a)\n    for (a, b) in []: pass\nf()",
        "a, = []",
        "for (a, b) in [1]: pass",
        "print([a for (a, b) in [(1,2), (3,)]])",
        "for i in []: print(0)\nelse: print(1)",
        "for i in range(3):\n    if i > 0: continue\n    print(i)\nelse: print('done')",
        "for i in range(3):\n    if i > 0: break\n    print(i)\nelse: print('missing')",
        "n = 0\nwhile n < 2: n += 1\nelse: print(n)",
        "while True:\n    break\nelse: print('done')",
        "for i in range(3):\n    for j in []: pass\n    else: break\nelse: print(0)\nprint(i)",
        "def f():\n    for i in [5]: return i\n    else: return 1\nprint(f())",
        "Bad = (TypeError,ValueError)\ntry: int('bad')\nexcept Bad: print(1)\nelse: print(0)",
        "try: int('x')\nexcept TypeError: print(1)\nexcept (ValueError,): print(2)\nexcept: print(3)",
        "try: int('x')\nexcept (ValueError, 1): print(1)",
        "try: int('x')\nexcept (): print(1)\nexcept: print(2)",
        "try: pass\nexcept ValueError: print('wrong')\nelse: raise ValueError",
        "try: int('bad')\nexcept ValueError: [][0]\nexcept IndexError: print('wrong')",
        "def f():\n    try: return 1\n    except: pass\n    else: print(9)\nprint(f())",
        "for i in range(2):\n    try: continue\n    except: pass\n    else: print(9)\nelse: print(3)",
        "def again(): raise\ntry: [][0]\nexcept LookupError: again()",
        "try:\n    int('bad')\nexcept:\n    try: [][0]\n    except IndexError: pass\n    raise",
        "try: int('bad')\nexcept: pass\nraise",
        "raise",
        # Resolve the receiver before running an argument with side effects.
        "s = ''\ns.append(int(s))",
        "xs = ()\nxs.append(print(9))",
        "n = 0\nn.strip(1 // 0)",
        "try:\n    [].split(int('bad'))\nexcept AttributeError:\n    print(1)",
        "try:\n    int.index(print(5))\nexcept AttributeError:\n    print(2)",
        "try:\n    [].append(int('bad'))\nexcept ValueError:\n    print(3)",
        # A class alias is legal. A function returning an exception is not a class.
        "def invalid():\n    print(1)\n    return ValueError('bad')\nraise invalid",
        "def ValueError(): return TypeError('bad')\nraise ValueError",
        "def invalid(): return ValueError('bad')\nraise invalid()",
        "Bad = ValueError\ntry:\n    raise Bad\nexcept Bad:\n    print('caught')",
        "Bad = ValueError\nValueError = TypeError\ntry:\n    int('bad')\nexcept ValueError:\n    print(1)",
        "ValueError = 'bad'\ntry:\n    int('bad')\nexcept ValueError:\n    print(1)",
        "def f():\n    try: int('bad')\n    except ValueError: pass\n    ValueError = 2\nf()",
        "def f():\n    try: pass\n    except missing: pass\n    print('no lookup')\nf()",
        "try: [][0]\nexcept LookupError: print('index')",
        "try: 1 // 0\nexcept ArithmeticError: print('zero')",
        "try: assert False\nexcept AssertionError: print('assert')",
        "print(ValueError, ValueError(), ValueError('bad'), [ValueError('bad', 1)])",
        "a = []\ne = ValueError(a)\na.append(e)\nprint(e)",
        "n = 4\ndef f():\n    print(n)\n    n = 5\nf()",
        "def f():\n    n += 2\nf()",
        "n = 4\ndef f():\n    if False: n = 2\n    return n\nprint(f())",
        "n = 4\ndef f():\n    for n in []: pass\n    return n\nprint(f())",
        "n = 4\ndef f():\n    return n\n    a, n = 2, 3\nprint(f())",
        "n = 4\ndef f():\n    other = n = n + 1\nf()",
        "def f():\n    print(sum([1]))\n    sum = 0\nf()",
        "数 = 8\ndef f():\n    print(f'{数}')\n    数 = 1\nf()",
        "n = 4\ndef f():\n    g = (n for _ in [1])\n    print(list(g))\n    n = 3\nf()",
        "n = 4\ndef f():\n    g = (n for _ in [1])\n    n = 3\n    print(list(g))\nf()",
        "n = 4\ndef f():\n    print([n for n in [5]], list(n for n in [7]), n)\nf()",
        "数 = 4\ndef f(数):\n    数 += 1\n    print(f'{数}')\nf(5)\nprint(数)",
        "n = 4\ndef f():\n    try:\n        print(n)\n    except NameError:\n        n = 5\n    return n\nprint(f())",
        "def f():\n    try:\n        n += 1\n    except UnboundLocalError:\n        n = 0\n    print(n)\nf()",
        "values = [10, 0, 25]\nprint(f'条数 {len(values)}，合计 {sum(values)}，峰值 {max(values)}')",
        "数 = 7\nprint(f'{{数}} {{{数 * 2}}} { 数 } {数 != 1} {1, 数}')",
        "words = ['a', '中', '🧬']\nprint(f'{words[-1]!r} {words[1:]} {words[0]!s}')",
        "print(f'{[n + 1 for n in range(3)]} {sum(x for x in range(4))}')",
        """print(f"{'#'.join(['甲','乙'])} {'!r'}")""",
        "def count(values): return len(values)\nfn = count\nprint(f'{fn.__name__}: {fn([1,2])}', len.__name__)",
        "print(f'{None.__name__}')",
        "print(f'{{}} {{never_read}} \\x7bname\\x7d \\u007bname\\u007d')",
        "a = []\nprint(f'{a.append(3)} {a} {a.append(4)} {a}')",
        "print(f'{1 // 0}')",
        "print(f'{{ok}} {never_assigned + 1}')",
        "a = [1]\nb = a\na += [2]\nprint(a, b)\na *= 2\nprint(a, b)\na *= 0\nprint(a, b)",
        "a = [1]\nb = a\na = a + [2]\nprint(a, b)\na = b * 3\nprint(a, b)",
        "a = [[]]\nb = a\na += a\na[0].append(7)\nprint(a, b)\na *= -1\nprint(b)",
        "a = (1,)\nb = a\na += (2,)\na *= 2\nprint(a, b)",
        "a = []\na += [a]\nprint(a)",
        "a = [0]\nb = a\na += (1, 2)\na += map(int, ['3', '4'])\nprint(b)",
        "nums = map(int, ['2', '-3', '5'])\nprint(sum(nums), list(nums))",
        "it = enumerate(map(int, ['7', '3', '5']), 3)\nfor i, x in it:\n    print(i, x)\n    break\nprint(list(it))",
        "it = map(int, ['0', '2', '9'])\nprint(all(it), any(it), list(it))",
        "it = map(int, ['1', '2', '3'])\nprint(2 in it, list(it))",
        "it = map(int, ['1', 'bad', '3'])\nprint(any(it))\ntry:\n    list(it)\nexcept ValueError:\n    print(list(it))",
        "print([i + x for i, x in enumerate(map(int, ['3', '4']))])",
        "print(sum([], 9), sum([], None), sum([], True), sum([True], True), sum([2, 3], -10))",
        "print(sum(range(4), 2), sum(map(int, ['5', '6']), 3), sum((x for x in [1,2]), 4))",
        "a = [1]\nb = sum([[2], [3]], a)\nprint(a, b, sum([(1,), (2,)], (0,)))",
        "a = []\nb = sum([], a)\nb.append(3)\nprint(a)",
        "print(sum([], ''))",
        "print(sum(['a', 'b'], 'c'))",
        "print(sum([1], None))",
        "print(sum([1], 0, 2))",
        "print(int(), str(), str(None), int(True), int(False), [str()])",
        "print(int(None))",
        "print(int('  +٣_４  '), int('-७७'), int('\\u3000𝟘𝟫𝟴\\u0085'))",
        "print(int('1__2'))",
        "print(int('1_'))",
        "print(int('٣\\x1e'))",
        "print(int('\\x1c1'))",
        "print(int('④'))",
        "for s in ['٣', '４', '𝟙', '④', '²', '⁵', '⑩', 'Ⅳ', '一', '0²', '']:\n    print(s.isascii(), s.isdecimal(), s.isdigit())",
        "a, b = map(int, ['5', '6'])\nprint('-'.join(map(str, (a, b))), max(map(int, ['2','7'])))",
        "print(len(map(int, ['1'])))",
        "print(len(enumerate([1])))",
        "print(map(int, ['1'])[0])",
        "print(enumerate([1])[0])",
        "print(len(x for x in [1]))",
        "print((x for x in [1])[0])",
        "it = (int(x) for x in ['1', 'bad', '3'])\nprint(any(it))\ntry:\n    list(it)\nexcept ValueError:\n    print(list(it))",
        "it = (x for x in range(5) if x > 0)\nfor x in it:\n    print(x)\n    break\nprint(2 in it, sum(it), list(it))",
        "print(all(int(x) for x in ['0', 'bad']))",
        "print(sum(x > 0 for x in range(-2, 3)), max(x == 2 for x in range(3)))",
        "print(1 // False)",
        "print(-9007199254740991 % 3, 9007199254740991 % -3, 9007199254740989 % -7)",
        "print([n % 3 for n in range(-4, 5)], [n % -3 for n in range(-4, 5)])",
        "print(1 % False)",
        "print('1,,2,,3'.count(',,'), '10,,25'.index(',,'), 'aaaaa'.count('aa'))",
        "print(''.index(''), ''.count(''), '🧪中'.count(''), '🧪🧬ab'.index('ab'))",
        "print('🧪零🧪零'.count('🧪零', -3), '🧪零🧪零'.index('🧪零', 1, 99))",
        "print('aba'.count('', 4), 'abc'.count('', 2, 1), 'abc'.count('', -2, None))",
        "print('abc'.index('', 4))",
        "print('abc'.index('a', 1))",
        "print('1,0'.count(0))",
        "print('1,0'.index(None))",
        "print('🧪🧬a🧬🧪'.strip('🧪'), ' abc '.strip(None), '-'.join('1  0 2'.split(None)))",
        "print(['ab', 'abc', 'ab'].count('ab'), ('ab', 'c').index('c'))",
        "print('10,,25,'.split(',', 2), 'a::b::'.split('::', 0), '🧬🧪🧬'.split('🧬', -1))",
        "print('  0 \\t 1  2 '.split(None, 1), ' 3  '.split(None, 0), '   '.split(None, 0))",
        "print('甲\\u3000乙\\u001c丙 '.split(None, True), 'a,b,c'.split(',', 4294967296))",
        "print('abc'.split('', 0))",
        "print('abc'.split(',', None))",
        "print('abc'.strip('a', 1))",
        r"""x = "a'b"
print(f'{x!r}', [x, 'a"b', 'a\'"b', '\\\n\t\r', '\x00\x1f\xa0\u3000', '🧬'])""",
        "print([7, 1, 7, 7].index(7, 1), (7, 1, 7).index(7, -2, 99))",
        "print([[0], [1], [0]].index([False], True, 3))",
        "print([3, 2, 3].index(3, 1, -1))",
        "print((1,).index(1, None))",
        "print([1].index(1, 0, None))",
        "print([1].count(1, 0))",
        "print(range(5).index(1, 0))",
        "x = 7\nk = 2\na = [1, 2]\ng = (x * k for x in a if x < k)\nb = [x * k for x in a if x < k]\na = []\nk = 3\nprint(list(g), b, x)",
        "def make(k):\n    return (x + k + n for x in [1])\nn = 1\nit = make(5)\nn = 2\nprint(list(it))",
        "g = (sum(g) for x in [1])\nprint(sum(g))",
        "g = (x for x in [1])\ng.append(int('bad'))",
        "g = (x for x in [1])\ntry:\n    g.index(1)\nexcept AttributeError:\n    print(list(g))",
        "print((x for x in [1]).count(1))",
        "print(list(i + n for i, n in enumerate(range(2, 9, 3))))",
        "print((x for x in 42))",
        "r = range(8, -2, -3)\nprint(r, len(r), r[1], r[-1], list(r), tuple(r), r[:2], r[-2:], r[2:1])",
        "print(range(3) == [0, 1, 2], range(2, 3) == range(2, 6, 5), range(5, 2) == range(0), not range(0))",
        "a, b = range(4, 6)\nr = range(3, 9, 2)\nprint(r.index(b), r.count(a), 5 in r, sum(r), max(r))",
        "a = []\na += range(2)\na.append(4)\nprint(a, list(range(True)))",
        "print(list(range(-9007199254740991, 9007199254740991, 6004799503160660)))",
        "r = range(0)\nr.append(1)",
        "r = range(0)\nr += [1]",
        "print(range(1, None))",
        "print(range(0, 4, 0))",
        "print(range(1)[1])",
        "a = [1, 2, 3, 4]\nprint(a[::-1], a[:-1:-1], a[1::2], a[None:None:None], a[::])",
        "print('字🧬0🔢'[::-1], '甲乙丙丁'[-1:0:-2], '🧬0🔢'[::2])",
        "a = (1, 2, 3)\nprint(a[-99:99:2], a[1::3], a[3:0:-1], a[2:2:-1])",
        "a = [[1], [2]]\nb = a[::-1]\nb.append(3)\nb[0].append(4)\nprint(a, b)",
        "r = range(17, 3, -3)\nprint(r[::-1], r[::-1][::2], list(r[3:0:-2]), r[-99:99:3])",
        "print(range(3)[::-1][::-1], range(0)[::-1], range(5, 2)[::2], range(9)[-1:-1:-1])",
        "print([x for x in range(7) if x][::-1])",
        "print('abc'[::0])",
        "print(range(4)[::False])",
        "print([1, 2]['x':1:0])",
        "print((0, 1)[::'x'])",
        "x = None\nprint(x[1 // 0])",
        "x = None\nprint(x[1:2:1 // 0])",
        "def mark(x):\n    print(x)\n    return x\nprint([1,2,3][mark(0):mark(3):mark(2)])",
        "print(max((4, -1), (4, -2)), min([[4, 2], [4, 1], [5]]))",
        "print(() < (1,) < (1, 0), (1,) >= (1,), [1] <= [1], [1, 2] > [1])",
        "print([None, 1] < [None, 2], (True, 1) < (1, 2), [0, None] < [1, 'x'])",
        "print(([1, 3], 2) > ([1, 2], 9), [range(2), 1] < [range(2), 3])",
        "print('🧪' > 'Ａ', ('a🧪🧪',) > ('a🧪Ａ',), ['🧪'] < ['🧪x'])",
        "a = []\na.append(a)\nprint(a < a, a <= a, [a, 1] < [a, 3])",
        "print([1] < (1,))",
        "print(max((2, None), (2, 1)))",
        "print([1, ['a']] >= [1, [2]])",
        "print([(1,)] <= [[1]])",
        "print(range(3) < range(4))",
    ]
    w2 = re.search(r"```python\n(.*?)\n```", (KB / "answers/week2.md").read_text(encoding="utf-8"), re.S)[1]
    w3 = re.search(r"```python\n(.*?)\n```", (KB / "answers/week3.md").read_text(encoding="utf-8"), re.S)[1].split("\nif __name__")[0]
    w4 = re.search(r"```python\n(.*?)\n```", (KB / "answers/week4.md").read_text(encoding="utf-8"), re.S)[1]
    samples += [
        "from itertools import product\nprint(list(product()), list(product([1, 2], repeat=0)), list(product([1, 2], repeat=2)))",
        "from itertools import product as prod\nprint(list(prod((x for x in [1, 2]), repeat=2)), list(prod([1, 2], [])), list(prod([1, 2], [3], repeat=2)), prod.__name__)",
        "from itertools import product\nprint(list(product([1], repeat=-1)))",
        "from itertools import product\nprint(list(product([1], foo=1)))",
        w2 + "\nrows = [[1]] * 2\ncp = snapshot(rows)\ncp[0].append(2)\nprint(rows, cp, [counts(n) for n in [0, 3, 4, 5]])",
        w3 + "\nprint([(brute_nonempty(v), max_nonempty(v)) for v in [[-3, -1, -2], [2, -5, 4, 3], [4, -8, 2]]])",
        w4 + "\nprint(equal_range([1, 2, 2, 2, 5], 2), equal_range([1, 2, 2, 2, 5], 6), batch(['A', 'B'], ['C', 'D', 'E'], 2, 1))",
    ]
    for code in samples:
        native = subprocess.run([sys.executable, "-I", "-B", "-S", "-X", "utf8", "-c", code],
                                stdin=subprocess.DEVNULL, capture_output=True, encoding="utf-8", timeout=3)
        result = page.evaluate("""code => new Promise((resolve, reject) => {
          const worker = new Worker("/judge-worker.js");
          const timer = setTimeout(() => { worker.terminate(); reject(Error("timeout")); }, 3000);
          worker.onmessage = e => { clearTimeout(timer); worker.terminate(); resolve(e.data); };
          worker.onerror = () => { clearTimeout(timer); worker.terminate(); reject(Error("worker")); };
          worker.postMessage({code, input:"", task:"print", mode:"run"});
        })""", code)
        need(result["stdout"] == native.stdout, f"打印结果与 CPython 不符：{code}")
        if native.returncode:
            error = native.stderr.splitlines()[-1].split(":", 1)[0]
            need(error in {"TypeError", "ValueError", "AttributeError", "IndexError", "KeyError", "ZeroDivisionError", "OverflowError", "StopIteration",
                           "NameError", "UnboundLocalError", "AssertionError", "RuntimeError"} and
                 result["reason"] == "runtime" and result["actual"] == error,
                 f"异常与 CPython 不符：{code}")
        else:
            need(result["passed"], f"浏览器拒绝了有效程序：{code}")
    print(f"PASS 关键字参数、异常处理、局部作用域、f 字符串、列表别名、迭代器、生成器、range、切片、比较与查找，{len(samples)} 组合成程序和 CPython 一致")


def check_peak_pairs(page, attempt):
    """Exercise only the fixed programs below in the local checker and the editor."""
    ranked = """def first_peak(raw):
    fields = [s.strip() for s in raw.split(",")]
    for s in fields:
        if not s.isascii() or not s.isdigit() or len(s) > 9:
            raise ValueError
    best = max((int(v), -i) for i, v in enumerate(fields, 1))
    return -best[1]"""
    checker = Path(__file__).with_name("check_week1_practice.py")
    verify = '\nimport runpy, sys\nrunpy.run_path(sys.argv[1])["check"]("first_peak", first_peak)'
    indexed = ranked.split("    best =")[0].replace('raw.split(",")', 'raw.split(",", -1)') + """
    values = list(map(int, fields))
    return values.index(max(values), 0, len(values)) + 1"""
    backwards = indexed.split("    return values.index")[0] + """    best = len(values) - 1
    for i in range(len(values))[::-1]:
        if values[i] >= values[best]:
            best = i
    return best + 1"""
    prefix = indexed.split("    return values.index")[0]
    scanning = prefix + """    for i, v in enumerate(values, 1):
        if v == max(values): break
    else: raise ValueError
    return i"""
    tracking = prefix + """    best = None
    for i, n in enumerate(values, 1):
        if best is None or n > best:
            best = n
            pos = i
    return pos"""
    stepping = prefix + """    pos = 0
    while pos < len(values):
        if values[pos] == max(values): break
        pos += 1
    else: raise ValueError
    return pos + 1"""
    handling = """def first_peak(raw):
    try:
        fields = [s.strip() for s in raw.split(",")]
        if not all(s.isascii() and s.isdigit() and len(s) <= 9 for s in fields):
            raise ValueError
        values = list(map(int, fields))
    except TypeError: raise ValueError
    except (ValueError, IndexError): raise
    else: return values.index(max(values)) + 1"""
    by_key = """def score(pair):
    return pair[1]
""" + prefix + """    return max(enumerate(values, start=1), key=score)[0]"""
    matching = prefix + """    best = max(values)
    return next(i for i, n in enumerate(values, start=1) if n == best)"""
    seeded = prefix + """    others = iter(values)
    best = next(others)
    pos = 1
    for i, n in enumerate(others, start=2):
        if n > best:
            best = n
            pos = i
    return pos"""
    grouped = prefix + """    (best, pos) = (None, 0)
    for (i, n) in enumerate(values, start=1):
        if best is None or n > best:
            (best, pos) = (n, i)
    return pos"""
    in_place = indexed.replace("values = list(map(int, fields))",
                               "values = fields\n    for i in range(len(values)):\n        values[i] = int(values[i])")
    pair = prefix + """    best = [-1, 0]
    for i, n in enumerate(values, start=1):
        if n > best[0]:
            best[0], best[1] = n, i
    return best[1]"""
    filtered = """def first_peak(raw):
    fields = [s.strip() for s in raw.split(",")]
    values = [int(s) for s in fields if s.isascii() if s.isdigit() if len(s) <= 9]
    if len(values) != len(fields): raise ValueError
    return values.index(max(values)) + 1"""
    nested = prefix + """    return next(i for peak in [max(values)]
                       for i, n in enumerate(values, 1) if n == peak)"""
    parallel = prefix + """    positions = range(1, len(values) + 1)
    return next(i for i, n in zip(positions, values, strict=True) if n == max(values))"""
    zipped = prefix + """    return -max(zip(values, range(-1, -len(values)-1, -1)))[1]"""
    boolean = indexed.replace("not s.isascii()", "not bool(s) or not s.isascii()")
    mapped = indexed.replace("map(int, fields)", "map(int, fields, [10] * len(fields))")
    by_sorted = """def score(pair):
    return pair[1]
""" + prefix + """    return sorted(enumerate(values, start=1), key=score, reverse=True)[0][0]"""
    by_reversed = prefix + """    best = len(values) - 1
    for i in reversed(range(len(values))):
        if values[i] >= values[best]:
            best = i
    return best + 1"""
    by_nested = prefix + """    def find_pos(start=1):
        best = start
        for i, v in enumerate(values, start=start):
            if v > values[best - start]:
                best = i
        return best
    return find_pos()"""
    solutions = (ranked, ranked.replace("(int(v), -i)", "[int(v), -i]"), indexed, backwards,
                 scanning, tracking, stepping, handling, by_key, matching, seeded, grouped, in_place, pair,
                 filtered, nested, parallel, zipped, boolean, mapped, by_sorted, by_reversed, by_nested,
                 tracking.replace("values, 1", "values, start=1"),
                 matching.replace("for i, n", "for (i, n)"))
    for code in solutions:
        subprocess.run([sys.executable, "-I", "-B", "-S", "-c", code + verify, str(checker)],
                       stdin=subprocess.DEVNULL, check=True, timeout=3)
        good = attempt(code, "test")
        need(good["task"] == "first_peak" and good["passedCount"] == len(VALID) + len(INVALID),
             "最大值并列时应优先选择较小的序号")
    # A valid out-of-scope solution must not overturn the previous successful review.
    state = "() => reviewBook.collect(new Map(), [], reviewBook.today()).find(t=>t.id==='W1.peak').state"
    need(page.evaluate(state) == "solo", "正确的异常分支应记为独立完成")
    # Recomputing max at each step passes all self-tests, but can exhaust
    # the step budget on a valid input with its largest field at the end.
    raw = page.locator("#lab-input")
    original = raw.input_value()
    raw.fill("0," * 255 + "3")
    attempt(scanning, "run", "timeout")
    need(page.evaluate(state) == "solo", "自选长输入触发步数上限不能改写自测记录")
    need(attempt(indexed)["actual"] == "256", "只求一次最大值应能处理同一组长输入")
    raw.fill(original)
    for clause in ("finally: pass", "except ValueError as error: raise error"):
        code = prefix + "    try: return values.index(max(values)) + 1\n    " + clause
        subprocess.run([sys.executable, "-I", "-B", "-S", "-c", code + verify, str(checker)],
                       stdin=subprocess.DEVNULL, check=True, capture_output=True, timeout=3)
        attempt(code, "test", "unsupported")
        need(page.evaluate(state) == "solo", "未支持的异常语法不应记入错题")
    for value in ("1", "'x'", "(1,)"):
        code = f"x = {value}\nprint(x is x)\n" + indexed
        attempt(code, "test", "unsupported")
        need(page.evaluate(state) == "solo", "无法核实不可变对象身份时应保留复习状态")
    # A failed worker download must not reset a successful review or count a submission.
    editor = page.locator("#lab-code")
    editor.fill(scanning)
    count = page.evaluate("attempts.length")
    page.route("**/judge-worker.js", lambda route: route.abort())
    try:
        page.locator("#lab-test").click()
        page.wait_for_function("() => !document.querySelector('#lab-test').disabled")
        need(page.evaluate("attempts.length") == count and page.evaluate(state) == "solo",
             "线程不可用时应保留原复习状态且不记录提交")
        need("暂时不可用" in page.locator("#lab-result").text_content()
             and "不计入错题" in page.locator("#lab-coach").text_content()
             and editor.input_value() == scanning, "判题失败时应保留原稿并说明重试方法")
    finally:
        page.unroute("**/judge-worker.js")
    need(attempt(mode="test")["passedCount"] == len(VALID) + len(INVALID), "恢复后可直接重试原稿")
    # The browser used to award 24/24 by silently reading the global cutoff.
    unbound = "cutoff = 9\n" + indexed.replace("len(s) > 9", "len(s) > cutoff").replace(
        "    values =", "    cutoff = 9\n    values =")
    failed = attempt(unbound, "test", "runtime")
    need(failed["actual"] == "UnboundLocalError" and failed["passedCount"] == 0 and failed["line"] == 5,
         "函数内先使用后赋值应在第一例指出局部变量错误")
    # In all three cases the old worker used the wrong ValueError to award 24/24.
    for code, error, line in (
        ("def invalid(): return ValueError('bad')\n" + indexed.replace("raise ValueError", "raise invalid"),
         "TypeError", 6),
        (indexed.replace("    fields =", "    if not raw: raw.append(int(raw))\n    fields ="),
         "AttributeError", 2),
        (indexed.replace("    fields =", "    ValueError = 1\n    fields =").replace(
            "            raise ValueError", "            try: int('bad')\n            except ValueError: int('bad')"),
         "TypeError", 7),
    ):
        native = subprocess.run([sys.executable, "-I", "-B", "-S", "-X", "utf8", "-c", code + verify, str(checker)],
                                stdin=subprocess.DEVNULL, capture_output=True, encoding="utf-8", timeout=3)
        need(native.returncode and error in native.stderr, "本机自测应拒绝错误的异常处理")
        failed = attempt(code, "test", "runtime")
        need(failed["actual"] == error and failed["line"] == line
             and failed["passedCount"] == len(VALID) and failed["input"] == "",
             "非法输入只有抛出 ValueError 才应通过")
    print(f"PASS 首次最大值 {len(solutions)} 种写法均通过本机和浏览器自测，超出范围的写法免记错题")


def check_print(page):
    page.evaluate("() => loadDoc('知识体系补全/编程第一步/01.md')")
    editor = page.locator("#print-code")
    answer = page.locator("#prose .print-lab + details")
    run = page.locator("#print-run")
    need(not editor.input_value() and answer.get_attribute("open") is None, "第一讲应从空白处独立写程序")
    need("对照程序与顺序" in answer.text_content(), "请在核对程序前放置练习框")

    def execute(code=None):
        if code is not None:
            editor.fill(code)
        run.click()
        page.wait_for_function("() => !document.querySelector('#print-run').disabled")
        return page.locator("#print-feedback").text_content(), page.locator("#print-output").text_content()

    code = 'print("早上 10 分钟")\nprint("中午 0 分钟")\nprint("晚上 25 分钟")'
    note, output = execute(code.replace("中午 0 分钟", "中午 8 分钟"))
    need("第 2 行" in note and "中午 8 分钟" in output, "应显示真实输出并指出第一处差异")
    note, output = execute(code.replace('中午 0 分钟")', '中午 0 分钟"'))
    need("第 2 行" in note and not output, "语法错误应定位到缺少括号的行")
    note, output = execute('print(2 + 5)\nprint("<b>")')
    need(output == "7\n<b>\n" and not page.locator("#print-output b").count(), "应解释计算并输出纯文本")
    note, output = execute(code)
    need("三条记录都对" in note and output == "早上 10 分钟\n中午 0 分钟\n晚上 25 分钟\n", "第一讲打印结果错误")
    page.locator("#print-swap").click()
    need(not page.locator("#print-output").is_visible(), "交换后应让读者先预测")
    note, output = execute()
    need("早上、晚上、中午" in note and output == "早上 10 分钟\n晚上 25 分钟\n中午 0 分钟\n", "没有按新顺序执行")
    need(answer.get_attribute("open") is None, "不应自动展开答案")
    print("PASS 第一讲独立输入、真实输出、错误定位和交换顺序")


def check_ui(page, base, reference):
    page.goto(base)
    page.locator(".home-lab").click()
    editor, raw, keep = (page.locator("#lab-" + name) for name in ("code", "input", "keep"))
    page.evaluate("""() => {
      window.attempts = [];
      window.addEventListener("lab-attempt", e => attempts.push(e.detail));
    }""")

    def attempt(code=None, mode="run", reason="ok", keyboard=False):
        if code is not None:
            editor.fill(code)
        count = page.evaluate("attempts.length")
        if keyboard:
            editor.press("Control+Enter")
        else:
            page.locator("#lab-" + mode).click()
        page.wait_for_function("count => attempts.length > count", arg=count)
        data = page.evaluate("attempts.at(-1)")
        need(data["mode"] == mode and data["reason"] == reason and data["passed"] == (reason == "ok"),
             f"预期 {reason}，实际 {data}")
        return data

    first = attempt(reason="wrong", keyboard=True)
    need(first["expected"] == "(3, 35, 25)" and first["actual"] == "(3, 35)", "起步程序应能展示差异")
    check_worker(page, reference)
    check_semantics(page)
    for name in ("summarize", "first_peak"):
        page.locator(f'[data-method="{name}"]').click()
        data = attempt(reference, "test")
        need(data["passedCount"] == data["total"] == len(VALID) + len(INVALID), "自测组数错误")
        need(data["task"] == name and data["stdout"] == "PASS\n", "未执行完整参考答案")

    check_peak_pairs(page, attempt)
    functions = reference.split("assert summarize")[0]
    tie = attempt(functions.replace("if value > values[best]", "if value >= values[best]"), "test", "wrong")
    need(tie["input"] == VALID[2][0] and tie["passedCount"] == 2 and tie["actual"] == "3", "未停在第一次并列")
    page.get_by_role("button", name="用这组输入重试").click()
    need(raw.input_value() == tie["input"], "重试时空白字符丢失")
    page.locator('[data-method="summarize"]').click()
    boundary = attempt(functions.replace("token.isascii() and ", ""), "test", "wrong")
    need(boundary["input"] == "２" and boundary["expected"] == "ValueError", "未拦截全角数字")
    mapped = """def summarize(raw):
    fields = raw.split(",")
    for field in fields:
        s = field.strip()
        if not (1 <= len(s) <= 9 and s.isascii() and s.isdecimal()):
            raise ValueError()
    values = map(int, fields)
    return len(values), sum(values), max(values)"""
    for expression, error in (
        ("map(int, fields)", "TypeError"),
        ("(int(field) for field in fields)", "TypeError"),
        ("range(0)\n    for field in fields:\n        values.append(int(field))", "AttributeError"),
        ("range(0)\n    values += [int(field) for field in fields]", "TypeError"),
    ):
        bad = attempt(mapped.replace("map(int, fields)", expression), "test", "runtime")
        need(bad["actual"] == error and bad["input"] == "0" and bad["passedCount"] == 0,
             f"{expression} 应在第一组报告 {error}")
    for expression in ("list(map(int, fields))", "list(int(field) for field in fields)",
                       "[int(fields[i]) for i in range(len(fields))]"):
        good = attempt(mapped.replace("map(int, fields)", expression), "test")
        need(good["passedCount"] == len(VALID) + len(INVALID), f"{expression} 应通过自测")
    started = mapped.replace("map(int, fields)", "list(map(int, fields))").replace("sum(values)", "sum(values, 0)")
    good = attempt(started, "test")
    need(good["passedCount"] == len(VALID) + len(INVALID), "指定求和初值应通过统计器自测")
    good = attempt(started.replace("sum(values, 0)", "sum(values, int())"), "test")
    need(good["passedCount"] == len(VALID) + len(INVALID), "无参 int() 应得到整数零")
    named = started.replace('raw.split(",")', 'raw.split(sep=",")').replace("sum(values, 0)", "sum(values, start=0)")
    good = attempt(named.replace("max(values)", "max(values, default=0)"), "test")
    need(good["passedCount"] == len(VALID) + len(INVALID), "按名称指定分隔符、初值和默认值应通过统计器自测")
    # Conversion accepts decimal digits, while the assignment still requires ASCII.
    for text in ("٣", "４", "𝟡"):
        raw.fill(text)
        bad = attempt(started.replace("s.isascii() and ", ""), "run", "wrong")
        need(bad["expected"] == "ValueError", "应区分十进制转换与本题的半角数字要求")
    raw.fill("10, 0, 25")
    attempt("print(1, x for x in [1])", reason="syntax")
    for expression in ("sum(start=1, [2])", "sum([], start=0, start=1)", "sum(x for x in [], start=0)",
                       "print(end=x for x in [])", "print(is=1)"):
        attempt(expression, reason="syntax")
    attempt("int('11',base=2)", reason="unsupported")
    attempt("iter(int, 0)", reason="unsupported")
    attempt("print('a', file=1)", reason="unsupported")
    lazy = attempt("g = (int(x) for x in ['1', 'bad'])\nprint(sum(g))", reason="runtime")
    need(lazy["line"] == 1 and lazy["actual"] == "ValueError", "应定位到生成器内部的转换错误")
    attempt("def summarize(raw): return [1,0,0]", "test", "wrong")
    attempt("def summarize(raw): return True,0,0", "test", "wrong")
    for text in ("{}", "{", "}", "{n + }"):
        bad = attempt("n = 3\nprint(f'" + text + "')", reason="syntax")
        need(bad["line"] == 2, "应指向包含错误占位符的行")
    for expression in ("{open(1)}", "{__import__(1)}", "{1:04d}", "{1,:s}"):
        attempt("print(f'" + expression + "')", reason="unsupported")
    bad = attempt("n = 0\nprint(f'{1 // n}')", reason="runtime")
    need(bad["actual"] == "ZeroDivisionError" and bad["line"] == 2, "替换字段应计算表达式并定位报错")
    for keyword in ("is", "as", "finally"):
        attempt(f"{keyword} = 1\n" + reference, "test", "syntax")
    for bad_target in ("a,b: int = 1,2", "a: int = b = 1", "(a,) += 1", "[a] += [1]"):
        attempt(bad_target + "\n" + reference, "test", "syntax")
    attempt("a, *rest = [1,2,3]", reason="unsupported")
    attempt("a = [1, 2]\na[:] = [3]", reason="unsupported")
    attempt("def f(a=1, b): pass", reason="syntax")
    attempt("def summarize(raw)\n    pass", reason="syntax")
    page.locator("#lab-result .text-link").first.click()
    need(editor.evaluate("el=>el.selectionStart===0 && el.selectionEnd===18"), "未定位到语法错误行")
    attempt("def another(raw): pass", reason="missing")
    attempt("while True: pass", reason="timeout")
    attempt("sum(x for x in range(500) for y in range(500) if False)", reason="timeout")
    attempt("try:\n    while True: pass\nexcept Exception: pass", reason="timeout")
    attempt("try:\n    while True: pass\nexcept: pass", reason="timeout")
    attempt("try: pass\nexcept: pass\nexcept ValueError: pass", reason="syntax")
    attempt("for i in []: pass\nelse: break", reason="syntax")
    raised = attempt("try:\n    int('bad')\nexcept ValueError:\n    raise", reason="runtime")
    need(raised["actual"] == "ValueError" and raised["line"] == 2, "重新抛出时应定位到原错误行")
    attempt("try: 'abc'.upper(int('bad'))\nexcept Exception: pass", reason="unsupported")
    # Recursive and oversized comparisons run only in the bounded worker.
    cycle = attempt("a = []\nb = []\na.append(a)\nb.append(b)\nprint(a < b)", reason="limit")
    need(cycle["actual"] == "RecursionLimit", "两条不同的自引用列表应停止比较")
    dict_cycle = attempt("d1 = {}\nd1['a'] = d1\nd2 = {}\nd2['a'] = d2\nprint(d1 == d2)", reason="limit")
    need(dict_cycle["actual"] == "RecursionLimit", "两条不同的自引用字典应停止比较")
    attempt("a = [0] * 30000\nb = list(a)\nfor i in range(5):\n    print(a < b)", reason="timeout")
    attempt("print('x' * 5000)", reason="output")
    attempt("print('a','b',sep='x'*4095, end='')", reason="output")
    attempt("print(end='x' * 4097)", reason="output")
    attempt("x = [0] * 1000000", reason="limit")
    attempt("x = range(1000000)", reason="limit")
    need(attempt("sum([[1]] * 1200, [])", reason="limit")["actual"] == "MemoryLimit",
         "带初值求和时，拼接新列表也要计入限额")
    need(attempt("sum([1], 9007199254740991)", reason="limit")["actual"] == "IntegerLimit",
         "带初值求和时也要限制整数范围")
    need(attempt("int('９００７１９９２５４７４０９９２')", reason="limit")["actual"] == "IntegerLimit",
         "十进制文本转换后也要限制整数范围")
    need(attempt("s = '٠' * 30000\nfor i in range(25):\n    int(s)", reason="limit")["actual"] == "MemoryLimit",
         "反复转换长文本也要计入限额")
    # Worker only: never run growing sequences in an unrestricted native process.
    for code in ("a = [1]\na *= 1000000", "a = [0] * 20000\na += a", "a = [1]\na += map(int, a)", "a = [0] * 20000\na.extend(a)",
                 "{i: i for i in range(40000)}", "{i for i in range(40000)}", "('a' * 1000).replace('a', 'x' * 1000)"):
        need(attempt(code, reason="limit")["actual"] == "MemoryLimit", "容器增长必须受限")
    attempt("a = [0] * 10000\nfor i in range(20):\n    a.pop(0)", reason="timeout")
    attempt("a = list(range(30000))\nfor i in range(10):\n    sorted(a)", reason="timeout")
    for expr in ("import os", "import math", "import itertools", "from os import path", "from collections import Counter",
                 "from collections import *", "from collections import deque, Counter",
                 "from itertools import count", "from itertools import *", "from itertools import product, chain",
                 "open('file')", "raw.__class__"):
        attempt("def summarize(raw): " + expr, reason="unsupported")
    for expr in ("fetch('/example')", "localStorage.getItem('key')", "document.cookie()"):
        data = attempt("def summarize(raw): " + expr, reason="runtime")
        need(data["actual"] == "NameError", "浏览器接口不应存在")
    page.evaluate("firstLab.tryInput('<b>raw</b>')")
    need(raw.evaluate("el => el === document.activeElement"), "没有聚焦变式输入框")
    attempt("def summarize(raw): return raw", reason="wrong")
    need(page.locator("#lab-result b").count() == 0, "运行结果不应解释为 HTML")
    for width in (320, 390, 1024, 1390):
        page.set_viewport_size({"width": width, "height": 860})
        need(page.locator("main").evaluate("el => el.scrollWidth <= el.clientWidth+1"), f"宽 {width} 时页面溢出")
    print("PASS 编辑器、运行、首个错例、边界、语法错误、超时、资源上限、线程隔离与窄屏排版")

    key = "reading-library.lab.v1"
    need(not page.evaluate("k=>localStorage.getItem(k)", key), "草稿不应自动落盘")
    editor.fill(reference)
    keep.check()
    page.reload()
    editor.wait_for()
    need(editor.input_value() == reference and keep.is_checked(), "未恢复自愿保存的代码")
    keep.uncheck()
    need(not page.evaluate("k=>localStorage.getItem(k)", key), "关闭保存后应删除本机副本")
    page.reload()
    editor.wait_for()
    need(editor.input_value() != reference and not keep.is_checked(), "不保留草稿时刷新应还原起步程序")
    print("PASS 自愿保存、刷新恢复和删除草稿")


def check_draft_conflicts(page, base, errors):
    """Two tabs share only this test context. Never load a persistent profile."""
    key = "reading-library.lab.v1"
    other = page.context.new_page()
    other.on("pageerror", lambda error: errors.append(str(error)))
    other.goto(base)
    other.locator(".home-lab").click()
    editor, raw, keep = (page.locator("#lab-" + name) for name in ("code", "input", "keep"))
    notice = page.locator("#lab-memory")

    def saved():
        return page.evaluate("key => JSON.parse(localStorage.getItem(key))?.items.W1", key)

    def check_local(code, text):
        need((editor.input_value(), raw.input_value()) == (code, text), "其他标签页覆盖了本页代码或输入")
        need(not keep.is_checked(), "外部写入不应替编辑中的标签页打开保存")

    page.evaluate("""() => {
      window.draftEvents = 0;
      addEventListener("storage", e => { if (e.key === "reading-library.lab.v1") draftEvents++; });
    }""")
    editor.fill("# local")
    raw.fill("0, 7")
    other.fill("#lab-code", "# remote")
    other.fill("#lab-input", "7, 0")
    other.check("#lab-keep")
    page.wait_for_function("draftEvents > 0")
    check_local("# local", "0, 7")
    editor.fill("# more")
    need(saved() == {"code": "# remote", "input": "7, 0"}, "冲突期间仍在写入")
    page.evaluate("firstLab.open()")
    check_local("# more", "0, 7")
    page.set_viewport_size({"width": 320, "height": 800})
    need(page.locator("main").evaluate("el => el.scrollWidth <= el.clientWidth+1"), "冲突提示在窄屏溢出")
    page.once("dialog", lambda dialog: dialog.dismiss())
    page.click("#lab-load")
    check_local("# more", "0, 7")
    page.once("dialog", lambda dialog: dialog.accept())
    page.click("#lab-load")
    need(editor.input_value() == "# remote" and raw.input_value() == "7, 0" and keep.is_checked(),
         "允许载入后应恢复两个字段")

    # Simulate a writer whose storage event has not arrived before our next keystroke.
    page.evaluate("""key => localStorage.setItem(key, JSON.stringify({
      version:1, items:{W1:{code:"# newer", input:"2"}}
    }))""", key)
    raw.fill("4, 6")
    check_local("# remote", "4, 6")
    need(saved()["code"] == "# newer", "写入之前未检查最新版本")
    page.once("dialog", lambda dialog: dialog.dismiss())
    page.click("#lab-replace")
    need(saved()["code"] == "# newer", "取消时不应写盘")
    page.once("dialog", lambda dialog: dialog.accept())
    page.click("#lab-replace")
    need(saved() == {"code": "# remote", "input": "4, 6"} and keep.is_checked(),
         "明确替换后未保存本页内容")
    other.wait_for_selector("#lab-load")
    need(other.input_value("#lab-input") == "7, 0", "覆盖时应给另一页保留恢复机会")
    keep.uncheck()
    other.wait_for_selector("#lab-load", state="hidden")
    other.fill("#lab-code", "# changed after removal")
    need(saved() is None, "其他标签页关闭保存后不应写回草稿")
    other.close()

    keep.check()
    page.evaluate("""() => {
      window.originalSave = Storage.prototype.setItem;
      Storage.prototype.setItem = function () { throw new DOMException("full", "QuotaExceededError"); };
    }""")
    editor.fill("# retry")
    check_local("# retry", "4, 6")
    need("失败" in notice.text_content() and saved()["code"] == "# remote", "写盘失败应保留上一份草稿")
    page.evaluate("() => { Storage.prototype.setItem = window.originalSave; }")
    keep.check()
    need(saved()["code"] == "# retry", "恢复存储后应能重新保存")
    page.evaluate("key => localStorage.removeItem(key)", key)
    raw.fill("5")
    check_local("# retry", "5")
    need(saved() is None, "收到删除通知之前也不得恢复已关闭的保存")

    # Storage becomes available after a read failure. An empty store can be
    # opted into immediately, but an existing copy still needs confirmation.
    def interrupt_read():
        page.evaluate("""key => {
          const read = Storage.prototype.getItem;
          Storage.prototype.getItem = function (k) {
            if (k === key) throw new DOMException("blocked", "SecurityError");
            return read.call(this, k);
          };
          try { dispatchEvent(new StorageEvent("storage", {key})); }
          finally { Storage.prototype.getItem = read; }
        }""", key)
        need("无法访问" in notice.text_content(), "存储暂时无法访问时应提示保留代码")

    interrupt_read()
    keep.check()
    need(saved() == {"code": "# retry", "input": "5"}, "恢复访问空存储后，勾选一次就应保存")
    retry_delete = page.locator("#lab-remove")
    for stale in (False, True):
        page.evaluate("""key => {
          const remove = Storage.prototype.removeItem;
          Storage.prototype.removeItem = function (k) {
            if (k === key) throw new DOMException("blocked", "SecurityError");
            return remove.call(this, k);
          };
          window.restoreDelete = () => { Storage.prototype.removeItem = remove; };
        }""", key)
        keep.uncheck()
        editor.fill("# not saved")
        need(retry_delete.is_visible() and not page.locator("#lab-replace").is_visible() and
             saved()["code"] == "# retry", "删除失败后须暂停保存并提供单独的重试入口")
        page.evaluate("restoreDelete()")
        if stale:
            page.evaluate("""key => localStorage.setItem(key, JSON.stringify({
              version:1, items:{W1:{code:"# new copy", input:"6"}}
            }))""", key)
        retry_delete.click()
        check_local("# not saved", "5")
        need(not retry_delete.is_visible(), "重试后仍在要求删除草稿")
        if stale:
            need(saved()["code"] == "# new copy" and page.locator("#lab-load").is_visible(),
                 "重试删除不能清除其他标签页的新副本")
        else:
            need(saved() is None, "恢复访问后应能直接删除旧草稿")
            editor.fill("# retry")
            keep.check()
    interrupt_read()
    keep.click()
    check_local("# not saved", "5")
    need(saved()["code"] == "# new copy", "恢复存储后不能自动覆盖已有副本")
    print("PASS 草稿读取恢复、单独重试删除和延迟写入保护")

    page.evaluate("key => localStorage.setItem(key, '{broken')", key)
    page.reload()
    editor.wait_for()
    editor.fill("# recovery")
    need(not page.locator("#lab-load").is_visible() and page.locator("#lab-replace").is_visible()
         and page.evaluate("key => localStorage.getItem(key)", key) == "{broken",
         "损坏的草稿应保留原样，等本人处理")
    need("读取" in notice.text_content(), "损坏的草稿应给出提示")
    page.evaluate("key => localStorage.removeItem(key)", key)
    page.reload()
    editor.wait_for()
    print("PASS 两页草稿、延迟通知、取消与确认冲突选择、停止保存、损坏副本和窄屏")


def check_weeks2_4_worker(page):
    def run(task, code, mode="test", raw=""):
        return page.evaluate("""args => new Promise((resolve, reject) => {
          const worker = new Worker("/judge-worker.js");
          const timer = setTimeout(() => { worker.terminate(); reject(Error("timeout")); }, 3000);
          worker.onmessage = e => { clearTimeout(timer); worker.terminate(); resolve(e.data); };
          worker.onerror = () => { clearTimeout(timer); worker.terminate(); reject(Error("worker")); };
          worker.postMessage(args);
        })""", {"task": task, "code": code, "mode": mode, "input": raw})

    w2 = re.search(r"```python\n(.*?)\n```", (KB / "answers/week2.md").read_text(encoding="utf-8"), re.S)[1]
    w3 = re.search(r"```python\n(.*?)\n```", (KB / "answers/week3.md").read_text(encoding="utf-8"), re.S)[1]
    w4 = re.search(r"```python\n(.*?)\n```", (KB / "answers/week4.md").read_text(encoding="utf-8"), re.S)[1]
    expected_totals = [
        ("snapshot", w2, 6),
        ("counts", w2, 13),
        ("brute_nonempty", w3, 366),
        ("max_nonempty", w3, 366),
        ("equal_range", w4, 336),
        ("batch", w4, 183),
    ]
    for task, code, total in expected_totals:
        res = run(task, code)
        need(res["passed"] and res["passedCount"] == res["total"] == total,
             f"{task} 参考解未通过全部 {total} 组：{res}")

    # Single-run checks including aliased list inputs and InputError
    for task, code, raw, expected_out in [
        ("snapshot", w2, "[[4]] * 2", "[[4], [4]]"),
        ("counts", w2, "5", "(5, 25, 7)"),
        ("brute_nonempty", w3, "[]", "ValueError"),
        ("max_nonempty", w3, "[-3, -1, -2]", "-1"),
        ("equal_range", w4, "[1, 2, 2, 2, 5], 2", "(1, 4)"),
        ("batch", w4, '["A", "B"], ["C", "D"], 2, 1', "(['A', 'B', 'C'], ['D'])"),
    ]:
        res = run(task, code, mode="run", raw=raw)
        need(res["passed"] and res["actual"] == expected_out, f"{task} 单测失败：{res}")

    for task, code, bad_input in [
        ("snapshot", w2, ""),
        ("snapshot", w2, "[[1]], [[2]]"),
        ("snapshot", w2, "['a']"),
        ("counts", w2, "True"),
        ("counts", w2, "-1"),
        ("brute_nonempty", w3, "open('x')"),
        ("equal_range", w4, "[2, 1], 1"),
        ("batch", w4, "['A'], ['B'], 1"),
    ]:
        res = run(task, code, mode="run", raw=bad_input)
        need(res["reason"] == "syntax" and res["actual"] == "InputError" and res["line"] == 0,
             f"{task} 非法输入未报 InputError：{bad_input} -> {res}")

    # Known mistakes, aliasing, mutation, and strict type checks
    mistakes = [
        ("snapshot", "def snapshot(rows): return rows.copy()", "wrong", "共享列表"),
        ("snapshot", "def snapshot(rows):\n    if len(rows) == 2 and rows[0] == rows[1]:\n        c = rows[0].copy()\n        return [c, c]\n    return [r.copy() for r in rows]", "wrong", "共享列表"),
        ("snapshot", "def snapshot(rows):\n    rows.append([9])\n    return [r.copy() for r in rows]", "wrong", "修改了传入"),
        ("snapshot", "def snapshot(rows):\n    out = [r.copy() for r in rows]\n    if rows: rows[0] = rows[0].copy()\n    return out", "wrong", "替换了原列表"),
        ("counts", "def counts(n): return n, n * n, 0", "wrong", "返回值与预期不同"),
        ("counts", "def counts(n): return [n, n * n, 0]", "wrong", "返回值与预期不同"),
        ("counts", "def counts(n): return (False if n == 0 else n), n * n, 0", "wrong", "返回值与预期不同"),
        ("brute_nonempty", "def brute_nonempty(values): return 0", "wrong", "ValueError"),
        ("brute_nonempty", w3 + "\norig = brute_nonempty\ndef brute_nonempty(values):\n    values.sort()\n    return orig(values)", "wrong", "修改了传入"),
        ("max_nonempty", w3 + "\ndef max_nonempty(values): return max(0, brute_nonempty(values))", "wrong", "返回值与预期不同"),
        ("equal_range", "def equal_range(a, x): return 0, 0", "wrong", "返回值与预期不同"),
        ("equal_range", "def equal_range(a, x): return [0, 0]", "wrong", "返回值与预期不同"),
        ("batch", "def batch(initial, arrivals, capacity, quota): return initial + arrivals, []", "wrong", "返回值与预期不同"),
        ("batch", w4 + "\norig_b2 = batch\ndef batch(initial, arrivals, capacity, quota):\n    if capacity < 1: return [], []\n    return orig_b2(initial, arrivals, capacity, quota)", "wrong", "ValueError"),
        ("batch", w4 + "\norig_b = batch\ndef batch(initial, arrivals, capacity, quota):\n    if initial: initial.pop(0)\n    return orig_b(initial, arrivals, capacity, quota)", "wrong", "修改了传入"),
    ]
    for task, code, reason, snippet in mistakes:
        res = run(task, code)
        need(not res["passed"] and res["reason"] == reason and snippet in res["message"],
             f"{task} 未识别错例：{snippet} -> {res}")

    good_comp = "def snapshot(rows): return [list(r) for r in rows]"
    need(run("snapshot", good_comp)["passed"], "列表推导深拷贝应通过 snapshot")
    need(run("brute_nonempty", "def brute_nonempty(values):\n    while True: pass")["reason"] == "timeout",
         "第 3 周死循环应触发超时")
    print("PASS 第 2–4 周判题线程通过全部参考解（6/13/366/366/336/183）、单测、错例、别名、原输入保护与超时")


def check_weeks2_4_ui(page, base):
    w2 = re.search(r"```python\n(.*?)\n```", (KB / "answers/week2.md").read_text(encoding="utf-8"), re.S)[1]
    w3 = re.search(r"```python\n(.*?)\n```", (KB / "answers/week3.md").read_text(encoding="utf-8"), re.S)[1]
    w4 = re.search(r"```python\n(.*?)\n```", (KB / "answers/week4.md").read_text(encoding="utf-8"), re.S)[1]

    page.goto(base)
    page.wait_for_function("() => Boolean(treeData)")
    page.evaluate("() => loadDoc('零基础前四周学习路线.md')")
    page.wait_for_selector("h2[id^='第-2-周']")

    def attempt(mode="run", reason="ok", code=None):
        editor = page.locator("#lab-code")
        if code is not None:
            editor.fill(code)
        count = page.evaluate("attempts.length")
        page.locator("#lab-" + mode).click()
        page.wait_for_function("count => attempts.length > count", arg=count)
        data = page.evaluate("attempts.at(-1)")
        need(data["mode"] == mode and data["reason"] == reason and data["passed"] == (reason == "ok"),
             f"预期 {reason}，实际 {data}")
        return data

    # Check roadmap launch buttons for Weeks 2, 3, 4
    for label, expected_week, expected_task in (
        ("在这里写第 2 周程序并自测", "W2", "snapshot"),
        ("在这里写第 3 周程序并自测", "W3", "brute_nonempty"),
        ("在这里写第 4 周程序并自测", "W4", "equal_range"),
    ):
        page.evaluate("() => loadDoc('零基础前四周学习路线.md')")
        page.get_by_role("button", name=label).click()
        page.wait_for_selector(f'.lab-weeks [data-week="{expected_week}"][aria-pressed="true"]')
        need(page.locator(f'.lab-tabs [data-method="{expected_task}"][aria-pressed="true"]').count() == 1,
             f"{label} 未打开 {expected_task}")

    page.evaluate("""() => {
      window.attempts = [];
      window.addEventListener("lab-attempt", e => attempts.push(e.detail));
    }""")

    # Verify starter diffs, coach hint + variant input, and passing self-tests across Weeks 2-4
    suites = [
        ("W2", w2, [("snapshot", 6), ("counts", 13)]),
        ("W3", w3, [("brute_nonempty", 366), ("max_nonempty", 366)]),
        ("W4", w4, [("equal_range", 336), ("batch", 183)]),
    ]
    for week_id, ref_code, tasks in suites:
        page.locator(f'.lab-weeks [data-week="{week_id}"]').click()
        bad = attempt("run", "wrong")
        need(bad["reason"] == "wrong", f"{week_id} 初始代码应展示差异")
        if week_id == "W2":
            page.get_by_role("button", name="给我一条提示").click()
            need("copy()" in page.locator("#lab-coach").text_content(), "W2 提示应说明逐行复制")
            page.get_by_role("button", name="换这个输入").click()
            need(page.locator("#lab-input").input_value() == "[[4]] * 2", "W2 提示变式输入未填充")
            page.get_by_role("button", name="返回原题").click()
            need(page.locator("#lab-input").input_value() == "[[1], [2, 3]]", "W2 未返回原输入")
        for task_name, total in tasks:
            page.locator(f'.lab-tabs [data-method="{task_name}"]').click()
            need(f"自测 {total} 组" in page.locator("#lab-test").text_content(), f"{task_name} 按钮组数不对")
            res = attempt("test", "ok", ref_code)
            need(res["passedCount"] == res["total"] == total, f"{task_name} UI 自测未通过 {total} 组")
            need(f"{total} 组全部通过" in page.locator("#lab-result").text_content(), f"{task_name} 未显示全部通过")

    # Test narrow viewports with .lab-weeks visible
    for width in (320, 390):
        page.set_viewport_size({"width": width, "height": 860})
        need(page.locator("main").evaluate("el => el.scrollWidth <= el.clientWidth+1"), f"宽 {width} 时四周切换栏溢出")
    page.set_viewport_size({"width": 1280, "height": 860})

    # Verify reviewBook & insights.seen integration
    page.evaluate("() => loadDoc('answers/week2.md')")
    page.wait_for_selector("#prose h1")
    states = page.evaluate("""() => Object.fromEntries(
      reviewBook.collect(new Map(), [], reviewBook.today()).map(t => [t.id, t.state])
    )""")
    need(states.get("W2") == "helped" and states.get("W2.counts") == "solo",
         f"W2 看解与提示状态错误：{states}")
    need(states.get("W3.max") == "solo" and states.get("W4.batch") == "solo",
         f"W3/W4 独立通过状态错误：{states}")

    # Test failing test retry button on W4 equal_range
    page.evaluate("() => switchTab('lab', true, 'equal_range')")
    attempt("test", "wrong", "def equal_range(a, x): return 0, 0")
    page.get_by_role("button", name="用这组输入重试").click()
    need(page.locator("#lab-input").input_value() == "[-1], -2" or "," in page.locator("#lab-input").input_value(),
         "W4 重试按钮未填入失败用例")

    # Multi-week draft persistence (W1 + W2 saved independently, then cleaned up)
    page.evaluate("key => localStorage.removeItem(key)", "reading-library.lab.v1")
    page.evaluate("() => history.replaceState(null, '')")
    page.goto(base)
    page.locator(".home-lab").click()
    page.locator("#lab-code").fill("# w1 draft")
    page.locator("#lab-keep").check()
    page.locator('.lab-weeks [data-week="W2"]').click()
    page.locator("#lab-code").fill("# w2 draft")
    saved = page.evaluate("() => JSON.parse(localStorage.getItem('reading-library.lab.v1'))")
    need(saved["items"]["W1"]["code"] == "# w1 draft" and saved["items"]["W2"]["code"] == "# w2 draft",
         f"多周草稿未分别保存：{saved}")
    page.evaluate("() => history.replaceState(null, '')")
    page.goto(base)
    page.locator(".home-lab").click()
    need(page.locator("#lab-code").input_value() == "# w1 draft", "刷新后未恢复 W1 草稿")
    page.locator('.lab-weeks [data-week="W2"]').click()
    need(page.locator("#lab-code").input_value() == "# w2 draft", "刷新后未恢复 W2 草稿")
    page.locator("#lab-keep").uncheck()
    need(page.evaluate("() => localStorage.getItem('reading-library.lab.v1')") is None, "取消保存后未删除多周草稿")
    # Clear synthetic review/insight entries before later tests
    page.evaluate("() => localStorage.removeItem('reading-library.review.v1')")
    page.evaluate("() => localStorage.removeItem('reading-library.insights.v1')")
    print("PASS 第 2–4 周路线入口、界面自测（6/13/366/366/336/183）、提示变式、错题本、多周草稿与窄屏")


def check_extended_worker(page):
    import json
    import runpy

    def run(task, code, mode="test", raw=""):
        return page.evaluate("""args => new Promise((resolve, reject) => {
          const worker = new Worker("/judge-worker.js");
          const timer = setTimeout(() => { worker.terminate(); reject(Error("timeout")); }, 3000);
          worker.onmessage = e => { clearTimeout(timer); worker.terminate(); resolve(e.data); };
          worker.onerror = () => { clearTimeout(timer); worker.terminate(); reject(Error("worker")); };
          worker.postMessage(args);
        })""", {"task": task, "code": code, "mode": mode, "input": raw})

    g1_code = """def parse_table(text, peaks):
    groups = {}
    count = total = 0
    lines = text.replace("\\r\\n", "\\n").removesuffix("\\n").split("\\n")
    if not lines or lines[0] != "subject\\tminutes":
        raise ValueError("line 1: invalid header")
    for number, raw in enumerate(lines[1:], start=2):
        if "\\r" in raw:
            raise ValueError(f"line {number}: bare CR")
        fields = raw.split("\\t")
        if len(fields) != 2:
            raise ValueError(f"line {number}: expected two fields")
        name, token = fields[0].strip(), fields[1].strip()
        if not name:
            raise ValueError(f"line {number}: missing subject")
        if not (1 <= len(token) <= 9 and token.isascii() and token.isdecimal()):
            raise ValueError(f"line {number}: invalid minutes")
        minutes = int(token)
        count += 1
        total += minutes
        prev = groups.get(name, 0)
        groups[name] = max(prev, minutes) if peaks else prev + minutes
    if count == 0:
        raise ValueError("line 2: no records")
    return count, total, groups

def parse_minutes(text):
    return parse_table(text, False)

def parse_peaks(text):
    return parse_table(text, True)"""

    g3_code = re.search(r"```python\n(.*?)\n```", (KB / "answers/G3.md").read_text(encoding="utf-8"), re.S)[1]

    m26_code = """GOALS = ((2, 10, 8), (5, 12, 6))

def _parse_activity(text):
    normalized = text.replace("\\r\\n", "\\n")
    if "\\r" in normalized:
        raise ValueError("lone cr")
    lines = normalized.removesuffix("\\n").split("\\n")
    if lines[0] != "reader\\tday\\tdone" or len(lines) == 1:
        raise ValueError("bad header or empty")
    records = {}
    for line in lines[1:]:
        parts = line.split("\\t")
        if len(parts) != 3:
            raise ValueError("bad columns")
        reader, day, count = parts
        if not (1 <= len(reader) <= 3 and reader.isascii() and reader.isdecimal()):
            raise ValueError("bad reader")
        if day not in ("1", "2", "3"):
            raise ValueError("bad day")
        if count == "?":
            value = None
        elif count == "0" or (1 <= len(count) <= 2 and count.isascii() and count.isdecimal() and not count.startswith("0")):
            value = int(count)
        else:
            raise ValueError("bad done")
        key = (reader, int(day))
        if key in records and records[key] != value:
            raise ValueError("conflict")
        records[key] = value
    return records

def _stats(values):
    known = [v for v in values if v is not None]
    total = sum(known)
    return {"seen": len(values), "known": len(known), "total": total,
            "mean": total / len(known) if known else None}

def summarize_activity(text):
    records = _parse_activity(text)
    rows = []
    grid = []
    for reader in sorted({key[0] for key in records}):
        keys = [(reader, day) for day in (1, 2, 3)]
        present = [records[k] for k in keys if k in records]
        rows.append({"reader": reader, **_stats(present)})
        grid.append([records.get(k) for k in keys])
    passed = [
        [[None if v is None else int(v >= target)
          for v, target in zip(row, goals)] for row in grid]
        for goals in GOALS
    ]
    return {"rows": rows, "overall": _stats(list(records.values())), "passed": passed}"""

    for task, code, total in [
        ("parse_minutes", g1_code, 23),
        ("parse_peaks", g1_code, 25),
        ("brute_routes", g3_code, 1100),
        ("shortest_routes", g3_code, 1100),
        ("summarize_activity", m26_code, 18),
    ]:
        res = run(task, code)
        need(res["passed"] and res["passedCount"] == res["total"] == total,
             f"{task} 参考解未通过全部 {total} 组：{res}")

    # Cross-check M26 worker output on activity.tsv against finals/m26/report.py
    raw_activity = (KB / "examples/finals/m26/activity.tsv").read_bytes()
    ref_m26 = runpy.run_path(str(KB / "examples/finals/m26/report.py"))
    expected_m26 = ref_m26["build"](ref_m26["parse"](raw_activity))
    single_m26 = run("summarize_activity", m26_code, mode="run", raw=repr(raw_activity.decode("utf-8")))
    need(single_m26["passed"], f"M26 单测失败：{single_m26}")
    got_m26 = eval(single_m26["actual"], {"__builtins__": {}}, {"None": None})
    need(json.dumps(got_m26, sort_keys=True) == json.dumps(expected_m26, sort_keys=True),
         f"M26 浏览器结果与 report.py 不符：{got_m26} vs {expected_m26}")

    # Verify G1 InputError, missing line N, trailing-tab bug, overwrite bug
    for task, bad_in in [
        ("parse_minutes", "123"),
        ("brute_routes", "[[1], [0]]"),
        ("shortest_routes", "[]"),
        ("summarize_activity", "1, 2"),
    ]:
        res = run(task, {"parse_minutes": g1_code, "summarize_activity": m26_code}.get(task, g3_code), mode="run", raw=bad_in)
        need(res["reason"] == "syntax" and res["actual"] == "InputError" and res["line"] == 0,
             f"{task} 非法输入未报 InputError：{bad_in} -> {res}")

    mistakes = [
        ("parse_minutes", g1_code.replace('f"line {number}: invalid minutes"', '"bad"'), "wrong", "缺少准确行号"),
        ("parse_minutes", g1_code.replace('raw.split("\\t")', 'raw.rstrip("\\t").split("\\t")'), "wrong", "ValueError"),
        ("parse_minutes", g1_code.replace("prev + minutes", "minutes"), "wrong", "返回值与预期不同"),
        ("brute_routes", "def brute_routes(graph): return 0, 0", "wrong", "返回值与预期不同"),
        ("shortest_routes", g3_code + "\ndef shortest_routes(graph):\n    d, c = brute_routes(graph)\n    return d, min(c, 1)", "wrong", "返回值与预期不同"),
        ("shortest_routes", "def shortest_routes(graph):\n    graph.clear()\n    return 0, 1", "wrong", "修改了传入"),
        ("summarize_activity", m26_code.replace("int(v >= target)", "v >= target"), "wrong", "返回值与预期不同"),
        ("summarize_activity", m26_code.replace("records[key] != value", "records[key] is not None and value is not None and records[key] != value"), "wrong", "ValueError"),
        ("summarize_activity", m26_code.replace('if "\\r" in normalized:\n        raise ValueError("lone cr")', 'normalized = normalized.replace("\\r", "\\n")'), "wrong", "ValueError"),
    ]
    for task, code, reason, snippet in mistakes:
        res = run(task, code)
        need(not res["passed"] and res["reason"] == reason and snippet in res["message"],
             f"{task} 未识别错例：{snippet} -> {res}")

    need(run("brute_routes", "def brute_routes(graph):\n    while True: pass")["reason"] == "timeout",
         "G3 死循环应触发超时")
    print("PASS G1/G3/M26 判题线程通过全部参考解（23/25/1100/1100/18）、行号校验、report.py 对照、错例与超时")


def check_extended_ui(page, base):
    import time

    g1_code = """def parse_table(text, peaks):
    groups = {}
    count = total = 0
    lines = text.replace("\\r\\n", "\\n").removesuffix("\\n").split("\\n")
    if not lines or lines[0] != "subject\\tminutes":
        raise ValueError("line 1: invalid header")
    for number, raw in enumerate(lines[1:], start=2):
        if "\\r" in raw:
            raise ValueError(f"line {number}: bare CR")
        fields = raw.split("\\t")
        if len(fields) != 2:
            raise ValueError(f"line {number}: expected two fields")
        name, token = fields[0].strip(), fields[1].strip()
        if not name:
            raise ValueError(f"line {number}: missing subject")
        if not (1 <= len(token) <= 9 and token.isascii() and token.isdecimal()):
            raise ValueError(f"line {number}: invalid minutes")
        minutes = int(token)
        count += 1
        total += minutes
        prev = groups.get(name, 0)
        groups[name] = max(prev, minutes) if peaks else prev + minutes
    if count == 0:
        raise ValueError("line 2: no records")
    return count, total, groups

def parse_minutes(text):
    return parse_table(text, False)

def parse_peaks(text):
    return parse_table(text, True)"""

    g3_code = re.search(r"```python\n(.*?)\n```", (KB / "answers/G3.md").read_text(encoding="utf-8"), re.S)[1]

    m26_code = """GOALS = ((2, 10, 8), (5, 12, 6))

def _parse_activity(text):
    normalized = text.replace("\\r\\n", "\\n")
    if "\\r" in normalized:
        raise ValueError("lone cr")
    lines = normalized.removesuffix("\\n").split("\\n")
    if lines[0] != "reader\\tday\\tdone" or len(lines) == 1:
        raise ValueError("bad header or empty")
    records = {}
    for line in lines[1:]:
        parts = line.split("\\t")
        if len(parts) != 3:
            raise ValueError("bad columns")
        reader, day, count = parts
        if not (1 <= len(reader) <= 3 and reader.isascii() and reader.isdecimal()):
            raise ValueError("bad reader")
        if day not in ("1", "2", "3"):
            raise ValueError("bad day")
        if count == "?":
            value = None
        elif count == "0" or (1 <= len(count) <= 2 and count.isascii() and count.isdecimal() and not count.startswith("0")):
            value = int(count)
        else:
            raise ValueError("bad done")
        key = (reader, int(day))
        if key in records and records[key] != value:
            raise ValueError("conflict")
        records[key] = value
    return records

def _stats(values):
    known = [v for v in values if v is not None]
    total = sum(known)
    return {"seen": len(values), "known": len(known), "total": total,
            "mean": total / len(known) if known else None}

def summarize_activity(text):
    records = _parse_activity(text)
    rows = []
    grid = []
    for reader in sorted({key[0] for key in records}):
        keys = [(reader, day) for day in (1, 2, 3)]
        present = [records[k] for k in keys if k in records]
        rows.append({"reader": reader, **_stats(present)})
        grid.append([records.get(k) for k in keys])
    passed = [
        [[None if v is None else int(v >= target)
          for v, target in zip(row, goals)] for row in grid]
        for goals in GOALS
    ]
    return {"rows": rows, "overall": _stats(list(records.values())), "passed": passed}"""

    page.evaluate("() => history.replaceState(null, '')")
    page.goto(base)
    page.wait_for_function("() => Boolean(treeData)")

    # Verify launch buttons from G1.md, G3.md, and M26.md
    for doc_path, btn_label, expected_week, expected_task in (
        ("知识体系补全/G1.md", "在这里写 G1 表格程序并自测", "G1", "parse_minutes"),
        ("知识体系补全/G3.md", "在这里写 G3 图论程序并自测", "G3", "brute_routes"),
        ("知识体系补全/M26.md", "在这里写 M26 数据程序并自测", "M26", "summarize_activity"),
    ):
        page.evaluate("p => loadDoc(p)", doc_path)
        page.get_by_role("button", name=btn_label).click()
        page.wait_for_selector(f'.lab-weeks [data-week="{expected_week}"][aria-pressed="true"]')
        need(page.locator(f'.lab-tabs [data-method="{expected_task}"][aria-pressed="true"]').count() == 1,
             f"{btn_label} 未打开 {expected_task}")

    page.evaluate("""() => {
      window.attempts = [];
      window.addEventListener("lab-attempt", e => attempts.push(e.detail));
    }""")

    def attempt(mode="run", reason="ok", code=None):
        editor = page.locator("#lab-code")
        if code is not None:
            editor.fill(code)
        count = page.evaluate("attempts.length")
        t0 = time.perf_counter()
        page.locator("#lab-" + mode).click()
        page.wait_for_function("count => attempts.length > count", arg=count)
        ms = (time.perf_counter() - t0) * 1000
        data = page.evaluate("attempts.at(-1)")
        need(data["mode"] == mode and data["reason"] == reason and data["passed"] == (reason == "ok"),
             f"预期 {reason}，实际 {data}")
        return data, ms

    timings = {}
    suites = [
        ("G1", g1_code, [("parse_minutes", 23), ("parse_peaks", 25)]),
        ("G3", g3_code, [("brute_routes", 1100), ("shortest_routes", 1100)]),
        ("M26", m26_code, [("summarize_activity", 18)]),
    ]
    for track_id, ref_code, tasks in suites:
        page.locator(f'.lab-weeks [data-week="{track_id}"]').click()
        bad, _ = attempt("run", "wrong")
        need(bad["reason"] == "wrong", f"{track_id} 初始代码应展示差异")
        if track_id == "G1":
            # Verify missing line N hint and variant input switch
            bad_line, _ = attempt("test", "wrong", g1_code.replace('f"line {number}: invalid minutes"', '"bad"'))
            page.get_by_role("button", name="给我一条提示").click()
            need("line N" in page.locator("#lab-coach").text_content(), "G1 提示应说明物理行号 line N")
            page.get_by_role("button", name="换这个输入").click()
            need(page.locator("#lab-input").input_value() == "'subject\\tminutes\\nMath\\t\\n'",
                 "G1 提示变式输入未填充")
            page.get_by_role("button", name="返回原题").click()
            need(page.locator("#lab-input").input_value() == bad_line["input"],
                 f"G1 未返回原输入：{bad_line['input']}")
        for task_name, total in tasks:
            page.locator(f'.lab-tabs [data-method="{task_name}"]').click()
            need(f"自测 {total} 组" in page.locator("#lab-test").text_content(), f"{task_name} 按钮组数不对")
            res, ms = attempt("test", "ok", ref_code)
            timings[task_name] = round(ms)
            need(res["passedCount"] == res["total"] == total, f"{task_name} UI 自测未通过 {total} 组")
            need(f"{total} 组全部通过" in page.locator("#lab-result").text_content(), f"{task_name} 未显示全部通过")

        if track_id == "G1":
            need(page.locator("#lab-g1-help").is_visible(), "应有 G1 两阶段复查入口")
            with TemporaryDirectory() as tmp:
                original = Path(tmp) / "g1.py"
                original.write_bytes(b"# independent work")
                with page.expect_download() as event:
                    page.locator("#lab-download").click()
                download = event.value
                need(download.suggested_filename == "g1_lab.py", "应保留 G1 下载文件名")
                tool = KB / "tools/check_g1_functions.py"
                instructions = page.locator("body").text_content()
                need(f"{tool.name} {download.suggested_filename}" in instructions and
                     "check_g1.py g1.py --challenge" in instructions, "复查命令与下载名不一致")
                target = Path(tmp) / download.suggested_filename
                download.save_as(target)
                need(target.read_text(encoding="utf-8") == ref_code, "G1 下载须保留原稿")
                subprocess.run([sys.executable, str(tool), target.name], cwd=tmp, check=True)
                need(original.read_bytes() == b"# independent work", "不得覆盖 g1.py")

    # Narrow viewports with all 11 week/track pills visible
    need(page.locator(".lab-weeks [data-week]").count() == 11, "应显示 W1-W4/G1/G3/M26 及 4 个沙箱入口共 11 项")
    for width in (320, 390):
        page.set_viewport_size({"width": width, "height": 860})
        need(page.locator("main").evaluate("el => el.scrollWidth <= el.clientWidth+1"),
             f"宽 {width} 时七项练习切换栏溢出")
    page.set_viewport_size({"width": 1280, "height": 860})

    # Verify reviewBook & insights.seen integration on answers/G1.md, G3.md, M26.md
    for ans in ("answers/G1.md", "answers/G3.md", "answers/M26.md"):
        page.evaluate("p => loadDoc(p)", ans)
        page.wait_for_selector("#prose h1")
    states = page.evaluate("""() => Object.fromEntries(
      reviewBook.collect(new Map(), [], reviewBook.today()).map(t => [t.id, t.state])
    )""")
    need(states.get("G1") == "helped" and states.get("G1.peaks") == "solo",
         f"G1 看解与提示状态错误：{states}")
    need(states.get("G3") == "solo" and states.get("G3.fast") == "solo" and states.get("M26") == "solo",
         f"G3/M26 独立通过状态错误：{states}")

    # Verify retry button on G1 parse_minutes failure
    page.evaluate("() => switchTab('lab', true, 'parse_minutes')")
    attempt("test", "wrong", "def parse_minutes(text): return 0, 0, {}")
    page.get_by_role("button", name="用这组输入重试").click()
    need("subject" in page.locator("#lab-input").input_value() or page.locator("#lab-input").input_value() == "''",
         "G1 重试按钮未填入失败用例")

    # Multi-track draft persistence (W1 + G3 + M26 saved independently, then cleaned up)
    page.evaluate("key => localStorage.removeItem(key)", "reading-library.lab.v1")
    page.evaluate("() => history.replaceState(null, '')")
    page.goto(base)
    page.locator(".home-lab").click()
    page.locator("#lab-code").fill("# w1 ext draft")
    page.locator("#lab-keep").check()
    page.locator('.lab-weeks [data-week="G3"]').click()
    page.locator("#lab-code").fill("# g3 draft")
    page.locator('.lab-weeks [data-week="M26"]').click()
    page.locator("#lab-code").fill("# m26 draft")
    saved = page.evaluate("() => JSON.parse(localStorage.getItem('reading-library.lab.v1'))")
    need(saved["items"]["W1"]["code"] == "# w1 ext draft" and
         saved["items"]["G3"]["code"] == "# g3 draft" and
         saved["items"]["M26"]["code"] == "# m26 draft",
         f"跨关卡草稿未分别保存：{saved}")
    page.evaluate("() => history.replaceState(null, '')")
    page.goto(base)
    page.locator(".home-lab").click()
    need(page.locator("#lab-code").input_value() == "# w1 ext draft", "刷新后未恢复 W1 草稿")
    page.locator('.lab-weeks [data-week="G3"]').click()
    need(page.locator("#lab-code").input_value() == "# g3 draft", "刷新后未恢复 G3 草稿")
    page.locator('.lab-weeks [data-week="M26"]').click()
    need(page.locator("#lab-code").input_value() == "# m26 draft", "刷新后未恢复 M26 草稿")
    page.locator("#lab-keep").uncheck()
    need(page.evaluate("() => localStorage.getItem('reading-library.lab.v1')") is None, "取消保存后未删除跨关卡草稿")
    page.evaluate("() => localStorage.removeItem('reading-library.review.v1')")
    page.evaluate("() => localStorage.removeItem('reading-library.insights.v1')")
    print(f"PASS G1/G3/M26 讲义入口、界面自测（23/25/1100/1100/18）、行号提示、错题本、多关卡草稿与窄屏 {timings}")


def main():
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        raise SystemExit("此项选测需要 Playwright 和 Chromium。") from None
    assets = reader_assets.load(KB.parent / ".reader-cache")
    need(assets, "请先运行 python3 reader.py --prepare-offline 准备本地排版组件。")
    answer = (KB / "answers/study_minutes.md").read_text(encoding="utf-8")
    reference = re.search(r"```python\n(.*?)\n```", answer, re.S)[1]
    with TemporaryDirectory() as folder, ThreadingHTTPServer(("127.0.0.1", 0), reader.Handler) as server, \
            patch.object(reader.Handler, "vendor", assets), patch.object(study, "LOG", Path(folder) / "test.jsonl"):
        base = f"http://localhost:{server.server_port}/"
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with sync_playwright() as driver:
                browser = driver.chromium.launch(executable_path=shutil.which("chromium"))
                context = browser.new_context(service_workers="block")
                context.set_default_timeout(8000)
                context.route("**/*", lambda route: route.continue_() if route.request.url.startswith(base)
                              else route.abort())
                headers = context.request.get(base + "judge-worker.js").headers
                need("connect-src 'none'" in headers.get("content-security-policy", ""), "判题线程需要禁止网络访问")
                errors = []
                page = context.new_page()
                page.on("pageerror", lambda e: errors.append(str(e)))
                check_ui(page, base, reference)
                check_weeks2_4_worker(page)
                check_weeks2_4_ui(page, base)
                check_extended_worker(page)
                check_extended_ui(page, base)
                page.evaluate("() => history.replaceState(null, '')")
                page.goto(base)
                page.locator(".home-lab").click()
                check_draft_conflicts(page, base, errors)
                check_print(page)
                from check_tutor import check_tutor
                tutor_page = context.new_page()
                tutor_page.on("pageerror", lambda e: errors.append(str(e)))
                check_tutor(tutor_page, base)
                browser.close()
                need(not errors, str(errors))
                need(not study.LOG.exists(), "编程练习不应写入掌握记录")
        finally:
            server.shutdown()
            thread.join()


if __name__ == "__main__":
    main()
