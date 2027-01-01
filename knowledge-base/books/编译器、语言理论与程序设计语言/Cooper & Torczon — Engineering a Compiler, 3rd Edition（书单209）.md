# 两个分支汇合后究竟使用哪个值

小课 #209　·　[M19 编译器、语言理论与程序设计语言](../../知识体系补全/30模块核心路线.md#m19)　·　[本模块小课](../../知识体系补全/书目使用指南.md#m19)

静态单赋值形式要求每个名字只被定义一次。若条件成立时写 `x=4`，否则写 `x=9`，可以把两处定义分别命名为 `x1=4` 和 `x2=9`。

汇合点要计算 `x+1`，但执行时只经过一个分支。于是写 `x3=φ(左:x1, 右:x2)`，让 φ 根据刚刚经过的边选值。从左边到达时，`x3` 是 4，结果为 5。从右边到达时，`x3` 是 9，结果为 10。这里没有把两个分支的值相加。

**自己试**　若右分支不再修改 x，分支之前已有 `x0=2`。应怎样改写 φ？两条路径的最终结果各是多少？

<details>
<summary>核对思路</summary>

写成 `x3=φ(左:x1, 右:x0)`。左边使用分支内的新值，结果为 5。右边沿用进入分支前的值，结果为 3。没有新赋值并不意味着值缺失。

</details>

**循环每次都回到同一个汇合点，计数值怎样更新？**

让计数器从 0 开始，每轮加 1，到 3 停下。循环入口有两条来路，一条来自初始化，另一条来自刚执行完的循环体。给入口写 `i = φ(初次:i0, 返回:i1)`，其中 `i0=0`，循环体里计算 `i1=i+1`。入口每次先拿到 i，再判断是否继续。

第一次从初始化进入，拿到 0，不需要事先知道 i1。接下来三次沿循环返回的边进入，依次拿到 1、2、3。最后一次判断后退出，所以入口判断执行了四次，循环体只执行三次。静态单赋值约束的是程序文本中每个名字有几个定义位置。同一条定义指令随循环执行多次，可以在各次执行中产生不同的数值。

## 接着练

- [从词法单元到抽象语法树](../../topics/编译器、语言理论与程序设计语言/从词法单元到抽象语法树.md)：词法与表达式解析基础。不替代类型理论或完整编译器课程

[做 M19 独立补练](../../知识体系补全/M16-M30.md#m19)　·　[同组下一课 #210](Thorsten%20Ball%20—%20Writing%20an%20Interpreter%20in%20Go（书单210）.md)

<a id="来源与边界"></a>
<details>
<summary>来源与边界</summary>

原书单 #209　Cooper & Torczon — Engineering a Compiler, 3rd Edition。本课根据相关主题独立编写，无需原书。

原书单记有本机存档。仓库不附原文件。PDF 页码按文件物理页计，可能与印刷页码不同。

- Engineering a Compiler, 3rd Edition — merged local PDF　`../../../artifacts/unsw/Engineering a Compiler, 3rd Edition — merged local PDF — Cooper & Torczon.pdf`
- Engineering a Compiler, 3rd Edition — publisher chapter PDFs　`../../../artifacts/unsw/Engineering a Compiler, 3rd Edition — publisher chapter PDFs — Cooper & Torczon.zip`

</details>
