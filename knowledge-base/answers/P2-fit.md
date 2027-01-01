# 参考答案 · 从计划页数预测阅读分钟

[返回题目](../知识体系补全/P2-fit.md) · [P2 项目](../知识体系补全/P2.md)

## M06

原表的均值点是 $(3,8)$。页数中心化后为 $(-2,-1,1,2)$，分钟数中心化后为 $(-4,-3,4,3)$。所以 $S_{xx}=10$、$S_{xy}=21$，得到 $w=2.1$、$b=1.7$。

|计划页数 x|分钟 y|预测|残差 r|xr|
|---:|---:|---:|---:|---:|
|1|4|3.8|−0.2|−0.2|
|2|5|5.9|0.9|1.8|
|4|12|10.1|−1.9|−7.6|
|5|11|12.2|1.2|6.0|

残差之和与最后一列之和都为 0。平方误差和为 $0.04+0.81+3.61+1.44=5.9$。只预测训练均值 8 时，平方误差和为 $16+9+16+9=50$。这个常数模型也是一条斜率为 0 的直线，所以在同一批训练记录上，自由拟合一条直线得到的最小平方误差和一定不会更大。新读者的表现需要独立数据验证。

**改题**　两点横坐标不同，直线通过两点，残差在精确算术下都为 0。横坐标差仅 0.001 页。分钟差从 0.001 增到 0.003，斜率从 1 增到 3，截距从 2 变为 −18。计划 11 页时，预测从 13 变为 15 分钟。观测只增加 0.002 分钟，这次外推却增加了 2 分钟。若页数全为 10，只能确定 $10w+b=\bar y$，参数并不唯一。

[回到 M06 题目](../知识体系补全/P2-fit.md#m06)

## M08

对四条记录始终保留截距自由，先算斜率，再让直线经过均值点。下表中偏导针对半平方和，SSE 列是完整平方和。

|分钟数顺序|上限|斜率|截距|SSE|梯度 (dw, db)|证书|
|---|---:|---:|---:|---:|---|---|
|4, 5, 12, 11|1.5|1.5|3.5|9.5|(−6, 0)|上界处无法再增大斜率|
|4, 5, 12, 11|3|2.1|1.7|5.9|(0, 0)|内点驻点|
|11, 12, 5, 4|1.5|0|8|50|(21, 0)|下界处无法再减小斜率|

第一行残差为 $(1,1.5,-2.5,0)$。按 $x$ 加权后求和得到 $1+3-10+0=-6$。截距方向偏导为 0。若沿用旧截距 1.7，每条残差会少 1.8，截距偏导变为 −7.2，应当增大截距。

**改题**　分钟数反序后，均值仍为 8，$S_{xy}$ 变成 −21，无约束斜率为 −2.1。下界把斜率限制在 0，此时预测恰好退回训练均值。

[回到 M08 题目](../知识体系补全/P2-fit.md#m08)

### 参考实现

另存为根目录下的 `fit_ref.py`，运行 `python3 knowledge-base/tools/check_p2_fit.py fit_ref.py`。维护者运行 `python3 knowledge-base/tools/check_p2_fit.py --self-test` 可核对参考代码与错例。

```python
from math import fsum


def means(rows):
    if len(rows) < 2 or all(x == rows[0][0] for x, y in rows):
        raise ValueError("need two distinct page counts")
    return fsum(x for x, y in rows) / len(rows), fsum(y for x, y in rows) / len(rows)


def fit(rows):
    mx, my = means(rows)
    sxx = fsum((x - mx) ** 2 for x, y in rows)
    sxy = fsum((x - mx) * (y - my) for x, y in rows)
    w = sxy / sxx
    return w, my - w * mx


def bounded(rows, cap):
    if cap <= 0:
        raise ValueError("expected a positive cap")
    w0, _ = fit(rows)
    w = min(cap, max(0, w0))
    mx, my = means(rows)
    b = my - w * mx
    dw = fsum(x * (w * x + b - y) for x, y in rows)
    db = fsum(w * x + b - y for x, y in rows)
    return w, b, dw, db
```

`fsum` 减少浮点求和中的舍入误差。这里按题目检查页数完全相同的情形。一般数值秩的判断还要考虑数据尺度、误差来源与容差，不能将本题的相等检验照搬到任意矩阵。
