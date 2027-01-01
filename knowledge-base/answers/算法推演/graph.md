# 最短路线的条数 · 独立题参考解

[回到图搜索独立题](../../知识体系补全/算法推演/graph.md#practice)

0 到 3 有 `0 → 1 → 3` 和 `0 → 2 → 3` 两种两步走法。0 到 5 原来只有经 2、4 的三步走法。新增 `3-5` 后，两种到达 3 的走法都可以再走一步到达 5，总共三种最短走法。

令 `ways[v]` 表示到 v 的最短路线条数。首次发现 v 时，把距离写成 `dist[u] + 1` 并入队。只要从 u 走来恰好满足这个距离，就把 u 的走法数累加进 v。不同的前一站对应互不重叠的路线。下面的两个 `if` 都要检查，第一次发现也要计数。

```python
from collections import deque


def route_count(adj, start, goal):
    dist = [-1] * len(adj)
    ways = [0] * len(adj)
    dist[start], ways[start] = 0, 1
    q = deque([start])
    while q:
        u = q.popleft()
        for v in adj[u]:
            if dist[v] == -1:
                dist[v] = dist[u] + 1
                q.append(v)
            if dist[v] == dist[u] + 1:
                ways[v] += ways[u]
    return dist[goal], ways[goal]


adj = [[1, 2], [0, 3], [0, 3, 4], [1, 2], [2, 5], [4]]
assert route_count(adj, 0, 3) == (2, 2)
assert route_count(adj, 0, 5) == (3, 1)
adj[3].append(5)
adj[5].insert(0, 3)
assert route_count([[], []], 0, 1) == (-1, 0)
assert route_count(adj, 0, 0) == (0, 1)
print(route_count(adj, 0, 5))
```

输出 `(3, 3)`。第一次发现 3 时，到 3 的计数还只有 1。处理完上一层的 2 后，第二条路才算进来。3 出队时上一层已经全部处理完，可以安全地把两条路一起贡献给 5。

按一次整数加法算一步，时间 O(V + E)，额外空间 O(V)。图很大时，路线条数可能需要多位大整数。

**再测一次**　把 0 的邻居次序颠倒。选出的单条路径可能改变，最短边数和条数应保持不变。可以对照 [G3 的走法计数](../../知识体系补全/G3.md)检查差别。
