# 两本书的最大配重 · 参考解

[返回独立题](../../知识体系补全/算法推演/pair.md#practice)

```python
def best_load(a, limit):
    left, right, best = 0, len(a) - 1, None
    while left < right:
        total = a[left] + a[right]
        if total > limit:
            right -= 1
        else:
            if best is None or total > best:
                best = total
            left += 1
    return best

assert best_load([1, 4, 5, 8], 10) == 9
assert best_load([], 6) is None
assert best_load([3], 6) is None
assert best_load([3, 3], 6) == 6
assert best_load([4, 5], 6) is None
assert best_load([0, 0], 0) == 0
```

超重时右端不可能与剩余位置配对。可行时，左端已经与当前最重的一本配过，换成其他候选只会更轻或持平，记下结果后就能舍弃左端。每轮淘汰一个位置，时间 O(n)，额外空间 O(1)。
