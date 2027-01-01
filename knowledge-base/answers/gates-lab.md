# 三关合练详解 · 本地能走通，提交的路线怎么错了

[回到题面](../知识体系补全/三关合练.md) · [完整示例](../examples/gates_lab.py) · [本地检查器](../tools/check_gates_lab.py)

只展开已经试过的一关。先比较最早分歧的那一行，再对照代码。三段 Python 可以依次保存到同一个文件中。

<a id="g1"></a>
<details>
<summary>G1 · 最后一行能否撤掉前面的通道</summary>

**把 A 的变化单列出来。** 其余起点的变化不会改动这一行。

|读到物理行|A 的列表|最后一次影响|
|---|---|---|
|3|`["D", "F"]`|直达 F 已经打开|
|6|`["B", "D", "F"]`|加 B，按字母排在 D 前|
|10|`["B", "D", "F"]`|D 已经存在，重复打开没有效果|
|11|`["B", "D"]`|关闭 F|

最终六行如下。

```text
A    B D
B    E
C    A F
D    C
E    F
F    空列表
```

若用列表直接追加，第 10 行会让 D 在 A 的出站列表中出现两次。只检查 A 能不能到 D，发现不了这个错误。再查列表里 D 的出现次数是否恰好为一。C 到 A 在第 9 行打开，并不会因此让 A 可以到 C。

两个坏末行都要抛出 `ValueError("line 11")`。多一个制表符会得到四列，最后一列是空字符串。第二个坏末行恰好三列，但 `"BC" in "ABCDEF"` 为真，因为字符串上的 `in` 也可以找一段连续文字。空字符串同样会通过这个判断。字典上的 `in` 只匹配完整键，因此可以直接查六个站的字典。

**参考实现**

```python
def read_map(path):
    outgoing = {station: set() for station in "ABCDEF"}
    with path.open(encoding="utf-8") as source:
        if source.readline().removesuffix("\n") != "src\tdst\tstate":
            raise ValueError("line 1")
        for line, raw in enumerate(source, 2):
            fields = raw.removesuffix("\n").split("\t")
            if len(fields) != 3:
                raise ValueError(f"line {line}")
            start, end, state = [field.strip(" ") for field in fields]
            if start not in outgoing or end not in outgoing:
                raise ValueError(f"line {line}")
            if state == "open":
                outgoing[start].add(end)
            elif state == "closed":
                outgoing[start].discard(end)
            else:
                raise ValueError(f"line {line}")
    return {station: sorted(neighbors) for station, neighbors in outgoing.items()}
```

第一行由 `readline()` 单独读取。空文件会读到空字符串，表头检查失败。文件只有表头时，循环一次也不进，末尾仍能返回六张彼此独立的空列表。文本模式会将 CRLF 读为 `\n`，末行没有换行时 `removesuffix` 也能保留全部字段。`enumerate(source, 2)` 从 2 开始给数据行编号。

**逐步证明。** 读完前若干条合法记录后，对任意一对场馆，终点在起点集合中，当且仅当这一方向最近一次记录为 `open`。没有记录时集合里没有它。下一条合法记录只加或删指定方向，其他方向的条件原封不动。到文件末尾，这个判断便涵盖整份地图。任一坏行会在返回之前抛错。

过关要能保留重复打开后的唯一记录、解释相反方向独立、识破两类坏末行。若只给出正确的最终字典，补上第 10 行和一份错误输入的实测。

[返回 G1](../知识体系补全/三关合练.md#g1)

</details>

<a id="g2"></a>
<details>
<summary>G2 · 地图和报告可以来自不同位置吗</summary>

甲图要从最近提交取，`ACF` 报告要从工作区取。返回 `{"map.tsv": "UNSTAGE", "route.txt": "ADD"}`。纸上用“图名 / 报告”写成一格，下表报告均保留末尾换行。

|步骤|HEAD|暂存区|工作区|
|---|---|---|---|
|开始|甲 / ABF|乙 / NONE|丙 / ACF|
|地图撤出暂存改动|甲 / ABF|甲 / NONE|丙 / ACF|
|把工作区报告暂存|甲 / ABF|甲 / ACF|丙 / ACF|
|普通提交|甲 / ACF|甲 / ACF|丙 / ACF|

第一步只更新暂存区地图，对应 `git restore --staged -- map.tsv`。第二步只更新暂存区报告，对应 `git add -- route.txt`。中途那一行不能提交，两份文件还没配齐。

核对一次具体通道。甲图允许 A 到 C 再到 F。丙图已经关闭 C 到 F，另开了 A 到 B、B 到 F。若把整个工作区一同暂存，`ACF` 在丙图上走不通。按正确计划提交后，工作区仍是这对不相符的文件。这也是一次“提交正确、磁盘内容仍有待处理”的观察。

只改目标报告为 `"ACF"`，要返回 `None`。`"ACF\n"` 末尾多一个字符，三处都没有目标原文。如果先恢复暂存区的地图，再找报告，失败后便会停在第二行那个不配套的状态。

**参考实现**

```python
def stage_plan(head, index, work, wanted):
    plan = {}
    for name in ("map.tsv", "route.txt"):
        if wanted[name] == index[name]:
            plan[name] = "KEEP"
        elif wanted[name] == head[name]:
            plan[name] = "UNSTAGE"
        elif wanted[name] == work[name]:
            plan[name] = "ADD"
        else:
            return None
    return plan
```

局部字典只记录计划。第二个文件失败时，前一个动作随未返回的计划一起丢弃，暂存区尚未被改写。这里先做比较可以避免因**目标缺失**留下部分操作。实际执行多个 Git 命令时，若遇到磁盘故障或别人同时修改仓库，仍要重新检查三份状态。

一组能区分优先级的输入如下。目标地图为甲，HEAD 和磁盘也是甲，暂存区为乙。报告三处都为 `"ABF\n"`，目标也相同。计划是地图 `UNSTAGE`、报告 `KEEP`。若输出 `ADD`，最终地图也能对上，却不满足题设的选择次序。只比较提交后的内容发现不了这一处差异。

过关要有三份快照的逐步表、一次因换行导致整批停止的例子，以及一份能区分动作顺序的输入。本关只给定批准文本，下一关再检查批准的路线如何从地图推得。

[返回 G2](../知识体系补全/三关合练.md#g2)

</details>

<a id="g3"></a>
<details>
<summary>G3 · 两条路一样短，怎样把其中一条写出来</summary>

**从 A 找 F。** 表中按队首先出、队尾后进。发现一个站就记前一站，遇到旧站保持原记录。

|取出|新记录|队列|
|---|---|---|
|初始|A 的前一站为空|A|
|A|B 从 A 来，D 从 A 来|B、D|
|B|E 从 B 来|D、E|
|D|C 从 D 来|E、C|
|E|F 从 E 来|C、F|
|C|A、F 均已发现|F|
|F|到达|空|

从 F 反查得到 `F E B A`，倒序返回 `["A", "B", "E", "F"]`。另一条最短路 `A D C F` 同为 3 步。只看最后一步会偏好 C，整条路线第一次分叉却发生在 B 与 D 之间，因此应选经过 B 的路线。F 没有出站通道，F 到 A 返回 `[]`。C 到 C 不必移动，返回 `["C"]`。

**把整个队列排序会错在哪里？** 只开放 `A → B`、`A → E`、`B → C`、`C → F`、`E → F`。处理完 B 时，队列本应是 E、C。E 只走了 1 步，C 已走了 2 步。全局按字母排让 C 抢到前面，先写下 F 从 C 来，再从 E 到 F 时就无法改正。错误路线 `A B C F` 走 3 步，`A E F` 只要 2 步。

**为什么只排序邻居够用？**

1. 队首总在处理尚未处理的最浅一层。新发现的站只会多走一步并排到队尾，不会越过旧层。因此更短路线的前一站一定有机会先被处理。
2. 第 0 层只有起点。假设同一层已按到达它们的完整路线排好顺序。来自同一个起点的几个新选择按末字母排。来自这一层不同站点的选择，第一次字母差别已经在上一层的路线中出现，追加一个字母不会颠倒先后。于是下一层的候选路线也按整条路线排好。
3. 重复遇到同一站时，先前那条路要么更短，要么同长且字母顺序更靠前。从这里起可走的后缀相同，保留先到的路线就够了。丢掉重复项不改变其他项的先后。每站至多入队一次，遇到回路也会停。

**参考实现**

```python
from collections import deque


def shortest(graph, start, finish):
    parent = {start: None}
    queue = deque([start])
    while queue:
        here = queue.popleft()
        if here == finish:
            break
        for there in sorted(graph[here]):
            if there not in parent:
                parent[there] = here
                queue.append(there)

    if finish not in parent:
        return []
    path = []
    station = finish
    while station is not None:
        path.append(station)
        station = parent[station]
    return path[::-1]
```

`sorted` 生成新列表，调用方原来的邻居顺序不会被改掉。`deque` 是双端队列，`popleft()` 取最左边的站，`append` 把新站接到最右边。`parent` 同时承担“是否已经发现”和“从哪儿来”两个任务。若图更大，除扫描站和通道，还要计入各行排序的成本。若每条通道花费的时间不同，最少步数不保证最省时间。

### 联合排错的复盘

|位置|按本处地图重算|已有报告|判断|
|---|---|---|---|
|HEAD|AF|AF|正确|
|暂存区|AF|ABEF|仍有直达，现有报告多走两步|
|工作区|ABEF|ADCF|同为三步，现有报告未按整条路线择优|

第 10 行重复开 A 到 D，地图的实际连通关系与第 9 行结束时一样。直达要到第 11 行才关闭。现在直接提交就会把暂存区那对文件交出去，读者得到的正是开头描述的矛盾。此时只改 BFS 不会改变已经暂存的地图。

工作区的第 11 行通过校验后，用它生成 `"ABEF\n"`。暂存区已保存这份报告，工作区报告却不合格。计划为 `{"map.tsv": "ADD", "route.txt": "KEEP"}`。提交后 HEAD 与暂存区都保存 11 行地图和 `ABEF`。工作区仍是 11 行地图和 `ADCF`，草稿未丢。

若第 11 行多一个制表符，`read_map` 先抛出 `ValueError("line 11")`，不要进入计算路线、制定计划或更新暂存区的步骤。核对失败前后的 `git show :map.tsv` 和 `git show :route.txt`，两份都要逐字相同。只看 HEAD 不够，未提交的暂存改动不会改变 HEAD。

**两份可复现的错例**

- 日志只留表头、`A F open`、`A F closed` 三行，字段用制表符分隔。正确结果没有通路，忽略关闭会得到 `AF`。图中只有一个可能的方向，邻居顺序无法干扰这个实验。
- 只有四条边，A 的邻居按 D、B 给出，D 和 B 都指向 F。按输入顺序扫描会先选 `ADF`，按约定应得 `ABF`。直接把图交给 `shortest`，绕开会自动排序的读文件函数，才能稳定复现这个问题。

自评要能把故障定位到具体位置，说明哪一步只影响哪一份文件，给出区分错误实现的独立输入。检查器会验算有限样例并在临时仓库提交，不能代替队列顺序的证明，也不会为你判断所有实际 Git 故障。

[返回 G3 与联合排错](../知识体系补全/三关合练.md#g3)

</details>
