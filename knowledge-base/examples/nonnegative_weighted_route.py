"""Minimum-total-cost path in a directed graph with nonnegative integer edges.

Input: n m s t, then exactly m lines of u v w (1-based vertices).
Output: minimum cost and one vertex path, or -1 if unreachable.
"""

from __future__ import annotations

import heapq
import sys


MAX_BYTES = 12_000_000
MAX_VERTICES = 100_000
MAX_EDGES = 200_000
MAX_WEIGHT = 1_000_000_000
MAX_FIELD_DIGITS = len(str(max(MAX_VERTICES, MAX_EDGES, MAX_WEIGHT)))


def parse(raw: bytes) -> tuple[int, int, int, list[list[tuple[int, int]]]]:
    if len(raw) > MAX_BYTES:
        raise ValueError("input exceeds byte limit")
    try:
        lines = raw.decode("ascii").splitlines()
    except UnicodeDecodeError as error:
        raise ValueError("input must be ASCII") from error
    if not lines or len(lines[0].split()) != 4:
        raise ValueError("expected n m s t")

    def fields(line: str, count: int) -> list[int]:
        parts = line.split()
        if len(parts) != count or not all(part.isdecimal() for part in parts):
            raise ValueError("expected unsigned decimal fields")
        # Leading zeros count toward the byte budget, not the numeric range.
        values = []
        for part in parts:
            digits = part.lstrip("0") or "0"
            if len(digits) > MAX_FIELD_DIGITS:
                raise ValueError("integer out of range")
            values.append(int(digits))
        return values

    n, m, s, t = fields(lines[0], 4)
    if not (1 <= n <= MAX_VERTICES and 0 <= m <= MAX_EDGES and 1 <= s <= n and 1 <= t <= n):
        raise ValueError("header out of range")
    if len(lines) != m + 1:
        raise ValueError("edge line count differs from m")
    graph: list[list[tuple[int, int]]] = [[] for _ in range(n)]
    for line in lines[1:]:
        u, v, w = fields(line, 3)
        if not (1 <= u <= n and 1 <= v <= n and 0 <= w <= MAX_WEIGHT):
            raise ValueError("edge endpoint or weight out of range")
        graph[u - 1].append((v - 1, w))
    return s - 1, t - 1, n, graph


def minimum_route(graph: list[list[tuple[int, int]]], source: int, target: int) -> tuple[int, list[int]] | None:
    """Return cost and 0-based witness. Caller must supply a valid nonnegative graph."""
    n = len(graph)
    if not (0 <= source < n and 0 <= target < n):
        raise ValueError("source or target out of range")
    distance: list[int | None] = [None] * n
    parent: list[int | None] = [None] * n
    settled = [False] * n
    distance[source] = 0
    queue: list[tuple[int, int]] = [(0, source)]
    while queue:
        cost, u = heapq.heappop(queue)
        if settled[u] or cost != distance[u]:
            continue  # obsolete lazy entry; a later relaxation found a better route
        settled[u] = True
        if u == target:
            break
        for v, weight in graph[u]:
            if weight < 0:
                raise ValueError("negative edge weight")
            if settled[v]:
                continue
            candidate = cost + weight
            if distance[v] is None or candidate < distance[v]:
                distance[v] = candidate
                parent[v] = u
                heapq.heappush(queue, (candidate, v))
    if distance[target] is None:
        return None
    path = []
    current = target
    while current != source:
        path.append(current)
        predecessor = parent[current]
        if predecessor is None:
            raise AssertionError("finite route without predecessor")
        current = predecessor
    path.append(source)
    path.reverse()
    return distance[target], path


def main() -> None:
    sys.stdout.reconfigure(newline="\n")
    try:
        source, target, _, graph = parse(sys.stdin.buffer.read(MAX_BYTES + 1))
        result = minimum_route(graph, source, target)
    except ValueError as error:
        print(f"input error: {error}", file=sys.stderr)
        raise SystemExit(2) from None
    if result is None:
        sys.stdout.write("-1\n")
        return
    cost, path = result
    sys.stdout.write(f"{cost}\n{' '.join(str(v + 1) for v in path)}\n")


if __name__ == "__main__":
    main()
