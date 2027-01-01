"""Library fair exercises. Inputs follow the contracts in M02.md."""
from heapq import heappop, heappush
from math import inf


def route(n, edges, blocked, start, end):
    """Return the minimum time through open locations, or None."""
    if start in blocked or end in blocked:
        return None
    graph = [[] for _ in range(n)]
    for u, v, minutes in edges:
        if u not in blocked and v not in blocked:
            graph[u].append((v, minutes))
    distance = [inf] * n
    distance[start] = 0
    pending = [(0, start)]
    while pending:
        minutes, u = heappop(pending)
        if minutes != distance[u]:
            continue
        if u == end:
            return minutes
        for v, weight in graph[u]:
            candidate = minutes + weight
            if candidate < distance[v]:
                distance[v] = candidate
                heappush(pending, (candidate, v))
    return None


def coins(stock, amount):
    """Use at most the available quantity of each denomination."""
    best = [0] + [inf] * amount
    for value, limit in stock:
        # Copying the old row accounts for taking zero coins of this kind.
        new = best.copy()
        for total in range(value, amount + 1):
            for count in range(1, min(limit, total // value) + 1):
                candidate = best[total - count * value] + count
                if candidate < new[total]:
                    new[total] = candidate
        best = new
    return None if best[amount] == inf else best[amount]


def rankings(events, k, recent=False):
    """Return a fresh list of the leading IDs after each replacement."""
    queue = []
    version = {}
    snapshots = []
    for index, (name, score) in enumerate(events):
        version[name] = index
        tie = -index if recent else name
        heappush(queue, (-score, tie, name, index))
        leaders = []
        while queue and len(leaders) < k:
            entry = heappop(queue)
            if version[entry[2]] == entry[3]:
                leaders.append(entry)
        snapshots.append([entry[2] for entry in leaders])
        for entry in leaders:
            heappush(queue, entry)
    return snapshots
