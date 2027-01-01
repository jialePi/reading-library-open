# AIMA：统一代价搜索的停止条件 / Uniform-cost search termination

**先画两条路。** `S → G` 直达花 10，`S → A → G` 两段各花 1。你已经看见终点，为什么还要保留去 A 的路线？

先在纸上追踪队列。遮住表格最后一列，逐行判断能否停止，再做前三道自测。**能说清队列里为何同时有两个 G、哪一个有效，就可以先停。** 英文段落与中文对应，想练术语时再对读。

接着用“为何能确定距离”里的证明找出非负边权用在哪一步，试试把一条边换成负数。最后一节换成仓库格子图，要自己决定“到过同一个地方”是否意味着“回到了同一个状态”。

## 核心知识 / Core ideas

统一代价搜索（uniform-cost search，UCS）从给定起点出发，寻找通向目标的最低代价路线。本节限于有限图，每条边的代价非负。

每次在尚待处理的路线中挑累计代价最小的一条。**发现**目标，表示已有一条路线能走到它。**有效出队**表示取出的代价仍是这个点目前的最好记录。目标以队列中最小的有效代价出队时才能停。后面会证明，非负边权保证更贵的前半段不会靠接下来的路段把代价降回来。

English: Expand the candidate with the smallest known path cost, not the earliest discovered. A discovered goal may still have a cheaper route. Stop when the goal is removed with the smallest valid queue cost. Nonnegative edges prevent a more expensive unexpanded prefix from becoming cheaper later.

## 具体例子 / Example

在纸上并排写两栏。优先队列用 `(代价, 到达点)` 表示一条候选路线，同一点可以有多项。`best` 表只记目前到每个点最便宜的代价。若新路线更便宜，就更新表，再把新项加入队列。旧项可以留到出队时再跳过。

下表为方便查看，把队列中的候选按优先级排列。程序使用的堆只保证最小项在顶端。

|刚处理完的点|队列中的候选（代价，点）|`best[G]`|能停吗？|
|---|---|---|---|
|还没开始|`(0, S)`|未知|不能|
|S|`(1, A), (10, G)`|10|不能，还有更便宜的前缀|
|A|`(2, G), (10, G)`|2|下一次取最小有效项|
|G，代价为 2|`(10, G)`|2|能。旧的 10 已经过时|

试着把 A 到 G 的代价改成 12。预测第二次扩展后队列里有几项，再用下方函数验证返回值。

English: S-to-G costs ten, while S-to-A and A-to-G each cost one. The first discovered goal is suboptimal; the route via A costs two. A distance table lets the queue discard stale entries. The example returns cost only, not the path.

```python
import heapq

def ucs(graph, start, goal):
    if any(w < 0 for edges in graph.values() for _, w in edges):
        raise ValueError('negative edge')
    best = {start: 0}
    queue = [(0, start)]
    while queue:
        cost, node = heapq.heappop(queue)
        if cost != best[node]:
            continue
        if node == goal:
            return cost
        for nxt, weight in graph.get(node, []):
            candidate = cost + weight
            if candidate < best.get(nxt, float('inf')):
                best[nxt] = candidate
                heapq.heappush(queue, (candidate, nxt))
    return None

graph = {'S': [('G', 10), ('A', 1)], 'A': [('G', 1)]}
assert ucs(graph, 'S', 'G') == 2
assert ucs(graph, 'S', 'S') == 0
assert ucs(graph, 'G', 'S') is None
print(ucs(graph, 'S', 'G'))
```

原例输出 `2`。改题时可另写 `ucs({**graph, 'A': [('G', 12)]}, 'S', 'G')`，保留原有断言。经 A 的代价为 13，无法改善 10，队列只剩直达的一项。

## 常见误区 / Pitfalls

无权图的广度优先搜索（BFS）一层层增加步数。在带权图上，走得少未必花得少。这个例子里，直达只走一步，费用却是绕道的五倍。

代码会拒绝负边。节点名用可以排序的字符串，同代价时由字符串打破平局。若节点对象不能比较，可在代价和对象之间加入递增的入队序号。

English: Do not reuse unweighted BFS's first-discovery rule for weighted search. Node labels here are sortable strings for heap ties; generic objects need a separate tie-break counter. Negative edges are rejected, so this is not an all-graphs shortest-path solver.

## 三道自测及答案 / Three checks with answers

1. 初次发现 G 能停止吗？ / Can we stop when G is first discovered?
2. 为什么跳过过时条目？ / Why skip stale entries?
3. 不可达时返回什么？ / What represents an unreachable goal?

<details>
<summary>核对停止时刻与返回值 / Check your answers</summary>

1. 不能，本例会返回 10，错过代价为 2 的路线。 / Stopping at discovery returns 10 instead of 2.
2. 已有更便宜的路径。旧代价与记录表不同，无需再扩展。 / Its cost exceeds the best one on record.
3. 返回 `None`。起点就是终点时，零是合法的最小代价。 / Use `None` to distinguish failure from a valid zero cost.

</details>

## Dijkstra关联、目标与来源 / Dijkstra connection, goal and source

本次复用为试点21的最短路主笔记，不新增AIMA书目。前置：优先队列、路径长度、松弛。目标：解释非负权为何允许最小有效条目出队时确定距离。实际读《Algorithms — Jeff Erickson.pdf》8.6，PDF302–304／书页284–286，涉及优先队列、松弛与非负权条件；仅这部分为21的正文覆盖。AIMA仍未下载，不是原书摘要。

English: This note is reused for pilot 21 without adding AIMA to the run. Prerequisites: priority queues, path lengths and relaxation. Explain why a minimum valid extraction finalizes a distance under nonnegative weights. Erickson section 8.6, physical pages 302–304 / printed 284–286, was read for priority queues, relaxation and nonnegative weights; only these passages count as body coverage for 21. AIMA remains unavailable and is not summarized.

教材图 8.11 允许改善后重新插入顶点，并讨论无负环的情况。本页额外采用了“目标出队立即停止”的规则，所以仍限定**非负整数边权**。图必须有限，节点是可比较的字符串。邻接序列要能重复遍历，搜索期间图保持不变。实数中的 NaN 不在这里的输入范围内。

English: Textbook Figure 8.11 allows reinsertion after improvement and discusses graphs without negative cycles. That does not justify negative edges for this note's immediate goal-extraction termination. Scope here is finite graphs, nonnegative integer weights, sortable string vertices and reiterable adjacency sequences unchanged during search. NaN is outside the contract.

## 为何能确定距离 / Why extraction finalizes distance

先辨清 `best[u]` 能说明多少。它来自一条实际走得通的路径，因此可能比最短距离大，却不可能比最短距离小。要证明的就是**第一次有效出队时，差距已经消失**。

把已按最短距离出队的点叫作“已确定”。起点的代价为 0，任何非负边都无法让它更小。现在假定先前出队的点都已确定，队列刚刚以代价 `C` 取出下一个有效点 `u`。

1. **假设有条更短的路线。** 设它从起点走到 `u`，总代价为 `L < C`。沿这条路线找到第一个在本次出队前尚未确定的点 `y`，它前面的点 `x` 已经确定。`y` 也可能就是 `u`。
2. **回到处理 `x` 的时刻。** 程序尝试过 `x → y`。当时到 `x` 的代价已经最优，接上这条边，代价不会超过假想路线从起点到 `y` 的那一段。`best[y]` 只会进一步减小。
3. **在队列中找矛盾。** 剩下的路段都非负，所以从起点到 `y` 那一段的代价至多是 `L`。每次改善都会入队，`y` 又尚未确定，因此出队前队列中仍有一个有效候选，代价至多为 `L`。它比 `C` 小，`u` 怎会以 `C` 先出队？

这就排除了更短路线。逐次应用这个论证，也就证明了目标第一次有效出队时可以停止。

English: Every finite best value represents an actual path, so it cannot underestimate the shortest distance. Suppose extracted u has a shorter path. Let y be the first unfinalized vertex on that path, with finalized predecessor x; extracting the source is the base case. Relaxing x→y made best[y] no greater than that path's prefix cost. Nonnegative edges make the prefix no more expensive than the whole shorter path, so a smaller valid candidate than u should exist, a contradiction. This proves correctness inductively.

把 `best[u] + w` 与 `best[v]` 比较，尝试用边 `u → v` 改善记录，这一步叫**松弛**（relaxation）。只有严格变小才入队。因此即使沿零代价的环绕回原点，也不会反复加入相同代价。

设有 `V` 个顶点和 `E` 条边。每个点至多有效扩展一次，每条边至多促成一次新入队。加上起点，堆中最多积累 `E + 1` 项。预先检查负边还要扫完整张图，即使起点就是终点也一样。按整数运算成本固定计算，总时间为 `O(V + E + (E + 1) log(E + 2))`，额外空间为 `O(V + E)`。大整数的运算成本还取决于位数。

English: Relaxation compares best[u]+w against best[v] and inserts only strict improvements; zero-cost cycles do not repeatedly enqueue equal distances. A lazy heap can hold O(E+1) entries, giving O(V+E+(E+1)log(E+2)) time and O(V+E) extra space under unit-cost arithmetic. The initial negative-edge check scans all adjacency edges even if source equals goal. Big-integer costs also depend on bit length.

## 反例练习 / Counterexample exercise

假设去掉负权检查，只有三条边，`S → G` 花 2，`S → A` 花 5，`A → G` 花 −4。目标出队就停会返回多少？最短路线的代价是多少？

English: If negative-edge rejection is removed, what does early termination return for S→G=2, S→A=5, A→G=-4, and what is correct?

<details>
<summary>先找出证明中失效的不等式 / Check the failed step</summary>

先出队的是代价 2 的 G。经 A 却只花 `5 − 4 = 1`。证明第 3 步在这里失效，因为走到 A 时已花 5，走完整条路线反倒只花 1。保留原程序的负边检查，纸上推演就能看出问题。

English: It returns 2, but the shortest cost is 1. The prefix 5 drops to 1 through a negative edge, breaking the proof. The current code must reject this input; do not silently remove its guard to run the counterexample.

</details>

## 从状态规格到 A* 行动方案（AI-KEY-ASTAR，2026-10-24）

前面的程序拿到一张图，返回一个数。现在只有仓库地图，还要交出能照着走的动作。先写清状态、动作、转移、代价和目标。再想象暂时移掉障碍，估计从每个状态走到目标至少要花多少，最后拿 UCS 独立核对。

若不熟悉怎样用前驱找回路线，先看[非负权路线的路径见证](../数据结构与算法基础/非负权最短路径与可核对路径见证.md)。下面的格子、门和钥匙是本库独立设计的教学题。

### 先写问题，而不是先选算法

仓库是一张静态矩形格子图。`S` 是起点，`G` 是交付点，`K` 是钥匙，`D` 是门，`#` 是墙，`.` 是普通地面。每步只能向上、下、左、右走一格。走**入**标有 `2` 的格子花 2 单位，进入其他可走格子花 1 单位。

进入 `K` 自动拾起钥匙，此后钥匙不会丢失。没有钥匙不能进入 `D`。必须**持钥到达 G** 才算完成。整张图已知，每个动作的结果确定。若门会临时关闭或钥匙会丢失，就得重新设计模型。

在同一个起点，第一次来还不能过门，取钥返回后可以。仅按 `(行, 列)` 去重，可能会剪掉唯一的解。因此用 `(行, 列, 是否持钥)` 表示状态，初态在 `S` 且未持钥。

`g(s)` 是到达状态 `s` 的当前最低已知代价。程序按上、下、左、右的顺序尝试动作，优先级相同时先入先出。返回方案要列出动作、每步状态和总代价，方便逐步检查能否通过门和完成交付。

### 两个可证的剩余代价下界

想象没有墙，可以任意上下左右走。两格之间最少要走的步数等于**行差的绝对值加列差的绝对值**，称为曼哈顿距离，记作 `d₁(a,b)`。每步至少花 1 单位，所以这个步数也是代价的下界。

|估计|已持钥|未持钥|
|---|---|---|
|只看位置 `h_pos`|当前位置到 G 的曼哈顿距离|仍按当前位置直达 G 算|
|考虑取钥 `h_key`|与上行相同|当前位置到 K 的曼哈顿距离，再加 K 到 G 的曼哈顿距离|

未持钥时，任何合法完成路线都得先到 K 再去 G。忽略障碍、把每步代价都降到 1，只可能让估计变小或不变。因此两种估计都不会高估，也叫**可采纳**。经 K 的两段距离加起来至少等于直达距离，这就是三角不等式。故 `h_key ≥ h_pos`，但仅凭这个大小关系无法保证每次都更快。

**一致性要逐步看。** 从 `u` 走到相邻的 `v`，花费 `c`。要检查 `h(u) ≤ c + h(v)`，等价于问“这一步让估计减少的量，是否不超过实际付出的代价”。

- 只看位置时，走一步到 G 的距离至多减少 1，且 `c ≥ 1`。
- 考虑取钥时，只要持钥状态不变，朝 K 或 G 移动也至多减少 1。
- 恰好拾起钥匙这步最容易漏掉。移动前的估计是 `1 + d₁(K,G)`，移动后是 `d₁(K,G)`，正好少 1。

门只会删除非法移动。目标状态的估计为 0。若全程令 `h = 0`，一致性仍成立，A 星就退回 UCS。若允许零成本传送、远距离跳跃、遗失钥匙或无钥交付，须重新检查下界与一致性。

### 为什么相同状态可以只扩展一次

优先队列按 `f = g + h` 取最小有效候选。发现更便宜的前缀就更新 `best_g` 并重新入队。旧堆条目弹出时跳过。本实现用不可变节点保存前驱和动作，避免后来改写父指针时改变已有方案。

对这两个**一致**的启发函数，可以用反证法判断首次有效出队的时间。

1. 将候选前缀从 u 延长一条边至 v。由一致性，`g(u) + c(u,v) + h(v) ≥ g(u) + h(u)`。同一路径上，`f` 不会下降。
2. 假设某状态第一次有效出队时的 `g` 尚未最优。取一条更便宜的到达路径，找到其上第一个尚未出队的前缀。此前各点已按最优代价扩展，所以队列里有代价不高于这个前缀的候选。
3. 由第 1 步，该候选的 `f` 不高于更便宜的整条到达路径的 `f`。终点是同一状态，`h` 相同，较小的 `g` 使后者**严格小于**刚出队的 `f`。这与刚才取出了最小值矛盾。

于是首次有效出队时 `g` 已最优，目标状态也不例外。如果只知道启发函数可采纳，第 1 步未必成立，不能据此把已展开状态永久关闭。程序允许更低 `g` 重新入队。本节只验证给定的一致启发式。

### 完整例题：必须带钥返回同一位置

```text
S.D.G
.###.
.K..#
.....
.....
```

第一行是第 0 行，左上角是 `S = (0,0)`。钥匙在 `(2,1)`，门在 `(0,2)`，目标在 `(0,4)`。地图上的 `D` 表示门，动作里的 `D` 表示下移。先用纸遮住下表最后两行，试着从钥匙直接向右找路。

|动作段|到达状态|累计代价 `g`|还需至少花多少，按 `h_key` 估计|
|---|---|---:|---:|
|出发|`(0,0,无钥)`|0|`3 + 5 = 8`|
|`D D R`|`(2,1,有钥)`|3|5|
|`L U U`|`(0,0,有钥)`|6|4|
|`R R R R`|`(0,4,有钥)`|10|0|

从钥匙看，右侧的 `(2,4)` 和上方一排墙挡住去路。只能退到左边，经 S 再穿门。取钥至少走 3 步，回到 S 至少 3 步，再到 G 至少 4 步。表中方案正好达到 10 步，每步花 1。起点的估计少算 2，正是忽略障碍后省去的绕行。若只记坐标，第三行会因为“已经来过 S”被剪掉。

在仓库根目录运行[完整程序](../../examples/key_grid_astar.py)，命令是 `python3 knowledge-base/examples/key_grid_astar.py`。UCS、只看位置的 A 星、考虑取钥的 A 星都返回表中路线，代价都是 10。按这里的邻接顺序和平局规则，有效展开数依次为 36、25、20。

程序还逐一核对了这张图上 41 个形式上可站立的状态和 104 条合法转移，检查 `h(u) ≤ c + h(v)`。三种搜索这次都没有重新展开已经扩展过的状态。换张图或换个平局顺序，展开数可能改变。估计本身也花时间，候选还要占内存。不能用这次少展开 16 个状态的结果推断一般复杂度。完整机读结果见固定输出（本机旧档）。

### 常见误区和附解答练习

1. 为什么不能只用格子坐标表示状态？
2. 在起点，`h_pos` 与 `h_key` 各是多少？
3. 从 `(2,1,有钥)` 花 1 单位移动到 `(2,0,有钥)`，`h_key` 如何变化？
4. 有人认为 `h = 2 × d₁(位置,G)` 比原先估得更大，照样能保证最优。你能找一格反驳他吗？
5. 到了 G 却没有钥匙，应停止吗？
6. 用 `h_key` 时本例展开 20 次，能否保证每张带钥匙的格子图都比 UCS 少展开 16 次或更快？

<details>
<summary>逐项核对状态、下界和展开数</summary>

1. 在 `(0,0)` 先后经过两次，拿钥匙前后过门的资格不同。合并这两个状态可能丢掉唯一可行路线。
2. `h_pos = 4`，`h_key = 3 + 5 = 8`。两者都小于实际最短代价 10。
3. 到 G 的曼哈顿距离从 5 变成 6。`5 ≤ 1 + 6`，满足一致性。离目标远一步并不违反 A 星的要求。
4. 在 `(0,3)` 已持钥时，向右走一步只需花 1 就能完成。新估计为 2，已经高估。还须核对目标与每类合法转移。
5. 继续搜索。目标还要求持钥，到达 G 时有钥和无钥是两个不同状态。
6. 不能。平局次序、图形、状态数、启发式计算开销都可能改变结果。

</details>

**综合验收任务。** 不看固定输出，把钥匙移到 `(4,4)`，原位置恢复普通地面。再把 `(3,2)` 改成代价 2 的地面。

1. 写出新图、状态、动作和目标。列出起点、钥匙、门和目标的 `h_pos` 与 `h_key`，核对目标为 0 及每类转移的一致性。
2. 先用零启发式求基线，再用钥匙启发式找完整路线。逐步核对动作、状态、代价和过门资格，找出哪些位置曾以两种持钥状态到达。
3. 让钥匙在过门时耗尽。指出原来的状态表示和证明中哪一步需要修改，给出反例。

核对时要有状态序列和总代价，能与独立基线对上，也能说明结论的适用条件。只跑现成示例不能检验这次迁移。若判断不可达，列出已搜完的可达状态和阻断路线的障碍。

<details>
<summary>完成新图后核对一条最优路线</summary>

新图为 `("S.D.G", ".###.", "....#", "..2..", "....K")`。下表两列分别只考虑位置和考虑必经钥匙。

|状态|`h_pos`|`h_key`|
|---|---:|---:|
|起点，无钥|4|8 + 4 = 12|
|拾起钥匙后|4|4|
|门上，有钥|2|2|
|终点，有钥|0|0|

一条可行序列为 `DDDD RRRR ULULLL UU RRRR`，空格只用于分段。走到钥匙至少要 8 步。右侧通往 G 的通道在 `(2,4)` 被墙封住，取钥后须走回 S 再过门，至少还要 `8 + 4` 步。上述序列没有进入代价为 2 的地面，总成本 20，刚好达到这个分段下界。两种算法无需返回完全相同的路线。

核对上面这条路线时，可把取钥前后经过的坐标分别列出。到钥匙前沿第 0 列向下，再沿第 4 行向右。取钥后从 `(4,4)` 经 `(3,4)`、`(3,3)`、`(2,3)`，沿第 2 行向左到 `(2,0)`，再经 `(1,0)` 回到 `(0,0)`，最后沿第 0 行到 G。因此只有 `(2,0)`、`(1,0)`、`(0,0)` 分别以两种持钥状态出现。另一条等价路线的重复坐标可以不同。

若过门会消耗钥匙，先问门是否持续打开、钥匙能否再次拾取、交付时是否仍需持钥。过门后状态更新规则改变，旧证明遗漏了“有钥变无钥”的边。若钥匙只能拾一次，状态还要区分“尚未拾取”和“已消耗”。若交付时仍须持钥且该门必经，这张图就无法按原目标交付。

</details>

从仓库根目录运行[独立检查](../../tools/check_key_grid_astar.py)，命令是 `python3 knowledge-base/tools/check_key_grid_astar.py`。检查范围包括固定例和 700 张带钥匙、门或代价 2 地面的有限格图。程序用独立的 Bellman–Ford 边扫描方法求出基准，与三种搜索的结果比较。它还逐步重放动作，核对钥匙和总代价，并检查能否拒绝非法格图。

这批交叉验证和固定图上 104 条边的一致性检查，只覆盖给定范围。动态或随机环境、无限状态空间和学习者自行设计的新图仍要另行验证。

**来源边界。**AIMA第4版作者[目录](https://aima.cs.berkeley.edu/)确认搜索相关章节范围，但本地未取得第4版正文；作者站点`/4th-ed/pdfs/newchap03.pdf`这类可见文件显示2002年日期和旧版章节页码，不据URL路径把它算作第4版。实际核读的互补正文是UC Berkeley CS188公开教材[§1.2状态与搜索问题](https://inst.eecs.berkeley.edu/~cs188/textbook/search/state.html)、[§1.4启发式与A*](https://inst.eecs.berkeley.edu/~cs188/textbook/search/informed.html)及[Fall 2022 Note 2一致性证明](https://inst.eecs.berkeley.edu/~cs188/fa22/assets/notes/cs188-fa22-note02.pdf)。它们支持概念与条件，不提供本库格图或20次展开的数字。原UCS段落所核Erickson §8.6仍只支持优先队列松弛的对应部分；本格图、两种启发式的应用证明、程序和结果均由本库设计与计算。

<details>
<summary>编写依据与参考范围</summary>

Artificial Intelligence: A Modern Approach 第4版未下载；这是根据AI搜索主题独立编写的学习单，不是原书摘要。**上半篇UCS**限定有限图、非负边权和一个起点终点；下半篇另补有限状态的启发式搜索，不覆盖无限状态空间。

English: The fourth edition is unavailable. This independent AI-search note is not a book summary. The UCS section assumes a finite graph with nonnegative edge costs and one start and goal; the added section treats a finite heuristic-search problem, not an infinite state space.

</details>

<!-- reading-path -->

---

[M10 · 第 1/12 讲](../../知识体系补全/30模块核心路线.md#m10)　·　[下一讲 · A 星的出队停止与节点重开](../人工智能/A星的出队停止与节点重开.md)

<!-- /reading-path -->
