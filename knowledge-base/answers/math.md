# 数学桥接参考答案

先保存自己的推导、失败样例和作答文件。只核对做完的部分。读过解法再完成的题，按[验收与复测](../知识体系补全/验收与复测.md)安排换题。

## B1

对第一行，$2×1+4×3+1=15$。第二行得 $2×2+4×0+1=5$。交换两列后，权重也交换为 `[4, 2]`，才能保持每个数与相应系数相乘。若同时给了两列和一个权重，`zip` 默认只处理较短的一边，第二列可能悄悄丢失。应先检查形状。

独立时联合概率为 $(1/4)(1/8)=1/32$，信息量 5 bit。分别算得 2 bit 与 3 bit，再相加同样得到 5 bit。概率 1 对应 0 bit，$1/16$ 对应 4 bit。零概率事件没有有限的自信息，本练习要求拒绝。

**复测**　$-\ln p=(-\log_2 p)\ln 2$，自然对数以 nat 为单位。一比特约为 0.693 nat。

[返回 B1](../知识体系补全/数学桥接.md#b1)

## B2

$L=r^2/2$ 对残差的导数为 $r$。固定输入和观测后，$r=wx+b-y$ 对 $w$ 和 $b$ 的偏导依次为 $x$ 和 1。链式法则给出 $\nabla L=(rx,r)$。零特征时，权重方向偏导为 0，偏置方向仍可能有误差。若残差为 0，两个偏导都为 0。

起点预测 7，残差 2，损失 2，梯度 $(6,2)$。两个坐标都用起点梯度更新。

|步长|新参数 (w, b)|新预测|残差|损失|
|---:|---|---:|---:|---:|
|0.1|(1.4, 0.8)|5|0|0|
|1|(−4, −1)|−13|−18|162|

步长为 $s$ 时，残差变成 $r-sr(x^2+1)$。本题 $x^2+1=10$，步长 1 跨过最优点太远。局部下降方向只保证足够小的正步长能降低此处的损失。

**复测**　把损失改为 $r^2$，梯度随之变为 $(2rx,2r)$。在原点位分别用两个方向的中心差分，应得到约 12 和 4。

[返回 B2](../知识体系补全/数学桥接.md#b2)

## B3

由 $\int_0^L ct\,dt=cL^2/2=1$ 得 $c=2/L^2$。把区间端点都限制在 $[0,L]$ 内，记为 $a,b$。当原区间完全落在支撑之外时，两个端点会重合。

$$P=\int_a^b 2t/L^2\,dt=(b^2-a^2)/L^2,\qquad E[T]=\int_0^L 2t^2/L^2\,dt=2L/3.$$

当 $L=3$，区间 $[1,4]$ 截成 $[1,3]$，概率为 $8/9$，整体期望为 2 分钟。换成秒后，横轴变成原来的 60 倍，同一时刻的密度数值除以 60，面积仍为 $8/9$，期望为 120 秒。全覆盖时概率为 1，单点和完全不相交的区间均为 0。

**复测**　取递减密度 $2(L-t)/L^2$，支撑仍为 $[0,L]$，其他点取 0。三角形面积为 1。它对应原变量的镜像 $L-T$，所以均值为 $L-2L/3=L/3$。

[返回 B3](../知识体系补全/数学桥接.md#b3)

## 参考实现

把代码另存为根目录的 `bridge_ref.py`，运行 `python3 knowledge-base/tools/check_math.py all bridge_ref.py`。个人练习继续保存在 `bridge.py`。

```python
import math


def predict(rows, weights, bias):
    if not weights or any(len(row) != len(weights) for row in rows):
        raise ValueError("incompatible dimensions")
    return [sum(a * b for a, b in zip(row, weights)) + bias for row in rows]


def bits(p):
    if not 0 < p <= 1:
        raise ValueError("expected 0 < p <= 1")
    return -math.log2(p)


def gradient(w, b, x, y):
    residual = w * x + b - y
    return residual * x, residual


def wait(length, lo, hi):
    if length <= 0 or lo > hi:
        raise ValueError("invalid length or interval")
    a = min(length, max(0, lo)) / length
    b = min(length, max(0, hi)) / length
    return b**2 - a**2, 2 * length / 3
```
