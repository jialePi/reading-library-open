# Concrete Mathematics：望远镜求和 / Telescoping sums

先写出相邻两项的差，再观察有限求和时消去了哪些项。只需会做分式运算。

## 核心知识 / Core ideas

若每项能写成相邻两项之差，中间项在相加后抵消，只剩起点和终点。关键不是背公式，而是找到适合的差分表达，并准确对齐求和边界。下面对正整数n成立：

English: When each summand is a difference of adjacent terms, interior terms cancel and endpoints remain. Find the right difference and track the bounds carefully. The following identity holds for positive integer n.

$$\sum_{k=1}^{n}\frac{1}{k(k+1)}=\sum_{k=1}^{n}\left(\frac1k-\frac1{k+1}\right)=1-\frac1{n+1}.$$

拆分成立，是因为右侧两个分式通分后的分子为1。写出前三项就能看到抵消结构；再检查最后留下的是n加1对应的分母，而不是n。

English: Putting the two fractions over a common denominator yields numerator one. Expanding the first few terms reveals the cancellation. The final denominator belongs to the index after n, not n itself.

## 具体例子 / Example

取n为3，三项之和为四分之三。用精确分数验证，避免把浮点舍入误差误认为恒等式错误；代码还检查从空和到99项的边界。

English: For three terms, the result is three quarters. Exact fractions avoid confusing rounding with an identity failure. The code also checks the empty sum through 99 terms.

```python
from fractions import Fraction
for n in range(100):
    direct = sum((Fraction(1, k*(k+1)) for k in range(1, n+1)), Fraction(0))
    assert direct == 1 - Fraction(1, n+1)
assert sum((Fraction(1, k*(k+1)) for k in range(1, 4)), Fraction(0)) == Fraction(3, 4)
```

## 常见误区 / Pitfalls

不能只看到相似分母就假定会抵消，要先验证每项拆分正确。改变起始下标会改变首项。有限次代码测试是例子检查，不是对所有整数的证明；代数抵消才给出一般论证。涉及无限和时，还要分析边界项的极限。

English: Similar denominators do not guarantee cancellation; verify the decomposition. A changed lower bound changes the first endpoint. Finite tests check examples, while algebraic cancellation proves the general finite identity. Infinite sums additionally require a limit argument.

## 三道自测及答案 / Three checks with answers

1. n为0时公式还能用吗？ *Does it extend to zero terms?*
2. 从k为2开始求和应减去什么？ *What changes when starting at two?*
3. 为什么不能将未抵消的末项写成负的1/n？ *Why is the final term not negative one over n?*

<details>
<summary>核对三题 / Check your reasoning</summary>

1. 能，空和与右侧都是0。 *Yes. Both sides are zero.*
2. 减去原来的第一项二分之一。 *Subtract the original first term, one half.*
3. 最后一个减项的下标是n加1。 *Its index is n plus one.*

</details>

### 两格之差会剩几项？ / A gap of two

把分母改为 `k(k+2)`，求从 `k=2` 到 `k=n` 的和，假设 n 至少为 2。先列 n 为 4 的三项。为什么不能直接套用“只留下首项和末项”？

*Sum 1/[k(k+2)] from 2 to n. Show the cancellations at n = 4 and check n = 2 separately.*

<details>
<summary>核对变式 / Check the variation</summary>

先通分。`1/k − 1/(k+2)` 的分子为 2，要再乘 `1/2`。

n 为 4 时，括号内三段为 `1/2 − 1/4`、`1/3 − 1/5` 和 `1/4 − 1/6`。只有一对 `1/4` 抵消。最后别忘了整段乘 `1/2`，得到 `7/30`。一般地，

$$
\sum_{k=2}^n \frac{1}{k(k+2)}
=\frac12\left(\frac12+\frac13-\frac{1}{n+1}-\frac{1}{n+2}\right).
$$

正项的下标从 2 到 n，负项从 4 到 n+2。n 为 2 时，右边两项 `1/3` 正好抵消，只剩 `(1/2 − 1/4)/2 = 1/8`，与单项相同。

*The shift leaves two terms on each side. The prefactor is one half. At n = 2 the overlapping boundary terms cancel.*

</details>

<details>
<summary>编写依据与参考范围</summary>

原书第2版未下载；本文根据离散数学主题独立编写，不是原书摘要。只讲把相邻差分的和化成边界项，不推测原书章节。前置知识是分式与有限求和。

English: The second edition is unavailable. This independent note covers finite sums of adjacent differences, not a book summary or a claim about its chapters. It assumes fractions and finite summation.

</details>
