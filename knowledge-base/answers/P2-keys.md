# P2 小实验参考答案

[返回题面](../知识体系补全/P2-keys.md) · [P2 项目](../知识体系补全/P2.md)

## M05

全称条件的否定是存在 i、j ∈ R，使 g(i) = g(j) 且 s(i) ≠ s(j)。两行必然不同，可按 i < j 报告。关系“同一读者”按标识相等定义，满足自反、对称、传递。每个读者只能对应一个分组，多个读者映到同一分组仍符合条件。

原表按读者没有冲突，按家庭最小冲突是 `(0, 1)`。四行反例中先发现 B 的 `(1, 2)`，后来才看到更小的 `(0, 3)`。只记录每个键的首行就够了。若某个键曾跨组，至少有一行与该首行的分组不同，首行一定能构成这个键下最小见证的左端。扫描时保留所有候选中最小的下标对。在散列操作平均为常数时间的模型下，n 行耗时 O(n)，额外空间随不同键的个数增长。

## M02

原表取 k = 1 得 `[("Z", 3)]`。若再把 Z 的实际分钟更正为 6，普通模式下 Z 的误差是 4，低估模式下它应消失。从原始流中过早删除高估记录会让此前的低估版本错误地留在榜上。

字典对已有键重新赋值时保留原插入位置。基线使用稳定排序，误差相等时保留首次出现顺序。堆版本显式使用键 `(-误差, 首次位置)`，取最小的 k 个，避免让字母顺序参与裁决。排名前先重建最终状态，同一编号只有一个候选。若更正使旧冠军退出，之前排在 k 之外的记录仍在最终表中，可补进榜单。

## 参考程序

可另存为根目录 `keys_reference.py`，运行 `python3 knowledge-base/tools/check_p2_keys.py keys_reference.py`。

```python
from heapq import nsmallest


def witness(rows, *, household=False):
    first = {}
    best = None
    for j, (reader, family, split) in enumerate(rows):
        key = family if household else reader
        i, original = first.setdefault(key, (j, split))
        if split != original and (best is None or (i, j) < best):
            best = (i, j)
    return best


def baseline(updates, k, *, under_only=False):
    if k < 0:
        raise ValueError("negative k")
    latest = {}
    for record, prediction, actual in updates:
        latest[record] = actual - prediction
    pairs = [(key, abs(delta)) for key, delta in latest.items()
             if not under_only or delta > 0]
    pairs.sort(key=lambda pair: -pair[1])
    return pairs[:k]


def worst(updates, k, *, under_only=False):
    if k < 0:
        raise ValueError("negative k")
    if k == 0:
        return []
    final = {}
    for i, (record, prediction, actual) in enumerate(updates):
        position = final[record][0] if record in final else i
        final[record] = (position, actual - prediction)
    candidates = ((-abs(delta), position, record)
                  for record, (position, delta) in final.items()
                  if not under_only or delta > 0)
    return [(record, -score) for score, _, record in nsmallest(k, candidates)]
```

设 n 次更新涉及 u 个编号，过滤后有 c 个候选，h = min(k, c)。在常规散列模型下，重建耗时 O(n)，存储 O(u)。全排序额外耗时 O(c log(c+1))，存储 O(c)。堆选择与输出额外耗时 O(c log(h+1))，排名阶段额外空间 O(h)，以上按 k ≥ 1 计。不能把整个程序的空间写成 O(k)，更正仍需要按编号保留状态。

复测时换一组相同误差但编号逆序的输入，比较这两种实现，再回到[题面](../知识体系补全/P2-keys.md#m02)解释边界。
