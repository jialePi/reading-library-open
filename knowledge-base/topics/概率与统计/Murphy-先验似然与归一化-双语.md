# Murphy：先验、似然与归一化 / Prior, likelihood and normalization

只用两个互斥的可能原因和一次观察，练习把条件概率的方向调过来。先画人数表，再用公式核对。

## 核心知识 / Core ideas

先验描述观察之前对假设的概率。固定已经观察到的数据后，似然比较各假设生成该数据的相容程度；它作为假设的函数不要求加起来等于1。先验乘似然得到权重，再除以所有权重的总和形成后验。分母为0时，该模型认为观察不可能，不能照常归一化。

English: The prior describes hypotheses before observing data. With the observation fixed, the likelihood scores its compatibility with each hypothesis; as a function of hypotheses it need not sum to one. Normalize prior-times-likelihood weights to obtain the posterior. A zero denominator means the observation is impossible under the model.

$$p(h\mid y)=\frac{p(h)p(y\mid h)}{\sum_{h'}p(h')p(y\mid h')}.$$

## 具体例子 / Example

以四分之一概率选袋A、四分之三概率选袋B。A中红球比例四分之三，B中四分之一。抽到红球后，两袋的未归一化权重相同，因此后验各为二分之一。A更容易产生红球，但B被选择的先验更高。

English: Select bag A with probability one quarter and B with probability three quarters. Their red proportions are three quarters and one quarter respectively. Observing red gives equal unnormalized weights and equal posterior probabilities. A produces red more readily, but B has the larger prior.

```python
from fractions import Fraction as F
prior = [F(1,4), F(3,4)]
likelihood = [F(3,4), F(1,4)]
weights = [a*b for a,b in zip(prior, likelihood)]
evidence = sum(weights)
assert evidence == F(3,8)
posterior = [w/evidence for w in weights]
assert posterior == [F(1,2), F(1,2)]
assert sum(posterior) == 1
```

## 常见误区 / Pitfalls

不要把观测在某假设下的概率直接当成该假设的后验。归一化正确不代表先验或观测模型符合现实。如果重复观察，不能在没有条件独立假设时直接把单次似然相乘。本例只更新一次，不讨论估计未知参数。

English: The observation probability under a hypothesis is not its posterior. Correct normalization does not validate the prior or observation model. Repeated likelihood multiplication needs an appropriate conditional-independence assumption. This example performs one update, without estimating unknown parameters.

## 三道自测及答案 / Three checks with answers

1. 分母是什么？ *What is the denominator?*
2. 两袋先验改为相等，红球后更支持哪袋？ *With equal priors, which bag is favored after red?*
3. 似然值必须在所有假设上和为1吗？ *Must likelihood values sum to one over hypotheses?*

<details>
<summary>核对三题 / Check your reasoning</summary>

1. 观察到红球的边缘概率，本例为八分之三。 *The marginal probability of red, three eighths.*
2. A 袋。两袋先验相等时，A 袋产生红球的概率更高。 *A, with its higher likelihood.*
3. 不需要。需要归一化的是各假设的后验概率。 *No. The posterior must be normalized.*

</details>

### 两次红球能否当成两条证据？ / Two reds or one repeated observation?

沿用原例先验，选 A 的概率为 1/4，选 B 的概率为 3/4。A、B 各有四个球，红球分别有三个和一个。只选袋一次。连续两次看到红色，比较三种情况的 A 袋后验。

1. 第一次抽完放回，摇匀后再抽。
2. 第一次抽完不放回。
3. 系统重复展示了第一次抽球的照片，实际只抽一次。

*Use the original prior P(A) = 1/4. Find the posterior for A with replacement, without replacement, and when the same photo was shown twice.*

<details>
<summary>核对变式 / Check the variation</summary>

观察前 A 和 B 的权重之比为 `1∶3`。每种情况分别乘以产生记录的概率，再除以两权重之和。

- 放回时，两袋的两红概率为 `9/16` 和 `1/16`。权重比为 `9∶3`，A 的后验为 `3/4`。
- 不放回时，A 的概率为 `(3/4) × (2/3) = 1/2`，B 无法产生两颗红球，A 的后验为 1。
- 重复照片只产生一次新观察。权重比为 `3∶3`，A 的后验为 `1/2`。

三种记录都写着“红、红”。先确定第二行数据怎样产生，才能决定能否再乘一次相同的似然。

*The answers are 3/4, 1 and 1/2. The second observation is independent given the bag only in the first sampling scheme.*

</details>

<details>
<summary>编写依据与参考范围</summary>

已实际读取本地 Probabilistic Machine Learning: An Introduction，第2.3节，PDF物理第75页、印刷页45，公式2.51—2.53及解释段落。原正文（存档记录 [#67](../../books/概率与统计/Kevin%20Murphy%20—%20Probabilistic%20Machine%20Learning-%20An%20Introduction（书单67）.md#来源与边界)、[#78](../../books/人工智能与经典机器学习/Kevin%20Murphy%20—%20Probabilistic%20Machine%20Learning-%20An%20Introduction（书单78）.md#来源与边界)）。只整理离散假设的贝叶斯更新；以下袋子案例为独立编写，不是原书例题，也不是全书摘要。

English: Read from the local book, section 2.3, physical PDF page 75 / printed page 45, equations 2.51–2.53 and explanatory paragraphs. Coverage is discrete Bayesian updating only. The bag example below is original, not a book example or full-book summary.

</details>
