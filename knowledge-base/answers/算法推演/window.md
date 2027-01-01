# 最短阅读区间 · 独立题参考解

[回到滑动窗口独立题](../../知识体系补全/算法推演/window.md#practice)

目标为 7 时，`[2, 5, 2, 5]` 有三段并列的长度 2。按右端从小到大扫描，相同长度的候选也就按左端从小到大出现。因此只在**严格变短**时替换，最先找到的 `(0, 2)` 会保留下来。把判断换成 `<=` 就会错误地保留 `(2, 4)`。

第二个例子 `[1, 1, 7]` 在加入最后一项后可以连续缩两次，最后只取下标 2。右端不包含在返回范围内，所以结果为 `(2, 3)`。

```python
def shortest_span(a, target):
    left = total = 0
    answer = None
    for right, value in enumerate(a):
        total += value
        while total >= target:
            stop = right + 1
            if answer is None or stop - left < answer[1] - answer[0]:
                answer = (left, stop)
            total -= a[left]
            left += 1
    return answer


assert shortest_span([2, 5, 2, 5], 7) == (0, 2)
assert shortest_span([1, 1, 7], 7) == (2, 3)
assert shortest_span([], 7) is None
assert shortest_span([1, 5], 7) is None
print(shortest_span([2, 3, 1, 2, 4, 3], 7))
```

输出为 `(4, 6)`。程序只存两个边界，不复制窗口，时间 O(n)，额外空间 O(1)。

**再测一次**　明天把目标改成 6，先在 `[6, 6, 6]` 上写下预期，检查改成严格大于目标会漏掉什么。
