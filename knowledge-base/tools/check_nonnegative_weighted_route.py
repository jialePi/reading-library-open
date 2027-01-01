"""Independent small-graph oracle and process contract for weighted routing."""

import importlib.util
import random
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PROGRAM = ROOT / "examples/nonnegative_weighted_route.py"
spec = importlib.util.spec_from_file_location("weighted_route", PROGRAM)
module = importlib.util.module_from_spec(spec)
assert spec and spec.loader
spec.loader.exec_module(module)


def bellman_ford(n, edges, source, target):
    """Full edge-scan reference, with no priority queue or parent logic."""
    distance = [None] * n
    distance[source] = 0
    for _ in range(n - 1):
        changed = False
        for u, v, weight in edges:
            if distance[u] is not None:
                candidate = distance[u] + weight
                if distance[v] is None or candidate < distance[v]:
                    distance[v] = candidate
                    changed = True
        if not changed:
            break
    return distance[target]


def verify_witness(graph, source, target, result, expected):
    if expected is None:
        assert result is None
        return
    assert result is not None
    cost, path = result
    assert cost == expected and path[0] == source and path[-1] == target
    assert len(path) <= len(graph)  # strict improvements prevent zero-cycle parents
    edge_cost = 0
    for u, v in zip(path, path[1:]):
        candidates = [weight for neighbor, weight in graph[u] if neighbor == v]
        assert candidates, (u, v, path)
        edge_cost += min(candidates)
    assert edge_cost == cost


def run(raw):
    return subprocess.run([sys.executable, str(PROGRAM)], input=raw, capture_output=True)


def main():
    sample = b"5 8 1 5\n1 2 8\n1 3 2\n3 2 1\n2 4 2\n3 4 10\n4 5 0\n1 5 20\n2 2 0\n"
    result = run(sample)
    assert result.returncode == 0 and result.stderr == b"" and result.stdout == b"5\n1 3 2 4 5\n"
    for raw, expected in (
        (b"2 0 1 2\n", b"-1\n"),
        (b"1 1 1 1\n1 1 0\n", b"0\n1\n"),
        (b"2 2 1 2\n1 2 9\n1 2 0\n", b"0\n1 2\n"),
        (b"0" * 5000 + b"2 1 1 2\n1 2 " + b"0" * 5000 + b"\n", b"0\n1 2\n"),
    ):
        p = run(raw)
        assert p.returncode == 0 and p.stderr == b"" and p.stdout == expected
    for raw in (
        b"2 1 1 2\n1 2 -1\n",
        b"2 2 1 2\n1 2 1\n",
        b"2 0 1 3\n",
        b"2 0 1 2\nextra\n",
        b"1 0 1 1\n\xff",
        b"2 1 1 2\n1 2 " + b"9" * 5000 + b"\n",
    ):
        p = run(raw)
        assert p.returncode == 2 and p.stdout == b"" and p.stderr.startswith(b"input error:")

    rng = random.Random(20261024)
    checked = 0
    for n in range(1, 7):
        for _ in range(350):
            edges = [(rng.randrange(n), rng.randrange(n), rng.randrange(5))
                     for _ in range(rng.randrange(0, 2 * n * n + 1))]
            graph = [[] for _ in range(n)]
            for u, v, weight in edges:
                graph[u].append((v, weight))
            source, target = rng.randrange(n), rng.randrange(n)
            expected = bellman_ford(n, edges, source, target)
            verify_witness(graph, source, target, module.minimum_route(graph, source, target), expected)
            checked += 1
    print(f"PASS: {checked} independent Bellman-Ford small graphs and path witnesses; CLI sample, zero, unreachable, duplicate, invalid input")


if __name__ == "__main__":
    main()
