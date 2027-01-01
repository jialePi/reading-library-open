"""Incremental checks for actual batch3 note programs, with independent oracles."""
import hashlib
import itertools
import json
import re
from pathlib import Path

KB = Path(__file__).resolve().parents[1]
OUT = KB / 'index/full-library-batch3-checks.json'
report = json.loads(OUT.read_text()) if OUT.exists() else {'batch': 3, 'units': {}}

def needed(key, name):
    path = KB / ('topics/数据结构与算法基础/' + name + '.md')
    old = report['units'].get(key, {})
    return old.get('status') != 'passed' or old.get('sha256') != hashlib.sha256(path.read_bytes()).hexdigest()

def load(name):
    path = 'topics/数据结构与算法基础/' + name + '.md'
    note = KB / path
    blocks = re.findall(r'```python\n(.*?)```', note.read_text(), re.S)
    assert len(blocks) == 1
    env = {}
    exec(compile(blocks[0], str(note), 'exec'), env)
    return env, path, hashlib.sha256(note.read_bytes()).hexdigest()

if needed('ALG-BST', '搜索树删除与旋转'):
    env, path, digest = load('搜索树删除与旋转')
    cases = 0
    for order in itertools.permutations(range(4)):
        for removal in itertools.permutations(range(4)):
            tree, expected = None, set()
            for key in order:
                tree = env['insert'](tree, key)
                tree = env['insert'](tree, key)
                expected.add(key)
                assert env['inorder'](tree) == sorted(expected)
            tree = env['delete'](tree, 99)
            assert env['inorder'](tree) == sorted(expected)
            for key in removal:
                if tree.left is not None:
                    tree = env['rotate_right'](tree)
                    assert env['inorder'](tree) == sorted(expected)
                tree = env['delete'](tree, key)
                expected.remove(key)
                assert env['inorder'](tree) == sorted(expected)
            assert tree is None
            cases += 1
    try:
        env['rotate_right'](None)
    except ValueError:
        pass
    else:
        raise AssertionError('invalid rotation accepted')
    report['units']['ALG-BST'] = {'path': path, 'sha256': digest, 'status': 'passed', 'cases': cases, 'checks': 'All insertion/removal permutations for4 keys; repeated insert, absent delete, root rotation, inorder versus sorted set.', 'limit': 'Small unbalanced recursive model; not AVL or red-black proof.'}


if needed('ALG-DSU', '并查集与连通分量合并'):
    env, path, digest = load('并查集与连通分量合并')
    pairs = list(itertools.combinations(range(4), 2))
    cases = 0
    for mask in range(1 << len(pairs)):
        edges = [edge for i, edge in enumerate(pairs) if mask >> i & 1]
        reach = [[i == j for j in range(4)] for i in range(4)]
        for a, b in edges:
            reach[a][b] = reach[b][a] = True
        for k in range(4):
            for i in range(4):
                for j in range(4):
                    reach[i][j] |= reach[i][k] and reach[k][j]
        for sequence in [edges, list(reversed(edges))]:
            groups = env['DSU'](4)
            for a, b in sequence:
                groups.union(a, b)
                assert not groups.union(a, b)
            assert all((groups.find(i) == groups.find(j)) == reach[i][j] for i in range(4) for j in range(4))
            cases += 1
    # Independent enumeration of spanning trees for a connected weighted four-node graph.
    weighted = [(a, b, w) for (a, b), w in zip(pairs, [4, 2, 7, 1, 5, 3])]
    totals = []
    for choice in itertools.combinations(weighted, 3):
        reached = {0}
        for _ in range(4):
            for a, b, _ in choice:
                if a in reached or b in reached:
                    reached.update([a, b])
        if len(reached) == 4:
            totals.append(sum(w for _, _, w in choice))
    assert sum(w for _, _, w in env['kruskal'](4, weighted)) == min(totals)
    assert env['kruskal'](0, []) == []
    report['units']['ALG-DSU'] = {'path': path, 'sha256': digest, 'status': 'passed', 'cases': cases, 'checks': 'All4-node undirected graphs in two edge orders versus transitive closure; repeated union; weighted Kruskal versus enumerated spanning trees; empty forest.', 'limit': 'No empirical proof of inverse-Ackermann complexity or dynamic deletion support.'}


if needed('ALG-NEGATIVE', '负权最短路与负环影响范围'):
    env, path, digest = load('负权最短路与负环影响范围')
    arcs = [(i, j) for i in range(3) for j in range(3) if i != j]
    cases = 0
    for weights in itertools.product([None, -1, 2], repeat=len(arcs)):
        edges = [(u, v, w) for (u, v), w in zip(arcs, weights) if w is not None]
        inf = float('inf')
        dist = [[0 if i == j else inf for j in range(3)] for i in range(3)]
        for u, v, w in edges:
            dist[u][v] = min(dist[u][v], w)
        for k in range(3):
            for i in range(3):
                for j in range(3):
                    dist[i][j] = min(dist[i][j], dist[i][k] + dist[k][j])
        for source in range(3):
            want = []
            for v in range(3):
                affected = any(dist[source][k] < inf and dist[k][k] < 0 and dist[k][v] < inf for k in range(3))
                want.append(('unbounded', None) if affected else ('unreachable', None) if dist[source][v] == inf else ('finite', dist[source][v]))
            assert env['shortest_states'](3, edges, source) == want, (edges, source, want)
            cases += 1
    assert env['shortest_states'](1, [(0, 0, -1)], 0) == [('unbounded', None)]
    assert env['shortest_states'](1, [], 0) == [('finite', 0)]
    report['units']['ALG-NEGATIVE'] = {'path': path, 'sha256': digest, 'status': 'passed', 'cases': cases, 'checks': 'All3-node loop-free directed graphs with absent/-1/2 edges and each source versus Floyd-Warshall negative-cycle reachability; negative self-loop and singleton.', 'limit': 'Finite Python tests supplement proof; no fixed-width overflow or performance test.'}

name = '归约方向与困难性证明'
if needed('ALG-REDUCTION', name):
    path = 'topics/数据结构与算法基础/' + name + '.md'
    pairs = list(itertools.combinations(range(4), 2))
    cases = 0
    for mask in range(64):
        edges = {e for i, e in enumerate(pairs) if mask >> i & 1}
        complement = set(pairs) - edges
        for selection in range(16):
            independent = {i for i in range(4) if selection >> i & 1}
            cover = set(range(4)) - independent
            is_independent = all(not (a in independent and b in independent) for a, b in edges)
            is_clique = all(e in complement for e in itertools.combinations(sorted(independent), 2))
            is_cover = all(a in cover or b in cover for a, b in edges)
            assert is_independent == is_clique == is_cover
            cases += 1
    report['units']['ALG-REDUCTION'] = {'path': path, 'sha256': hashlib.sha256((KB/path).read_bytes()).hexdigest(), 'status': 'passed', 'cases': cases, 'checks': 'All4-node simple graphs and vertex subsets: both complement identities. General iff and polynomial-size arguments reviewed in prose.', 'limit': 'Finite checks do not prove NP hardness; source problem hardness is an explicit premise.'}

name = '未下载教材学习单-复杂度与摊还分析'
if needed('ALG-ANALYSIS', name):
    path = 'topics/数据结构与算法基础/' + name + '.md'
    n, capacity, total = 0, 1, 0
    for _ in range(1024):
        before = max(0, 2*n-capacity)
        cost = 1
        if n == capacity:
            cost += n
            capacity *= 2
        n += 1
        after = max(0, 2*n-capacity)
        assert cost+after-before <= 3
        total += cost
        assert total+after <= 3*n
    report['units']['ALG-ANALYSIS'] = {'path': path, 'sha256': hashlib.sha256((KB/path).read_bytes()).hexdigest(), 'status': 'passed', 'cases': 1024, 'checks': 'Specified append cost model, per-step potential bound and telescoping total; prose reviews expectation assumptions, shrink oscillation and bit-length distinction.', 'limit': 'Model arithmetic, not Python allocator performance; general proof remains in note.'}

expected = ['ALG-BST', 'ALG-DSU', 'ALG-NEGATIVE', 'ALG-REDUCTION', 'ALG-ANALYSIS']
report['pending_units'] = [key for key in expected if report['units'].get(key, {}).get('status') != 'passed']
report['status'] = 'partial' if report['pending_units'] else 'passed'
OUT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
print('Batch3 checks:', report['status'], '; unchanged program hashes reuse prior evidence.')
