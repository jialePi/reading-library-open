# 未成交的数量怎样进入成本核算

小课 #311　·　[M29 量化金融与市场机制](../../知识体系补全/30模块核心路线.md#m29)　·　[本模块小课](../../知识体系补全/书目使用指南.md#m29)

一份模拟买入计划为 100 单位，决策时每单位 10 元。后来 40 单位以 10.10 元成交，30 单位以 10.20 元成交，剩余 30 单位未成交。成交费用共 2 元。观察期结束时价格为 10.50 元。

把“在决策时全部以 10 元买到”作为比较基准。实际成交多付 `40 × 0.10 + 30 × 0.20 = 10` 元。未成交部分在观察期内少获得 `30 × 0.50 = 15` 元。与基准相比，总差额为 `10 + 2 + 15 = 27` 元。只有前两项影响实际买入支出。

**自己试**　若只把期末价格改成 9.80 元，未成交部分和总差额怎样变化？

<details>
<summary>核对思路</summary>

未成交部分变为 `30 × (9.80 − 10) = −6` 元，相当于避开了 6 元跌价。总差额为 `10 + 2 − 6 = 6` 元。另算一次，基准亏 20 元，实际亏 26 元，二者相差 6 元。

</details>

**把买入计划改成卖出，没卖掉的部分该怎样算？**

模拟账户原有 8 份凭证，计划按每份 12 元全部卖掉。实际只按 11 元卖出 5 份，手续费共 1 元，另外 3 份留到期末，每份值 10 元。若计划全部实现，账户会收到 96 元现金。实际只有 54 元现金，但还有 30 元持仓价值。因此差额为 96 减去 84，得到 12 元。

沿每一份凭证核对也能得到同一结果。已经卖掉的 5 份每份少收 1 元，合计 5 元。留下的 3 份从参考价 12 元跌到 10 元，合计少了 6 元。再加 1 元手续费，正好 12 元。

若期末价格反而升到 14 元，留下的部分就比按计划卖掉多值 6 元，刚好抵消卖价损失和手续费。实际收到的现金仍是 54 元，变化发生在尚未卖出的那部分估值上。

## 接着练

[做 M29 独立补练](../../知识体系补全/M16-M30.md#m29)　·　[同组下一课 #312](John%20Hull%20—%20Options,%20Futures,%20and%20Other%20Derivatives,%2011th%20Edition（书单312）.md)

<a id="来源与边界"></a>
<details>
<summary>来源与边界</summary>

原书单 #311　Robert Kissell — The Science of Algorithmic Trading and Portfolio Management。本课根据相关主题独立编写，无需原书。

原书单记有本机存档。仓库不附原文件。PDF 页码按文件物理页计，可能与印刷页码不同。

- The Science of Algorithmic Trading and Portfolio Management — merged local PDF　`../../../artifacts/unsw/The Science of Algorithmic Trading and Portfolio Management — merged local PDF — Robert Kissell.pdf`
- The Science of Algorithmic Trading and Portfolio Management — publisher chapter PDFs　`../../../artifacts/unsw/The Science of Algorithmic Trading and Portfolio Management — publisher chapter PDFs — Robert Kissell.zip`

</details>
