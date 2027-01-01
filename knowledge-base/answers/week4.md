# 第 4 周参考答案

[回到第 4 周](../零基础前四周学习路线.md#第-4-周边界容器选择与测试) · [复测记录](../知识体系补全/路线学习记录模板.md#后续三周复测)

先保存自己的作答。`count_closed` 是[区间计数变式](../topics/数据结构与算法基础/二分边界与重复元素.md#独立题)的选做答案。以下代码可另存为 `reference4.py`，在根目录运行 `python3 knowledge-base/tools/check_practice.py 4 reference4.py`。

## 独立任务

```python
from collections import deque


def boundary(a, x, strict):
    # strict 为真时找第一个 > x 的位置，否则找第一个 >= x 的位置。
    lo, hi = 0, len(a)
    while lo < hi:
        mid = lo + (hi - lo) // 2
        if a[mid] < x or (strict and a[mid] == x):
            lo = mid + 1
        else:
            hi = mid
    return lo


def equal_range(a, x):
    return boundary(a, x, False), boundary(a, x, True)


def count_closed(a, low, high):
    left = boundary(a, low, False)
    right = boundary(a, high, True)
    return right - left


def batch(initial, arrivals, capacity, quota):
    if capacity < 1 or quota < 0 or len(initial) > capacity:
        raise ValueError("invalid queue parameters")
    waiting = deque(initial)
    served = []
    rejected = []
    for _ in range(min(quota, len(waiting))):
        served.append(waiting.popleft())
    for ticket in arrivals:
        if len(waiting) < capacity:
            waiting.append(ticket)
        else:
            rejected.append(ticket)
    while waiting:
        served.append(waiting.popleft())
    return served, rejected


assert equal_range([], 7) == (0, 0)
assert equal_range([2], 2) == (0, 1)
assert equal_range([1, 2, 2, 2, 5], 5) == (4, 5)
assert equal_range([1, 2, 2, 5], 2) == (1, 3)
assert equal_range([1, 2, 2, 5], 3) == (3, 3)
minutes = [5, 10, 10, 15, 20, 20, 25]
assert count_closed(minutes, 10, 20) == 5
assert count_closed(minutes, 20, 20) == 2
assert count_closed(minutes, 11, 19) == 1
assert count_closed([], 10, 20) == 0
assert batch(["A", "B"], ["C", "D"], 2, 1) == (["A", "B", "C"], ["D"])
assert batch(["A"], ["A"], 1, 0) == (["A"], ["A"])
```

**两次二分。** 第一次把小于目标的项放到左侧，第二次把等于目标的项也放到左侧。每次循环待查区间都缩小，结束时两个下标恰好夹住全部匹配项。不存在时它们重合。假设下标访问与整数比较耗时为常数，比较次数为 O(log(n+1))，额外空间 O(1)。

**先服务，再接收，最后清空。** 等待队列始终按到达顺序保留尚未处理的已接收工单。只从队首取出，只向队尾添加，满时不动队列。相同编号也按不同工单处理。初始 m 张、新来 n 张，总时间 O(m+n)，队列空间受容量限制，输出占 O(m+n)。

**怎样对照？** 小规模下可把 `deque(initial)` 换成 `list(initial)`，把两处 `popleft()` 换成 `pop(0)`，对照结果。再把服务配额改为 0，若有人仍然先服务一张，最后一条断言就能发现错误。把 `quota` 改大也只能提前处理初始工单。

## 二分查找

1. 在 `[1, 2]` 上会错误返回 0。只知道第二项达到目标，第一项还未检查。令 `hi = 1` 保留两种可能。
2. 不会。此时 `[0, n)` 全被证明 `< x`，右侧 `[n, n)` 是空区间，性质自动成立；只是调用方不能去读 `a[n]`。
3. 分别是 `1` 和 `4`。半开区间 `[1, 4)` 恰好囊括了所有等于 `3` 的下标 `{1, 2, 3}`，长度 `4 - 1 = 3` 就是出现次数。

### 区间计数

[回到独立题](../topics/数据结构与算法基础/二分边界与重复元素.md#独立题)　·　[核对相等时的两步更新](../topics/数据结构与算法基础/二分边界与重复元素.md#相等时该往哪边走)

先找第一条**至少**有 `low` 分钟的记录，再找第一条**超过** `high` 分钟的记录。原题在数值上包含两端，得到的下标区间却是左闭右开。右边界若小于 `len(a)`，该处的记录已经超时。若等于 `len(a)`，它落在表尾之后。两种情况都只数到右边界的前一项。

|分钟数范围|左边界|右边界|计入的下标|次数|
|---|---:|---:|---|---:|
|`[10, 20]`|1|6|`[1, 6)`|5|
|`[20, 20]`|4|6|`[4, 6)`|2|
|`[11, 19]`|3|4|`[3, 4)`|1|
|空表查 `[10, 20]`|0|0|`[0, 0)`|0|

改成 `[10, 20)` 后，两条 20 分钟的记录都归下一档。右边界改为第一条**达到** 20 分钟的记录，位置从 6 移到 4，计入 `4 - 1 = 3` 次。若误把闭区间也按这个规则处理，`assert count_closed(minutes, 20, 20) == 2` 会失败，实际得到 0。仅测 `[11, 19]` 抓不到它，因为表里没有 19。

**次日重写。** 闭卷写出两种边界，用纸笔解释为什么最后一个数也能计入。写完再到[复测记录表](../知识体系补全/路线学习记录模板.md#后续三周复测)留下最小反例。

## 工单队列

1. 会先服务 `B`，违反了先到先服务（FIFO）要求。
2. `served = ['C']`，`rejected = ['D']`。初始为空所以第一步不服务；`C` 占满唯一位置，`D` 被拒绝。
3. 不严谨。`list.pop(0)` 确实随规模增长而变慢，但具体快慢倍数的实际比例取决于数据规模、实现细节和机器缓存，不能直接拍脑袋说“慢一百万倍”。
4. 需要先从头顺序查找到 `x`；如果允许重复值，还得先规定清楚“删第一个还是全删”。

## 行为契约

开头的实验中，第二条断言失败。等于容量时已经满员，不能接收新工单。

1. 不能。单元测试通常用内存数据，只有让真实事务执行并注入失败，才能验证持久化回滚。
2. 错误实现可能把重复元素丢掉（或篡改元素），输出依然有序；必须同时校验元素多重集合（重数）保持不变。
3. 真实数据库在无 `ORDER BY` 时不保证返回顺序；如果调用方依赖了 Fake 的偶然顺序，上线后会出问题。
4. 不是。“代码被执行过”不等于“断言覆盖了所有边界条件和分支交错”。
5. 为了让事务和存储边界可替换、好测试，并把“何时提交”的控制权交给完整用例（简单小脚本不必强套此模式）。
