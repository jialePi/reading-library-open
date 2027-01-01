# SLP：二元语言模型 / Bigram language models

给出上一个词后，下一个词可能是什么？把句子边界也放进计数表，检查每一行的条件概率之和。

## 核心知识 / Core ideas

二元模型用前一个词近似完整上下文。最大似然估计把某个前词后面出现目标词的次数，除以该前词所有后继的总次数。分母是同一上下文的出边计数，不是整个语料词数。加入句首句尾符号，避免跨句错误地拼接二元组。

English: A bigram model approximates full context with the previous word. MLE divides the count of a particular successor by all outgoing counts for that context, not total corpus size. Start/end markers represent boundaries rather than accidentally linking sentences.

$$P(v\mid u)=\frac{C(u,v)}{\sum_x C(u,x)}.$$

## 具体例子 / Example

语料为“we code”和“we read”。在we之后，code与read各占一半。为每句单独加边界符再计数。代码用精确分数；对从未见过的上下文应另定策略，不能除以零。

English: The corpus is “we code” and “we read”. After we, code and read each have probability one half. Count each sentence with its own boundaries. Exact fractions are used; unseen contexts need a separate policy rather than division by zero.

```python
from collections import Counter
from fractions import Fraction
counts = Counter()
for sentence in [['we','code'], ['we','read']]:
    tokens = ['<s>'] + sentence + ['</s>']
    counts.update(zip(tokens, tokens[1:]))
total = sum(n for (u,v), n in counts.items() if u == 'we')
assert Fraction(counts['we','code'], total) == Fraction(1,2)
assert Fraction(counts['we','read'], total) == Fraction(1,2)
assert sum(Fraction(n,total) for (u,v),n in counts.items() if u=='we') == 1
assert counts['code','we'] == 0
assert counts['code','</s>'] == 1
```

## 常见误区 / Pitfalls

某个词有出边计数时，未出现的后继在该行的 MLE 概率为零。这些后继在新语料中仍可能出现。平滑改变估计，需要明确定义词表与方法，本例未做平滑。条件分布归一化不证明语言模型理解语义；更长依赖已被二元假设丢弃。分词改变也会改变所有计数。

English: A missing successor has zero MLE probability only for a context with a positive row total. That does not mean real-world impossibility. Smoothing changes estimation and requires a defined vocabulary and method; it is absent here. Normalization does not establish semantic understanding; bigram context discards longer dependencies. Tokenization changes the counts.

## 三道自测及答案 / Three checks with answers

1. 分母为何不是总词数？ *Why not total word count?*
2. 能把两句直接接起来吗？ *Can sentences be joined directly?*
3. 未见词对概率为0意味着什么？ *What does zero mean?*

<details>
<summary>核对三题 / Check your reasoning</summary>

1. 只比较同一前词的后继。 *Normalize successors of the same context.*
2. 不能因此制造code到we的跨句转移。 *That would invent a code-to-we transition.*
3. 已见上下文的未见后继在未平滑估计中为 0。若整行计数为 0，原式无定义。 *An unseen successor gets zero in an observed row. An empty row has no defined ratio.*

</details>

### 句子结束也算一个后继吗？ / Does a sentence ending count?

新语料为 `we code`、`we read`、`we` 三句。每句独立加开始和结束标记。只看 `we` 之后，列出所有非零的后继计数及概率。现在把第三句改成 `we we`，哪一行分母发生了什么变化？

*List the successors of “we” with sentence boundaries. Recompute after replacing the last sentence by “we we”.*

<details>
<summary>核对变式 / Check the variation</summary>

初始有三次 `we`，分别接 `code`、`read` 和结束标记，各出现一次，概率各为 `1/3`。如果只算两个单词，会错误地把“接下来一定继续说话”当成条件。

改句后，末句贡献两次转移，一次从 `we` 到 `we`，一次从 `we` 到结束。旧的结束计数不变。现在分母为 4，四个后继各占 `1/4`。每句依然只贡献一个开头。不要额外增加从 `read` 到下一句 `we` 的转移。

*The row total grows from three to four. The self-transition is new. The end count stays at one and no cross-sentence transition is added.*

</details>

<details>
<summary>编写依据与参考范围</summary>

已读取 Speech and Language Processing 本地第3版草稿，第3.1.2节，PDF第79页、书页71，公式3.10—3.12及边界符说明。原正文（存档记录 [#96](../../books/深度学习、Transformer%20与%20LLM/Daniel%20Jurafsky%20&%20James%20Martin%20—%20Speech%20and%20Language%20Processing,%203rd%20Edition,%202026%20draft（书单96）.md#来源与边界)）。仅讲二元计数估计；以下语料独立编写，不是书中例句，草稿定位以本地版本为准。

English: Read the local third-edition draft, section 3.1.2, physical PDF79 / printed71, equations3.10–3.12 and boundary-symbol discussion. Coverage is bigram count estimation. The corpus is original; page references apply to this local draft.

</details>
