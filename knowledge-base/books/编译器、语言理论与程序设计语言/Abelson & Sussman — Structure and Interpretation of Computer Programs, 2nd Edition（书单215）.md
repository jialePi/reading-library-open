# 两个闭包怎样共享同一个计数

小课 #215　·　[M19 编译器、语言理论与程序设计语言](../../知识体系补全/30模块核心路线.md#m19)　·　[本模块小课](../../知识体系补全/书目使用指南.md#m19)

调用一次计数器工厂，建立一格变量 n，初值为 2。它返回两个闭包，`add()` 把 n 加 1 并返回新值，`read()` 只读取 n。画环境图时，从两个闭包各画一条箭头，指向同一格 n。

先调用 `add()`，格里的 2 变成 3，调用结果是 3。再调用 `read()`，沿另一条箭头也能读到 3。两个函数可以有各自的调用记录，却共同访问同一个可变绑定。

**自己试**　再调用一次工厂，得到第二组闭包。第一组继续调用一次 `add()`，第二组只调用 `read()`。此时两组分别读到什么？图中有几格 n？

<details>
<summary>核对思路</summary>

第一组读到 4，第二组读到 2。工厂每调用一次就建立一格新变量，共有两格 n。第一组的两条箭头指向第一格，第二组的两条箭头指向第二格。

</details>

**把读取函数留给同事，自己换一套计数器，双方还能同步吗？**

假设第一次调用工厂后，把第一组的读取函数交给同事。先连续调用两次第一组的加一函数，原来的格子从 2 变到 4。现在重新调用工厂，让手里的两个函数名分别指向第二组的加一和读取函数，再加一次。这次自己会读到 3，同事仍然读到 4。

在纸上先画出同事保存的那根箭头，再把自己手上的两根箭头擦掉重画。旧格子依旧有人通过函数访问，换掉两个变量保存的函数并不会让同事的箭头自动转向新格子。若需求是让所有人同时看到计数清零，需要让他们共同使用的那格计数发生变化，或者约定每一轮重新领取同一套函数。仅给新函数起同样的名字做不到这一点。

## 接着练

[做 M19 独立补练](../../知识体系补全/M16-M30.md#m19)　·　[同组下一课 #216](Harper%20—%20Practical%20Foundations%20for%20Programming%20Languages（书单216）.md)

<a id="来源与边界"></a>
<details>
<summary>来源与边界</summary>

原书单 #215　Abelson & Sussman — Structure and Interpretation of Computer Programs, 2nd Edition。本课根据相关主题独立编写，无需原书。

原书单记有本机存档。仓库不附原文件。

- Structure and Interpretation of Computer Programs web edition　`../../../artifacts/source-books/Structure and Interpretation of Computer Programs web edition — Abelson & Sussman.zip`

</details>
