# 先让最小的失败暴露缺失值错误

小课 #281　·　[M26 Python 与数据科学](../../知识体系补全/30模块核心路线.md#m26)　·　[本模块小课](../../知识体系补全/书目使用指南.md#m26)

定义 `mean(xs)` 忽略 `None`，把 0 当作有效读数。第一条测试为 `assert mean([2, 4]) == 3`。用总和除以长度就能通过。第二条换成 `[2, None, 4]`，仍期望 3。这次空值无法参与加法。

若改用「只留下真值」，前两条都能过，却会把 0 也删掉。再用 `assert mean([0, 4]) == 2` 就能发现这个错误。应明确留下所有满足 `x is not None` 的读数。

**自己试**　没有有效读数时约定返回 `None`。空列表、`[None]` 和 `[0]` 各应返回什么？

<details>
<summary>核对思路</summary>

空列表与 `[None]` 都应返回 `None`。只有零的列表仍有一个有效读数，均值为 0。先判断筛选后是否还有读数，再决定能否相除。

</details>

**把一次读数拆成两批，分别算出的均值能直接平均吗？**

试着把当天的有效读数分开放入 `[0, None]` 和 `[6, 9, 12]`。第一批只有零这一个有效读数，均值为 0，第二批均值为 9。若把两个均值再相加除以二，就得到 4.5。把四个有效值放在一起算，实际却是 27 除以 4，得到 6.75。

两次计算对缺失值的判断完全一样，区别是第一种方法让只有一项的批次也占了整天一半的权重。若报表想让每次实测都有同样分量，就让每批同时交付总量和有效条数。整批缺失时可交付总量零、有效条数零，等汇总后再决定有没有可算的均值。还可以试试[按顺序合并批次统计](../../知识体系补全/工程实战/A05.md)时如何保留峰值的位置。

## 接着练

- [测试边界与行为契约](../../topics/软件工程与代码质量/测试边界与行为契约.md)：测试边界与可观察行为。独立主题学习，不代表整书摘要

[做 M26 独立补练](../../知识体系补全/M16-M30.md#m26)　·　[同组下一课 #282](Jake%20VanderPlas%20—%20Python%20Data%20Science%20Handbook,%202nd%20Edition（书单282）.md)

<a id="来源与边界"></a>
<details>
<summary>来源与边界</summary>

原书单 #281　Harry Percival — Test-Driven Development with Python, 2nd Edition。本课根据相关主题独立编写，无需原书。

原书单记有本机存档。仓库不附原文件。

- Test-Driven Development with Python, 2nd Edition — complete author manuscript source　`../../../artifacts/source-books/Test-Driven Development with Python, 2nd Edition — complete author manuscript source — Harry Percival.zip`

</details>
