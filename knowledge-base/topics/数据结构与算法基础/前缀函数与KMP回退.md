# 前缀函数与KMP回退

在一长串传感器读数里找 `ababac`。已经读了 `ababa`，下一项却又是 `b`。现在可以保留多少已有工作？如果读数分几次送来，前一批还能丢掉吗？

本节练习 KMP（Knuth–Morris–Pratt）匹配。先熟悉字符串下标、前后缀和循环不变量。单元 ALG-STRING。

## 回退的是已匹配长度

### 一张只看模式就能填好的表

**前缀**从第一个字符开始，**后缀**在最后一个字符结束。这里允许前后缀重叠。比如 `ababa` 的开头和末尾都有 `aba`，两处共用中间的 `a`。

模式叫 `P`，从下标 0 数起。`pi[i]` 表示在 `P[:i+1]` 里，同时是前缀和后缀、但比整段短的最长长度。这里的“真前缀”排除了整段本身。没有非空候选就填 0。

|下标 i|目前这一段|最长的相同部分|`pi[i]`|
|---:|---|---|---:|
|0|`a`|空|0|
|1|`ab`|空|0|
|2|`aba`|`a`|1|
|3|`abab`|`ab`|2|
|4|`ababa`|`aba`|3|
|5|`ababac`|空|0|

如何从倒数第二行填最后一行？已知 `ababa` 最长可保留 `aba`，长度 3。若再接一个字符，先试 `P[3]` 的 `b`。新字符却是 `c`。把 `aba` 缩短到它自己的最长相同前后缀 `a`，长度为 `pi[2] = 1`，接下来仍要求 `b`。再回到长度 0，连 `P[0]` 的 `a` 也不等于 `c`，所以最后填 0。

### 把同一张表用到文本上

`j` 表示当前保留了多少个已匹配字符。读完 `ababa` 后 `j = 5`。再读到 `b`，先试 `P[5]` 的 `c`，失败。若想沿用旧内容，它必须同时位于已读文本的末尾与模式的开头。最长选择正是表里的 `pi[4] = 3`。

先停一下。这个 `b` 已经比较过一次了，还需要再拿它比较吗？

- 已经保留的三个字符是 `aba`。拿**同一个** `b` 再试 `P[3]`，成功，于是 `j = 4`。若先走到下一个文本字符，就漏掉了这次接上的机会。
- 若拿来的是 `d`，则 `j` 要依次从 5 缩到 3、1、0。它和 `P[0]` 也不同，这才带着 0 继续读下一个字符。

## 独立Python实现

输入是两个 Python 字符串，输出所有从 0 开始的匹配起点。按 Unicode 码点相等比较，不做大小写折叠或规范化。空模式约定匹配每个边界，包括文本末尾之后的那个位置。

```python
def prefix_function(pattern):
    pi = [0] * len(pattern)
    for i in range(1, len(pattern)):
        j = pi[i - 1]
        while j and pattern[i] != pattern[j]:
            j = pi[j - 1]
        if pattern[i] == pattern[j]:
            j += 1
        pi[i] = j
    return pi

def kmp_all(text, pattern):
    if not pattern:
        return list(range(len(text) + 1))
    pi = prefix_function(pattern)
    result, j = [], 0
    for i, char in enumerate(text):
        while j and char != pattern[j]:
            j = pi[j - 1]
        if char == pattern[j]:
            j += 1
        if j == len(pattern):
            result.append(i - len(pattern) + 1)
            j = pi[j - 1]
    return result

assert prefix_function('ababac') == [0, 0, 1, 2, 3, 0]
assert kmp_all('aaaa', 'aa') == [0, 1, 2]
assert kmp_all('', '') == [0]
assert kmp_all('abc', 'd') == []
```

断言通过时无输出。完整匹配后也要回退。`aa` 自己的最后一个 `a` 可以是下一次匹配的第一个 `a`，所以每次命中后保留长度 1。若清成 0，`aaaa` 只会报告起点 0、2，漏掉起点 1。

## 为什么不会漏掉或重复比较整段文本

**会不会直接跳过正确长度？** 假设某次失配时，长度 j 的已匹配串最长可保留 b 个字符。设还有一个更短的可保留长度 a。它与 b 段共用同一个开头和同一个结尾，所以它也必须是 b 段的相同前后缀。反过来，b 段的任何相同前后缀，在原 j 段上也成立。由此可以把全部更短选择交给 `pi[b - 1]` 及其后续的回退链，无需从 j 开始逐一减 1。

一次接入字符成功后，保留的模式前缀再次等于已读文本的最长匹配后缀。若长度已达模式长 m，结束位置 i 对应的唯一起点是 `i - m + 1`。报告一次后，立即改为保留最长的真前后缀。

**一项怎么会比好几次还算线性？** 每个文本字符至多让 j 增加 1。每次进入内层循环就至少减 1。j 从 0 开始且从不变成负数，因此所有回退次数加起来不会超过先前增加的总量。建表时在模式自身上做相同的事，分析一致。

设文本长 n，模式长 m，输出 z 个起点。单次字符比较按常数成本计，时间为 $O(n+m+z)$，辅助表占 $O(m)$，存放结果另需 $O(z)$。

## 练习

1. 为什么回退使用 `pi[j-1]`，若改成 `pi[j]` 会怎样？
2. 若前缀函数允许相同前后缀等于整个字符串，失败链会怎样？
3. 肉眼相同的“é”有单一码点和组合码点两种表示，此算法一定判相同吗？

## 答案

<details>
<summary>核对下标、终止性和字符边界</summary>

1. 已匹配的是长度 j 的 `P[:j]`，最后一个下标是 `j-1`。`pi[j]` 已经多看了一个字符，完整匹配时甚至会越界。只有 `j > 0` 才能用这一步回退。
2. `pi[j-1]` 会等于 j，回退失去进展。模式 `aa` 遇到文本 `ab` 时，若在长度 1 上一直回到 1，就会反复拿 `b` 和第二个 `a` 比。
3. 不一定。`"\u00e9"` 只有一个码点，`"e\u0301"` 有两个。若需要规范等价匹配，必须约定如何规范化，以及结果下标如何映回原文。

</details>

## 迁移练习 · 分批读，不能回头要上一批

模式是 `aabaa`，七批文本依次如下，第二批确实为空。每批结束便丢掉该批文本。批与批之间不插字符。输出采用整串从 0 起的下标。

```text
"aa"  ""  "b"  "aab"  "aa"  "ca"  "abaa"
```

1. 手算模式的前缀表。按批写出消费过的字符总数、命中后已经回退的 j、这一批新报告的起点。哪些匹配跨了边界？
2. 同事建议每批开始时令 j 为 0。给出一个比上表更短的两批反例。另一人保留 j，却用批内下标报告位置，会在原表第一次命中时报出多少？
3. 实现分批匹配。若模式为空，三批 `["A", "", "BC"]` 应该输出哪些边界？同一个批界不能报两次。怎样检验任意切法都没有改变本例的结果？

<details>
<summary>核对批末状态，穷举全部非空分块方式</summary>

模式各段的最长相同真前后缀依次为空、`a`、空、`a`、`aa`，所以表为 `[0, 1, 0, 1, 2]`。每次命中先报告，再把 j 收回到 2。还要独立保留 `seen`，表示至今收到了几个字符。

|刚读完|`seen`|批末 j|新起点|
|---|---:|---:|---|
|`aa`|2|2|无|
|空|2|2|无|
|`b`|3|3|无|
|`aab`|6|3|0|
|`aa`|8|2|3|
|`ca`|10|1|无|
|`abaa`|14|2|9|

第四批的头两项让 j 由 3 到 4 再到 5。此时 `seen = 5`，起点为 `5 - 5 = 0`。回到 2 后，本批最后一个 `b` 正好接在 `aa` 之后。下一批两个 `a` 接上，就找到了和前一次重叠的起点 3。最后一处用到前一批末尾的 `a`，三处都跨批。

如果按批清零，只用 `["aa", "baa"]` 就足以漏掉一次匹配。若用第四批内部的结束下标 1，则会报出 `1 - 5 + 1 = -3`。局部下标不足以还原绝对位置。

**空模式另算。** 最开始有边界 0，之后每消费一个字符才多一个边界。空批既没有多一个字符，也不重新开头，所以例子输出 `[0, 1, 2, 3]`。

下面的代码可独立运行。匹配器只逐批消费。最后的对照测试才在手里保留整串。`startswith` 在每个起点直接比对，避开了回退逻辑。

```python
def stream_hits(chunks, pattern):
    m = len(pattern)
    pi = [0] * m
    j = 0
    for i in range(1, m):
        while j and pattern[i] != pattern[j]:
            j = pi[j - 1]
        if pattern[i] == pattern[j]:
            j += 1
        pi[i] = j

    seen = j = 0
    if m == 0:
        yield 0
    for chunk in chunks:
        for ch in chunk:
            seen += 1
            if m == 0:
                yield seen
                continue
            while j and ch != pattern[j]:
                j = pi[j - 1]
            if ch == pattern[j]:
                j += 1
            if j == m:
                yield seen - m
                j = pi[j - 1]


def split_at(text, mask):
    start = 0
    for i in range(1, len(text)):
        if mask & (1 << (i - 1)):
            yield text[start:i]
            start = i
    yield text[start:]


parts = ["aa", "", "b", "aab", "aa", "ca", "abaa"]
assert list(stream_hits(iter(parts), "aabaa")) == [0, 3, 9]
assert list(stream_hits(["A", "", "BC"], "")) == [0, 1, 2, 3]
assert list(stream_hits([], "")) == [0]
text = "".join(parts)
for pattern in ("aabaa", ""):
    expected = [i for i in range(len(text) + 1) if text.startswith(pattern, i)]
    for mask in range(1 << (len(text) - 1)):
        assert list(stream_hits(split_at(text, mask), pattern)) == expected
```

`yield` 交出一个结果，并在下次请求时从原处继续。14 个字符之间有 13 个空隙，每个空隙可切可不切。用一个整数的 13 个二进制位记录选择，共 $2^{13}=8192$ 种。穷举只覆盖这串文本。对任意文本成立的理由是，批界本身不会改变 j 或 `seen`，下一个字符面对的状态与一次读完整串时完全相同。

</details>

## 来源与覆盖限制

本地候选Basic Toolbox尚未定位到支撑前缀函数的正文，未将本篇标记为其正文覆盖。改用Emory CS253官方课程的[失败函数构造](https://www.cs.emory.edu/~cheung/Courses/253/Syllabus/Text/Matching-KMP2.html)及[KMP回退与线性时间分析](https://www.cs.emory.edu/~cheung/Courses/253/Syllabus/Text/Matching-KMP3.html)，实际读取定义、回退关系和复杂度论证。网页含分步教学伪代码，本篇不直接执行或复制它；代码、空模式契约和全部匹配接口独立设计。所有关联书籍均为独立主题笔记、非原书摘要，原书特有章节仍待核实。

**返回 COMP9024**　[2026 T2 第 09 周](../../COMP9024.md#2026-t2-第-09-周) · [2025 T2 第 09 周](../../COMP9024.md#2025-t2-第-09-周)
