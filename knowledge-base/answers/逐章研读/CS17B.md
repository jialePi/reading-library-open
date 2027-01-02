# CS17B · 多加一张图，会改变旧配对的分数吗

[返回独立练习](../../知识体系补全/逐章研读/CS17B.md#独立练习)

三张图时，行内结果依次是 1/4、1/4、1/2，逐对结果是 2/3、2/3、4/5。去掉第三张后，行内结果变成 1/2、1/2，逐对结果仍为 2/3、2/3。

```python
from fractions import Fraction as F

for w in ([2, 2, 4], [2, 2]):
    row = [F(x, sum(w)) for x in w]
    pairs = [F(x, 1 + x) for x in w]
    assert sum(row) == 1 and sum(pairs) > 1
    assert pairs[:2] == [F(2, 3)] * 2
    print([str(x) for x in row], [str(x) for x in pairs])
```

第三张原来在两套打分中都排第一，移除它只是缩小了候选范围。若沿用「同一行里其余配对都标负」的构造，第二张仍是误标的负例。可在构造批次前将同一描述的图片并排复核，标出所有确认匹配的组合，对有争议的先不计分。
