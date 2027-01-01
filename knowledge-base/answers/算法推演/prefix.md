# 区间批量查询 · 参考解

[返回独立题](../../知识体系补全/算法推演/prefix.md#practice)　·　[回到推演讲义](../../知识体系补全/算法推演/prefix.md)

先检验左右边界的顺序，才能安全地下标取值。查询循环里没有切片，也不重复建表。

```python
def batch_sums(a, spans):
    p = [0]
    for x in a:
        p.append(p[-1] + x)
    result = []
    for l, r in spans:
        if not 0 <= l <= r <= len(a):
            raise ValueError("invalid interval")
        result.append(p[r] - p[l])
    return result


print(batch_sums([3, -5, 2, -4], [(1, 4), (2, 2), (0, 4)]))
```

输出 `[-7, 0, -4]`。刻度依次是 0、3、−2、0、−4。若写成 `p[r-1]`，空区间 `[0,0)` 会读到最后一项。用只含 3 的数组复测这一个边界。改动第 0 格后，除 `P[0]` 外的读数都受影响。
