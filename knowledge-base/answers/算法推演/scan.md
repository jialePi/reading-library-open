# 刷新纪录的日子 · 参考解

[返回独立题](../../知识体系补全/算法推演/scan.md#practice)

```python
def record_days(pages):
    days = []
    for i, value in enumerate(pages):
        if not days or value > pages[days[-1]]:
            days.append(i)
    return days

assert record_days([]) == []
assert record_days([0, 0, 3, 1, 6, 6]) == [0, 2, 4]
assert record_days([4, 3, 2]) == [0]
assert record_days([0, 0]) == [0]
```

最后一次刷新的位置就是已处理部分最早的最大值位置。列表为空时，短路求值会跳过访问最后一项。初始纪录若设成 0，第一天也读了 0 页就会漏掉它。除返回值外只用 O(1) 空间。
