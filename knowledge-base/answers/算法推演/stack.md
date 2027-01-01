# 第一个严格更小值 · 参考解

[返回独立题](../../知识体系补全/算法推演/stack.md#practice)　·　[回到推演讲义](../../知识体系补全/算法推演/stack.md)

改成从底到顶非递减。两个 4 都保留，读到 2 时先弹 #1 再弹 #0，二者都得到下标 2。

```python
def next_lower(a):
    stack, result = [], [-1] * len(a)
    for i, x in enumerate(a):
        while stack and a[stack[-1]] > x:
            result[stack.pop()] = i
        stack.append(i)
    return result


print(next_lower([4, 4, 2, 3, 1]))
```

预期 `[2, 2, 4, 4, -1]`。若填入距离，第二格会错误地得到 1。若把比较改成大于等于，反例 `[4,4]` 会错误地让第一格提前结算。每个位置仍至多进出一次。
