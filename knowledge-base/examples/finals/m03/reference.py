"""Three contest problems. The slow functions are for tiny instances only."""
from collections import deque


def blocks_slow(values, low, high, goal):
    total = 0
    for start in range(len(values)):
        current = 0
        for end in range(start, min(start + high, len(values))):
            current += values[end]
            if end - start + 1 >= low and current == goal:
                total += 1
    return total


def blocks(values, low, high, goal):
    prefix = [0]
    for x in values:
        prefix.append(prefix[-1] + x)
    count = {}
    total = 0
    for end in range(low, len(prefix)):
        new = prefix[end - low]
        count[new] = count.get(new, 0) + 1
        expired = end - high - 1
        if expired >= 0:
            old = prefix[expired]
            count[old] -= 1
            if not count[old]:
                del count[old]
        total += count.get(prefix[end] - goal, 0)
    return total


def rides_slow(n, edges, start, end):
    """Enumerate walks in order of length. Depth is bounded by 2n."""
    graph = [[] for _ in range(n)]
    for u, v, color in edges:
        graph[u].append((v, color))

    def exists(u, last, remaining):
        if remaining == 0:
            return u == end
        for v, color in graph[u]:
            if color != last and exists(v, color, remaining - 1):
                return True
        return False

    for steps in range(2 * n + 1):
        if exists(start, None, steps):
            return steps
    return None


def rides(n, edges, start, end):
    graph = [[] for _ in range(n)]
    for u, v, color in edges:
        graph[u].append((v, color))
    # The extra start state has no incoming color.
    seen = set()
    pending = deque([(start, None, 0)])
    while pending:
        u, last, steps = pending.popleft()
        if u == end:
            return steps
        for v, color in graph[u]:
            if color != last and (v, color) not in seen:
                seen.add((v, color))
                pending.append((v, color, steps + 1))
    return None


def roster_slow(values, passes=1):
    best = 0
    for mask in range(1 << len(values)):
        # Each set bit in the intersection represents one adjacent pair.
        if (mask & (mask >> 1)).bit_count() > passes:
            continue
        reward = sum(x for i, x in enumerate(values) if mask & (1 << i))
        best = max(reward, best)
    return best


def roster(values, passes=1):
    # Index by exact number of used passes. Impossible states start at -inf.
    skip = [0] + [float("-inf")] * passes
    take = [float("-inf")] * (passes + 1)
    for x in values:
        new_skip = [max(a, b) for a, b in zip(skip, take)]
        new_take = [x + skip[0]]
        for used in range(1, passes + 1):
            new_take.append(x + max(skip[used], take[used - 1]))
        skip, take = new_skip, new_take
    return max(skip + take)
