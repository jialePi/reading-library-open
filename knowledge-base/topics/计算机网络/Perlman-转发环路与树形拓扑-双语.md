# Interconnections：转发环路与树形拓扑 / Forwarding loops and trees

一个连通图中有两条可选路径。拿掉哪些边能消除环路又保持连通？这里只用图论模型。

## 核心知识 / Core ideas

三台设备首尾相连形成环。如果模型规定每台设备把收到的广播转发到除入口外的其他边，且没有去重或跳数限制，同一信息能绕环返回。保持连通同时选取无环边集，会得到树；树中任意两点之间只有一条简单路径。冗余物理链路仍可存在，但不能都在这个模型中同时转发。

English: Three devices in a ring can circulate a broadcast when each forwards through every edge except the incoming one and there is no duplicate suppression or hop limit. A connected acyclic edge set is a tree with a unique simple path between each pair. Redundant physical links may remain, but not all forward simultaneously in this model.

## 具体例子 / Example

三角形边为AB、BC、CA。移除CA仍可通过B连接A与C；再移除BC则C孤立。下面只验证连通性及树的边数条件，不声称实现生产网络协议。

English: Removing CA from triangle AB–BC–CA leaves A and C connected through B. Removing BC as well isolates C. The example checks graph connectivity and the tree edge-count condition, not a production network protocol.

```python
nodes = {'A', 'B', 'C'}
def connected(edges):
    seen, todo = {'A'}, ['A']
    while todo:
        u = todo.pop()
        for a, b in edges:
            v = b if a == u else a if b == u else None
            if v is not None and v not in seen:
                seen.add(v); todo.append(v)
    return seen == nodes
ring = [('A','B'), ('B','C'), ('C','A')]
tree = ring[:2]
assert connected(ring) and len(ring) == 3
assert connected(tree) and len(tree) == len(nodes)-1
assert not connected(tree[:1])
```

## 常见误区 / Pitfalls

边数少一条并不单独证明是生成树，还需覆盖所有节点且连通。无环不保证最短延迟或负载均衡；故障后恢复连通也需要重新选择有效路径。本模型不用于推断路由协议或现实交换机的全部行为。

English: Having one fewer edge than vertices is insufficient alone: all vertices must be connected. Acyclicity does not guarantee minimum latency or load balancing, and failures require a new usable topology. This model does not describe every routing protocol or real switch behavior.

## 三道自测及答案 / Three checks with answers

1. 三节点树有几条边？ *Edges in a three-node tree?*
2. 删除任意数量边都安全吗？ *Is arbitrary edge removal safe?*
3. 树意味着没有物理备份链路吗？ *Does a tree forbid physical backup links?*

<details>
<summary>核对三题 / Check your reasoning</summary>

1. 2。 *Two.*
2. 不，可能断开网络。 *No. It can disconnect the graph.*
3. 不，物理冗余与当前转发边集不同。 *No. Physical redundancy differs from the active forwarding set.*

</details>

### 先断还是先接？ / Add or remove first?

四个点 A、B、C、D，当前活动边为 `AB BC CD`，备用边为 `AD`。现在要停用 BC，且最终四点仍须连通。假定每一步只能改变一条边。分别画出先启用 AD 和先停用 BC 的中间状态。能否保证每一步都既连通又无环？

*Switch from BC to AD one edge at a time. Can every intermediate graph be both connected and acyclic?*

<details>
<summary>核对变式 / Check the variation</summary>

先接 AD，出现 `A–B–C–D–A` 的环。先断 BC，则只剩 `AB` 与 `CD` 两个分量。最终活动边 `AB AD CD` 连通且无环，但两个操作顺序都留下不满足条件的中间状态。

更一般地，四点树恰有三条边。第一步添边会在原树上产生一个环，第一步删边会把树断开。因此只允许逐边切换时，不存在全程都保持树的方案。若题目允许一次原子替换，两张树之间可直接切换。这个假设需要另行论证。

*Adding first makes a cycle. Removing first disconnects the graph. A one-edge change cannot preserve the tree property at every step.*

</details>


## 目标、复用与来源 / Goal, reuse and source

本轮复用为试点145的主题入口，保留原Perlman文件和来源关系，不新增书目。两本原书均无正文覆盖。目标是同时验证覆盖所有节点与无环；前置是无向图、遍历。[Dordal 2.5](https://intronetworks.cs.luc.edu/1/html/ethernet.html#spanning-tree-algorithm)的开放教材段落核实了在保持可达性时禁用冗余转发路径这一动机。以下验证器与反例为独立图论设计，不实现该协议。

English: This note is reused for pilot 145 while preserving its Perlman filename and provenance, without adding books. Neither original book has body coverage. The goal is to check both connectivity and acyclicity; prerequisites are undirected graphs and traversal. Dordal section 2.5 supports the motivation of disabling redundant forwarding paths while retaining reachability. The validator and counterexample below are original graph models, not the protocol.

## 为什么边数不够 / Why edge count is insufficient

四节点A、B、C、D，仅AB、BC、CA三条边，虽然边数为4-1，却是三角形加孤立D。对有限非空简单无向图，连通加n-1条边才推出树：遍历连通图至少需要n-1条发现新顶点的边，若恰有这么多，便没有额外边形成环。反之树删除任一边都会分成两个分量；激活跨分量备份边可重新连通，激活同分量两点间的边则会成环。

English: Four vertices A,B,C,D with AB,BC,CA have n-1 edges but form a triangle plus isolated D. For a finite nonempty simple undirected graph, connectivity plus n-1 edges implies a tree: traversal needs n-1 discovery edges, leaving none extra to create a cycle. Removing any tree edge splits it into two components. A backup across components reconnects them; an extra edge within one component creates a cycle.

```python
def is_tree(vertices, edges):
    vertices, edges = set(vertices), list(edges)
    adj = {v: set() for v in vertices}
    seen_edges = set()
    for u, v in edges:
        if u not in vertices or v not in vertices or u == v:
            raise ValueError('simple graph required')
        key = frozenset((u, v))
        if key in seen_edges:
            raise ValueError('duplicate edge')
        seen_edges.add(key)
        adj[u].add(v); adj[v].add(u)
    if not vertices:
        return False  # This model requires a nonempty network.
    root = next(iter(vertices))
    reached, todo = {root}, [root]
    while todo:
        for v in adj[todo.pop()]:
            if v not in reached:
                reached.add(v); todo.append(v)
    return reached == vertices and len(edges) == len(vertices) - 1

assert is_tree('ABC', [('A','B'), ('B','C')])
assert not is_tree('ABCD', [('A','B'), ('B','C'), ('C','A')])
assert is_tree('A', [])
assert not is_tree([], [])
try:
    is_tree([], [('A', 'B')])
except ValueError:
    pass
else:
    raise AssertionError('edge without vertices')
```

输入为可哈希节点集合及无自环、无重复的无向边；非法边抛ValueError。空网络约定false，单节点无边为true；预期断言通过无输出。邻接构建与遍历在通常哈希成本假设下O(V+E)时间和空间。旧三节点示例保留，新的验证器回答一般有限简单图问题；二者都不证明真实网络在协议收敛期间无瞬时环。

English: Input hashable vertices and simple undirected edges; invalid edges raise ValueError. Empty networks return false by convention; one vertex without edges returns true. Assertions pass silently. Construction and traversal use O(V+E) expected time and space under ordinary hashing assumptions. The earlier three-node example is retained; the new validator handles general finite simple graphs. Neither proves transient loop freedom during protocol convergence.

**练习**　树的边是 AB、BC、CD。断开 BC 后，添加 AC 能恢复成树吗？如果改为添加 AB 呢？

**Exercise**  A tree has edges AB, BC and CD. After removing BC, does adding AC restore a tree? What if we add AB instead?

<details>
<summary>核对连通性与重复边 / Check connectivity and duplicates</summary>

删除 BC 后，AB 和 CD 分属两个连通分量。AC 连接两个分量，恢复成树。AB 已经存在，重复添加不能连通两个分量，模型会拒绝重复边。

Removing BC separates the tree into two components. Adding AC reconnects them without creating a cycle. AB already exists, so adding it again cannot reconnect the components. The model rejects duplicate edges.

</details>

<details>
<summary>编写依据与参考范围</summary>

Interconnections 第2版未下载；本文独立学习连通图中的环路与生成树，不是原书摘要。只用图论说明为什么去除冗余转发路径有用，不模拟具体STP协议、报文或定时器。

English: The second edition is unavailable. This independent graph-based note explains loops and spanning trees, not a book summary or a simulation of STP messages and timers.

</details>
