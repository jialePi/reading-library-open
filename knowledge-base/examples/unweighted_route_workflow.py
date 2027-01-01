"""Directed unweighted shortest route: teaching task, not a weighted solver."""

from collections import deque
import re
import sys


MAX_N = 100_000
MAX_M = 200_000
MAX_INPUT_BYTES = 4_000_000
MAX_FIELD_DIGITS = len(str(max(MAX_N, MAX_M)))
DECIMAL = re.compile(r"[0-9]+\Z")


def shortest_route(n, edges, source, target):
    """Return one shortest vertex path or None. Vertices are 1..n."""
    if not 1 <= n <= MAX_N or not 1 <= source <= n or not 1 <= target <= n:
        raise ValueError("vertex count or endpoint out of range")
    if len(edges) > MAX_M:
        raise ValueError("too many edges")
    graph = [[] for _ in range(n + 1)]
    for u, v in edges:
        if not 1 <= u <= n or not 1 <= v <= n:
            raise ValueError("edge endpoint out of range")
        graph[u].append(v)

    parent = [-1] * (n + 1)
    parent[source] = source
    queue = deque([source])
    while queue and parent[target] == -1:
        u = queue.popleft()
        for v in graph[u]:
            if parent[v] == -1:
                parent[v] = u
                queue.append(v)
    if parent[target] == -1:
        return None
    path = [target]
    while path[-1] != source:
        path.append(parent[path[-1]])
    path.reverse()
    return path


def brute_distance(n, edges, source, target):
    """Independent simple-path enumeration for small graph checks only."""
    if not 1 <= n <= 8 or len(edges) > 20:
        raise ValueError("oracle accepts n<=8 and m<=20 only")
    if not 1 <= source <= n or not 1 <= target <= n:
        raise ValueError("vertex endpoint out of range")
    graph = [[] for _ in range(n + 1)]
    for u, v in edges:
        if not 1 <= u <= n or not 1 <= v <= n:
            raise ValueError("edge endpoint out of range")
        graph[u].append(v)
    best = None
    seen = {source}

    def visit(u, depth):
        nonlocal best
        if u == target:
            best = depth if best is None else min(best, depth)
            return
        for v in graph[u]:
            if v not in seen:
                seen.add(v)
                visit(v, depth + 1)
                seen.remove(v)

    visit(source, 0)
    return best


def parse_input(raw):
    if len(raw) > MAX_INPUT_BYTES:
        raise ValueError("input exceeds 4000000 bytes")
    try:
        lines = raw.decode("ascii").splitlines()
    except UnicodeDecodeError as exc:
        raise ValueError("input must contain ASCII decimal fields") from exc
    if not lines:
        raise ValueError("expected header: n m source target")

    def numbers(line, count, label):
        words = line.split()
        if len(words) != count or any(DECIMAL.fullmatch(w) is None for w in words):
            raise ValueError(f"{label}: expected {count} nonnegative decimal integers")
        values = []
        for word in words:
            # Leading zeros count toward the byte budget, not the numeric range.
            digits = word.lstrip("0") or "0"
            if len(digits) > MAX_FIELD_DIGITS:
                raise ValueError(f"{label}: integer out of range")
            values.append(int(digits))
        return tuple(values)

    n, m, source, target = numbers(lines[0], 4, "line 1")
    if not 1 <= n <= MAX_N or not 0 <= m <= MAX_M:
        raise ValueError("n must be 1..100000 and m must be 0..200000")
    if len(lines) != m + 1:
        raise ValueError(f"expected exactly {m} edge lines")
    edges = [numbers(line, 2, f"line {i}") for i, line in enumerate(lines[1:], 2)]
    if not 1 <= source <= n or not 1 <= target <= n:
        raise ValueError("source or target out of range")
    if any(not 1 <= u <= n or not 1 <= v <= n for u, v in edges):
        raise ValueError("edge endpoint out of range")
    return n, edges, source, target


def solve(raw):
    n, edges, source, target = parse_input(raw)
    route = shortest_route(n, edges, source, target)
    if route is None:
        return "-1\n"
    return f"{len(route) - 1}\n{' '.join(map(str, route))}\n"


def main():
    sys.stdout.reconfigure(newline="\n")
    try:
        raw = sys.stdin.buffer.read(MAX_INPUT_BYTES + 1)
        sys.stdout.write(solve(raw))
    except ValueError as exc:
        print(f"input error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
