# 只取 k 张卡 · 参考解

[返回独立题](../../知识体系补全/算法推演/backtrack.md#practice)　·　[回到推演讲义](../../知识体系补全/算法推演/backtrack.md)

如果还差两张，手里却只剩一张候选，继续向下也无法凑齐。提前返回只去掉不可能成功的分支。

```python
def choose_k(a, k):
    out, path = [], []
    def visit(start):
        if len(path) == k:
            out.append(path.copy())
            return
        if len(a) - start < k - len(path):
            return
        for i in range(start, len(a)):
            path.append(a[i])
            visit(i + 1)
            path.pop()
    visit(0)
    return out


print(choose_k([1, 2, 3], 2))
```

输出 `[[1, 2], [1, 3], [2, 3]]`。存好第一项后撤销 2，路径回到 `[1]`，再选 3。k 为 0 时根调用立刻保存空列表，因此结果是 `[[]]`。把第一项改掉，再核对其余两项，便能检测共享引用。
