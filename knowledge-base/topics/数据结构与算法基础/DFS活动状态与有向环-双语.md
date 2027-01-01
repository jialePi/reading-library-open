# DFS活动状态与有向环 / Active DFS states and directed cycles

先沿 `0 → 1 → 2` 走到尽头。回到 0 时又看见一条 `0 → 2`，这说明图中有环吗？如果把这条边反过来，答案会怎样？

*Does a second visit prove a cycle? Compare the edges 0 → 2 and 2 → 0 after following the path 0 → 1 → 2.*

目标：解释为何访问过的邻居不一定形成环，而仍活动的邻居能证明有向环。前置：邻接表、递归栈、有向路径。

English: Explain why a previously visited neighbor need not imply a cycle, while an active neighbor does. Prerequisites: adjacency lists, recursion stacks and directed paths.

## 三种状态与证明 / Three states and proof

深度优先搜索（depth-first search，DFS）会沿一条路不断深入，走完才回到分岔处。扫描边 `u → v` 时，先看目标 v 的状态。

|状态|含义|接下来怎么做|
|---|---|---|
|0 未发现|从未进入 v|递归访问 v|
|1 活动|v 在本次递归路径中|返回有环|
|2 完成|v 的全部出边都已检查|继续检查 u 的下一条边|

若 v 仍活动，沿递归栈上的树边能从 v 走到 u。再走 `u → v` 就闭合了一个有向环。`u == v` 时得到自环。若 v 已完成，只知道另一条路先到过它，尚无证据证明能从 v 回到 u。

English: State 0 is undiscovered; 1 is entered but unfinished on the current recursion path; 2 has all outgoing edges checked. If u→v reaches active v, tree edges on the stack give a path from v to u, closing a cycle, including a self-loop. Finished v may merely have been reached along another path; it does not establish a return to u.

反向也成立：对任意有向环，考虑最先被发现的环上顶点v；沿环可达的其余顶点会在v完成前被探索，最终出现指向活动祖先的边。外层必须从每个未发现顶点启动，才能覆盖从首个顶点不可达的环。活动改完成必须在全部出边检查之后，不能一进入就完成。

English: Conversely, consider the first discovered vertex v on any directed cycle. The remaining cycle vertices are reachable and explored before v finishes, eventually exposing an edge to an active ancestor. An outer loop must start at every undiscovered vertex to cover unreachable components. Mark a vertex finished only after checking all outgoing edges.

## 代码与追踪 / Code and trace

第 i 行列出从 i 出发的邻居。顶点用 0 到 n−1 的整数编号，允许自环和重复边。函数不修改原列表，返回图中是否存在有向环，非法编号抛出 `ValueError`。保存为 `cycle.py`，运行 `python3 cycle.py`，预期断言全部通过且无输出。

English: Input is an adjacency list over vertices 0 through n-1 with integer neighbor IDs in that range. Self-loops and repeated edges are allowed; input is unchanged. Return whether a directed cycle exists; invalid IDs raise ValueError. Assertions should pass silently.

```python
def has_cycle(graph):
    adj = [tuple(row) for row in graph]
    n = len(adj)
    if any(type(v) is not int or not 0 <= v < n for row in adj for v in row):
        raise ValueError('invalid vertex')
    state = [0] * n
    def visit(u):
        state[u] = 1
        for v in adj[u]:
            if state[v] == 1:
                return True
            if state[v] == 0 and visit(v):
                return True
        state[u] = 2
        return False
    for u in range(n):
        if state[u] == 0 and visit(u):
            return True
    return False

assert not has_cycle([[1, 2], [2], []])
assert has_cycle([[1], [2], [0]])
assert has_cycle([[], [1]])
assert not has_cycle([])
assert not has_cycle([[1, 1], []])
```

用第一个例子，按时间记录每个顶点的状态。

|事件|当前活动路径|`state[0]`|`state[1]`|`state[2]`|
|---|---|---:|---:|---:|
|进入 0|0|1|0|0|
|沿 `0 → 1`|0、1|1|1|0|
|沿 `1 → 2`|0、1、2|1|1|1|
|2 没有出边，返回|0、1|1|1|2|
|1 也处理完，返回|0|1|2|2|
|0 检查第二条边 `0 → 2`|0|1|2|2|

最后一步 2 已经完成，所以这条边不会报环。若改成 `2 → 0`，就在第三行刚进入 2 时发现 0 仍活动，得到环 `0 → 1 → 2 → 0`。此时整次搜索立即返回 `True`，内部状态表也随之丢弃。

English: For 0→1, 0→2, 1→2, enter 0,1,2, then finish 2 and 1. When 0 checks 0→2, vertex 2 is finished, so no cycle is reported. Adding 2→0 reaches active 0 during exploration of 2. Early success may leave active states internally, but the whole function returns immediately; it does not expose a completed DFS forest.

## 限制与误区 / Limits and pitfalls

时间O(V+E)。状态和递归栈O(V)，本实现复制邻接表另需O(V+E)。Python递归深度限制使其不适合极深图；改迭代版本要保存每个顶点的邻居扫描位置，不能把“进栈”一律当成“完成”。无向图不能直接套此规则：父边反向会被误判，需单独处理父边及平行边语义。

English: Time is O(V+E). State and recursion require O(V), while the copied adjacency list uses O(V+E). Python recursion limits exclude very deep graphs. An iterative version must preserve neighbor-scan positions, not treat pushing as finishing. Undirected graphs need separate parent-edge and parallel-edge handling; blindly applying this rule misclassifies the reverse parent edge.

## 练习与答案 / Exercises and answers

1. 只用 `visited`，一遇到已访问的邻居就报环，第一组数据会怎样？*What if any visited neighbor triggers a cycle?*
2. 只从 0 出发，能找到 `[[], [1]]` 中的环吗？*Can a single search from 0 find this cycle?*
3. 把 `state[u] = 2` 移到扫描邻居之前，哪张小图能暴露错误？*Which tiny graph detects premature completion?*
4. 自己构造一张图，既有已完成的邻居，又有活动的邻居。写出扫描顺序和闭合环路的那条边。*Trace one finished neighbor and one active neighbor.*

<details>
<summary>检查状态转换 / Check the transitions</summary>

1. 在 `0 → 2` 处误报。2 已完成。*The edge to finished vertex 2 is a false alarm.*
2. 不能。0 孤立，外层循环必须再从 1 开始。*Vertex 1 needs a separate search.*
3. 单点自环 `[[0]]` 就够了。提前标记完成会把自环跳过。*A self-loop is enough.*
4. 例如 `[[1, 2], [], [1, 0]]`。先完成 1，再从 0 深入 2。检查 `2 → 1` 时 1 已完成，检查 `2 → 0` 时 0 仍活动，闭合 `0 → 2 → 0`。若只删掉最后的 `2 → 0`，应返回 `False`。*The edge 2 → 1 is harmless, while 2 → 0 closes a cycle.*

</details>

<details>
<summary>编写依据与参考范围</summary>

实际读取《Algorithms — Jeff Erickson.pdf》6.1–6.2，PDF248–249／书页230–231，涵盖活动祖先性质和状态判环算法；仅书单21这些正文的局部覆盖。文中整数顶点Python实现和例子为独立改写。

Erickson sections 6.1–6.2, physical PDF pages 248–249 / printed 230–231, were read for active ancestors and state-based cycle detection. Coverage for book 21 is limited to those passages. The integer-vertex implementation and examples below are original adaptations.

</details>

**返回 COMP9024**　[2026 T2 第 04 周](../../COMP9024.md#2026-t2-第-04-周) · [2025 T2 第 04 周](../../COMP9024.md#2025-t2-第-04-周)

<!-- reading-path -->

---

[M02 · 第 9/12 讲](../../知识体系补全/30模块核心路线.md#m02)　·　[上一讲 · 广度优先搜索与最短边数](广度优先搜索与最短边数.md)　·　[下一讲 · 非负权最短路径与可核对路径见证](非负权最短路径与可核对路径见证.md)

<!-- /reading-path -->
