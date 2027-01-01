# 一次提交究竟会带走哪个版本

小课 #289　·　[M27 Git、Linux、Shell 与开发工具](../../知识体系补全/30模块核心路线.md#m27)　·　[本模块小课](../../知识体系补全/书目使用指南.md#m27)

想象 Git 为一个已跟踪文件保留三个位置。最近一次提交 `HEAD` 里写着“甲”，暂存区存放下次普通提交的内容，工作树是眼前正在编辑的文件。起初三处都写着“甲”。

你把文件改成“乙”并暂存，再改成“丙”但没重新暂存。`git diff --cached` 比较提交和暂存区，显示甲到乙。`git diff` 比较暂存区和工作树，显示乙到丙。此时普通提交只会记录乙。

**自己试**　这次提交完成后，三处各写着什么？再看两种差异，哪一种还显示变化？若直接比较新提交和工作树呢？

<details>
<summary>核对思路</summary>

三处依次是乙、乙、丙。暂存区和新提交相同，`git diff --cached` 没有差异。`git diff` 仍显示乙到丙，`git diff HEAD` 此时也显示乙到丙。

</details>

**工作树已经改回原样，暂存区还藏着什么？**

展板初稿写着「九点开门」，你把它改成「十点开门」并暂存。后来同事取消了这次调整，你只把编辑器里的文件改回「九点开门」。现在用 `git diff HEAD` 比较最近一次提交和工作树，会看不到这行差异。两端确实一样，中间的暂存区却还保留着十点开门。

把两个较短的比较接起来看。`git diff --cached` 显示九点改成十点，`git diff` 显示十点又改回九点。两个方向的变化在端点比较里恰好抵消了。若此时进行普通提交，记录进去的依旧是十点。提交前应核对将要交付的暂存内容，工作树与最近提交相同并不能证明下一次提交没有变化。

## 接着练

- [提交图分支与合并](../../topics/Git、Linux、Shell%20与开发工具/提交图分支与合并.md)：Git提交历史与分支基础。不执行真实仓库改写

[做 M27 独立补练](../../知识体系补全/M16-M30.md#m27)　·　[同组下一课 #291](Brian%20Ward%20—%20How%20Linux%20Works,%203rd%20Edition（书单291）.md)

<a id="来源与边界"></a>
<details>
<summary>来源与边界</summary>

原书单 #289　Scott Chacon & Ben Straub — Pro Git, 2nd Edition。本课根据相关主题独立编写，无需原书。

原书单记有本机存档。仓库不附原文件。

- Pro Git, 2nd edition full book source　`../../../artifacts/source-books/Pro Git, 2nd edition full book source — Scott Chacon & Ben Straub.zip`

</details>
