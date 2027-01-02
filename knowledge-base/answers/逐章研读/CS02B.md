# CS02B · 少存几个中间量，要多算几层

[返回独立练习](../../知识体系补全/逐章研读/CS02B.md#独立练习)

12 的因数是 1、2、3、4、6、12，峰值依次为 12、7、6、6、7、12 格。预算容纳六格，仅 3、4 可行。三层一段需四段，每段重算两次，共八次。四层一段需三段，每段重算三次，共九次。

```python
options = []
for width in range(1, 13):
    if 12 % width:
        continue
    starts = list(range(0, 12, width))
    temporary = list(range(starts[-1] + 1, 12))
    peak = 2 * (len(starts) + len(temporary))
    extra = 12 - len(starts)
    options.append((width, peak, extra))

assert [row for row in options if row[1] <= 12] == [(3, 12, 8), (4, 12, 9)]
assert min(row[1] for row in options) == 12
print(min((row for row in options if row[1] <= 12), key=lambda row: row[2]))
```

程序输出 `(3, 12, 8)`。在给定规则下，10 MiB 连最小峰值也容不下。把单格缩小、允许再次重算以分批释放状态或改变分段规则，都要另算。真实训练还得核对重算时随机性是否一致。
