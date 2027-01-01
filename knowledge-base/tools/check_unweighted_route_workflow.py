"""Finite cross-check of the directed-route teaching task."""

from pathlib import Path
import importlib.util
import json
import random
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]
PROGRAM = ROOT / "examples/unweighted_route_workflow.py"
spec = importlib.util.spec_from_file_location("unweighted_route_workflow", PROGRAM)
route = importlib.util.module_from_spec(spec)
spec.loader.exec_module(route)


def check_witness(n, edges, source, target):
    answer = route.shortest_route(n, edges, source, target)
    expected = route.brute_distance(n, edges, source, target)
    assert (None if answer is None else len(answer) - 1) == expected
    if answer is not None:
        assert answer[0] == source and answer[-1] == target
        assert len(answer) == len(set(answer))
        assert all((u, v) in set(edges) for u, v in zip(answer, answer[1:]))
    return answer


def run_cli(data):
    return subprocess.run(
        [sys.executable, str(PROGRAM)], input=data, capture_output=True, check=False
    )


def main():
    # Worked graph has cycles, parallel edges, a self-loop and two equal-length routes.
    edges = [(1, 2), (1, 3), (2, 4), (3, 4), (4, 2), (1, 2), (4, 4)]
    assert check_witness(5, edges, 1, 4) == [1, 2, 4]
    assert check_witness(5, edges, 4, 1) is None
    assert check_witness(5, edges, 3, 3) == [3]

    # Independent DFS oracle over every simple directed graph on three vertices.
    possible = [(u, v) for u in range(1, 4) for v in range(1, 4) if u != v]
    exhaustive = 0
    for mask in range(1 << len(possible)):
        small = [e for i, e in enumerate(possible) if mask & (1 << i)]
        for source in range(1, 4):
            for target in range(1, 4):
                check_witness(3, small, source, target)
                exhaustive += 1

    rng = random.Random(20261023)
    random_cases = 0
    for _ in range(400):
        n = rng.randrange(2, 8)
        small = [(rng.randrange(1, n + 1), rng.randrange(1, n + 1))
                 for _ in range(rng.randrange(0, 20))]
        check_witness(n, small, rng.randrange(1, n + 1), rng.randrange(1, n + 1))
        random_cases += 1

    sample = b"5 7 1 4\n1 2\n1 3\n2 4\n3 4\n4 2\n1 2\n4 4\n"
    ok = run_cli(sample)
    assert ok.returncode == 0 and ok.stdout == b"2\n1 2 4\n" and not ok.stderr
    unreachable = run_cli(b"3 1 2 1\n1 2\n")
    assert unreachable.returncode == 0 and unreachable.stdout == b"-1\n"
    same = run_cli(b"3 0 2 2\n")
    assert same.returncode == 0 and same.stdout == b"0\n2\n"

    # A decimal field may contain more characters than Python's int() limit.
    zeros = b"0" * 5000
    padded = run_cli(zeros + b"1 " + zeros + b" 1 1\n")
    assert padded.returncode == 0 and padded.stdout == b"0\n1\n" and not padded.stderr
    padded_edge = run_cli(b"100000 1 1 100000\n1 " + zeros + b"100000\n")
    assert padded_edge.returncode == 0 and padded_edge.stdout == b"1\n1 100000\n"
    at_limit = b"1 0 1 1\n".rjust(route.MAX_INPUT_BYTES, b"0")
    exact = run_cli(at_limit)
    assert exact.returncode == 0 and exact.stdout == b"0\n1\n" and not exact.stderr

    # Reject significant digits before int() can raise its interpreter-specific error.
    huge = b"9" * 5000
    long_fields = [(huge + b" 0 1 1\n", 1), (b"2 1 1 2\n1 " + zeros + huge + b"\n", 2)]
    for data, line in long_fields:
        result = run_cli(data)
        assert result.returncode == 2 and not result.stdout
        assert result.stderr.startswith(f"input error: line {line}: integer out of range".encode())

    bad = [
        b"", b"3 1 1 3\n", b"3 0 1 2\n1 2\n", b"3 1 1 3\n1\n",
        b"3 1 1 3\n1 4\n", b"3 0 0 1\n", b"3 -1 1 2\n",
        b"3 0 1 2\n\n", b"3 0 1 2\n" + bytes([255]), b"3 0 1 2.0\n",
        b"100001 0 1 1\n", b"3 1 1 3\n1 2\n2 3\n",
        zeros + b"100001 0 1 1\n", b"0" + at_limit,
    ]
    for data in bad:
        result = run_cli(data)
        assert result.returncode == 2 and result.stdout == b"" and b"input error:" in result.stderr

    # Large sparse chain checks iterative queue/reconstruction and the stated scale.
    n = 10_000
    chain = [(i, i + 1) for i in range(1, n)]
    answer = route.shortest_route(n, chain, 1, n)
    assert answer is not None and len(answer) == n and answer[0] == 1 and answer[-1] == n

    print(json.dumps({"exhaustive_three_vertex_cases": exhaustive,
                      "seeded_small_cases": random_cases,
                      "invalid_cli_cases": len(bad) + len(long_fields),
                      "large_chain_vertices": n,
                      "worked_route": [1, 2, 4]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
