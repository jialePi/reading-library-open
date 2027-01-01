# 引号放在赋值处和使用处，作用一样吗

小课 #290　·　[M14 Shell与开发工具](../../知识体系补全/30模块核心路线.md#m14)　·　[本模块小课](../../知识体系补全/书目使用指南.md#m14)

在 Bash 中，`name='red fox'` 存入七个字符，含空格，不含引号。想观察参数的边界，可先在 Bash 里定义 `show() { printf 'n=%s\n' "$#"; for x in "$@"; do printf '<%s>\n' "$x"; done; }`。第一行显示参数个数，随后每行用尖括号标出一个参数。

默认情况下，`show $name` 会收到 `red` 和 `fox` 两个参数。

`show "$name"` 用双引号保护展开结果，只收到一个参数 `red fox`。`show '$name'` 用单引号阻止展开，收到的是字面文本 `$name`。

**自己试**　`show "pet=$name" end` 和 `show pet=$name end` 各有几个参数？逐个写出值。

<details>
<summary>核对思路</summary>

第一条有两个，依次是 `pet=red fox`、`end`。第二条有三个，依次是 `pet=red`、`fox`、`end`。使用处的引号决定空格会不会分开两个参数。

</details>

**把引号也存进变量，能替代使用时的双引号吗？**

在 Bash 里令 `name='"blue whale"'`。最外层单引号告诉命令解释器，连里面那对双引号也要按普通字符存进去。先运行 `show $name`，假定仍用默认的分词设置。程序会收到两个参数，第一项是 `"blue`，第二项是 `whale"`。引号出现在展开后的值里，此时已经错过了解释器识别源命令中引号的那一步。

再运行 `show "$name"`，这回只收到一个参数，但开头和末尾的双引号仍然属于数据。若文件真正叫 `blue whale`，用这个参数去查就多了两个字符。排查传参错误时，先看参数个数，再看单项的实际内容。两次都只收到一个参数，仍可能是完全不同的名字。

## 接着练

- [引用展开与参数边界](../../topics/Shell与开发工具/引用展开与参数边界.md)：Bash引用与参数边界。正文定位和独立验证例子

[做 M14 独立补练](../../知识体系补全/M01-M15.md#m14)　·　[同组下一课 #297](Shotts%20—%20The%20Linux%20Command%20Line（书单297）.md)

<a id="来源与边界"></a>
<details>
<summary>来源与边界</summary>

原书单 #290　William Shotts — The Linux Command Line, 2nd Edition。本课根据相关主题独立编写，无需原书。

**相关记录**　[待核版次 #139](No%20Starch%20Press%20—%20The%20Linux%20Command%20Line,%202nd%20Edition（书单139）.md)　·　[待核版次 #297](Shotts%20—%20The%20Linux%20Command%20Line（书单297）.md)。

原书单记有本机存档。仓库不附原文件。PDF 页码按文件物理页计，可能与印刷页码不同。

- The Linux Command Line　`../../../artifacts/pdfs/The Linux Command Line — William Shotts.pdf`

</details>
