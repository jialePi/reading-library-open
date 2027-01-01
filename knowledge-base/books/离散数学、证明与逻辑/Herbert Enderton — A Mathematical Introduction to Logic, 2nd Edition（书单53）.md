# 怎样找出推理里漏掉的一种可能

小课 #53　·　[M05 离散数学、证明与逻辑](../../知识体系补全/30模块核心路线.md#m05)　·　[本模块小课](../../知识体系补全/书目使用指南.md#m05)

设 `P` 表示文件已保存，`Q` 表示文件已上传。已知至少完成了一件事，且若已上传就已保存。能推出文件已保存吗？

把两项状态按 `(P,Q)` 排列。四种可能为 `(真,真)、(真,假)、(假,真)、(假,假)`。第一条排除最后一种，第二条排除第三种。剩下两种里 P 都为真，所以结论成立。只要满足全部前提的每一种状态都满足结论，就称前提逻辑上蕴涵结论。

**自己试**　把第二个前提换成“若已保存就已上传”。还能推出已保存吗？能否推出已上传？

<details>
<summary>核对思路</summary>

现在剩下 `(真,真)` 和 `(假,真)`。后一种状态满足全部前提，却没有保存，因此足以驳倒原结论。两种状态都已上传，所以可推出 Q。检查反例时要同时核对两条前提。

</details>

**如果所有可能都被日志排除了，还能据此判断文件状态吗？**

保留「至少做过保存或上传中的一项」和「上传前一定已经保存」两条条件，又补来一条记录，说文件从未保存过。第三条只允许两种状态。若已上传，就违反必须先保存的条件。若未上传，又违反至少做过一项的条件。现在连一行同时满足全部要求的状态都找不到了。

逐行检查「所有符合条件的行都已上传」时，确实找不到反例。可拿相反的结论「所有符合条件的行都未上传」再查一遍，也找不到反例。这是因为可供检查的行已经空了。

用这种方法审阅事件记录时，先确认至少有一种状态能同时满足前提，再检查结论。若一行都没留下，先复核三条记录是否来自同一份文件、同一个版本和同一段时间。

## 接着练

- [量词顺序与反例](../../topics/离散数学、证明与逻辑/未下载教材学习单-量词顺序与反例.md)：命题、量词与反例的基础学习。不是整书摘要

[做 M05 独立补练](../../知识体系补全/M01-M15.md#m05)　·　[同组下一课 #54](George%20Pólya%20—%20How%20to%20Solve%20It（书单54）.md)

<a id="来源与边界"></a>
<details>
<summary>来源与边界</summary>

原书单 #53　Herbert Enderton — A Mathematical Introduction to Logic, 2nd Edition。本课根据相关主题独立编写，无需原书。

原书单记有本机存档。仓库不附原文件。PDF 页码按文件物理页计，可能与印刷页码不同。

- A Mathematical Introduction to Logic, 2nd Edition — merged local PDF　`../../../artifacts/unsw/A Mathematical Introduction to Logic, 2nd Edition — merged local PDF — Herbert Enderton.pdf`
- A Mathematical Introduction to Logic, 2nd Edition — publisher chapter PDFs　`../../../artifacts/unsw/A Mathematical Introduction to Logic, 2nd Edition — publisher chapter PDFs — Herbert Enderton.zip`

</details>
