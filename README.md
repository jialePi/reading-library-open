# ![Reading Library · 计算机科学自学库](.github/cover.svg)

[![CI](https://github.com/jialePi/reading-library-open/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/jialePi/reading-library-open/actions/workflows/ci.yml) [![macOS](https://github.com/jialePi/reading-library-open/actions/workflows/library-macos.yml/badge.svg?branch=main)](https://github.com/jialePi/reading-library-open/actions/workflows/library-macos.yml)

从一行学习记录开始写 Python，逐步练习处理文件、选择算法和验证结果。每次只选一道题，先写下预测，再用自己的程序检查。讲义、练习和参考解可以直接在 GitHub 阅读。

**[开始第 1 讲](knowledge-base/知识体系补全/编程第一步/01.md)**　·　[课程地图](knowledge-base/课程地图.md)　·　[项目源码课](knowledge-base/知识体系补全/项目源码课.md)　·　[在本机阅读](#在本机阅读)　·　[更新记录](CHANGELOG.md) · [贡献指南](CONTRIBUTING.md)

## 从哪里开始

**先试一题。** 早上读了 10 分钟，中午没读，晚上读了 25 分钟。`10,0,25` 和 `10,,25` 能算出相同的记录条数和总时长吗？

<details>
<summary>核对预测，再换一组输入</summary>

第一行有 3 条有效记录，共 35 分钟。第二行缺少中间一项，程序应报错，不能擅自补零。试试 `0,0,0` 和 `,0,0`，看你的规则是否仍成立。

想自己写出完整程序，打开[第一周独立验收](knowledge-base/topics/Python%20与数据科学/从输入到可验证的小程序.md#第-3-次-独立验收)。写完再对照[参考解](knowledge-base/answers/study_minutes.md)。

</details>

| 你现在想做什么 | 起点 | 做完后问自己 |
|---|---|---|
| 写第一个程序 | [从零开始 · 十个单元](knowledge-base/知识体系补全/启蒙.md) | 交换两条语句，哪一行先输出？ |
| 已会 Python，试着独立解题 | [字符串拆分自测](knowledge-base/知识体系补全/编程第一步/03.md#独立题) | 怎样保留开头和末尾的空项？ |
| 把程序用于一整份数据 | [读文件](knowledge-base/知识体系补全/G1.md) → [管理版本](knowledge-base/知识体系补全/G2.md) → [找最短路线](knowledge-base/知识体系补全/G3.md) | 别人能用同一组输入复现结果吗？ |
| 看算法怎样一步步运行 | [五个算法推演](阅读器指南.md#推演一个算法) · [知识地图](阅读器指南.md#用知识地图找下一题) | 链表反转前，为什么要先保存后继？ |
| 在讲义里练代码 | [从错例回到代码](阅读器指南.md#在讲义里写代码) · [八组错例与补读](knowledge-base/知识体系补全/从错例补读.md) | 第一次和预期不同的是哪一行？ |
| 看懂系统如何运行 | [调度、TCP 和事务](阅读器指南.md#推演系统行为) · [学习建议](阅读器指南.md#决定下一步练什么) | 改一处条件，原结论还成立吗？ |
| 对照仓库读源码 | [按项目选课](knowledge-base/知识体系补全/项目源码课.md) · [从零理解量化研究系统](knowledge-base/知识体系补全/量化研究/README.md) | 能从一根 K 线讲到一笔成交，再用费用和样本解释结论吗？ |
| 系统补基础 | [按目标选课](knowledge-base/课程地图.md#八个阶段) · [按作品选课](knowledge-base/知识体系补全/作品路线.md) | 换掉一个条件，原先的结论还成立吗？ |

已经会写统计器就可以直接读文件。喜欢按日历安排练习，可选[前四周路线](knowledge-base/零基础前四周学习路线.md)。学到一半回来，先查[今天学什么](knowledge-base/README.md)或[旧进度对照](knowledge-base/知识体系补全/升级对照.md)。

## 跟着专题路线练习

从 [M02](knowledge-base/知识体系补全/M02.md) 进入[数组遍历](knowledge-base/知识体系补全/算法推演/scan.md) → [双指针](knowledge-base/知识体系补全/算法推演/pair.md) → [滑动窗口](knowledge-base/知识体系补全/算法推演/window.md)。在阅读器首页打开「知识地图」，选择 M02 的「算法专题路线」，即可自测、查题和回看推演。

## 在本机阅读

[下载源码](https://github.com/jialePi/reading-library-open/archive/refs/heads/main.zip)并解压，在包含 `reader.py` 的目录里用 Python 3.11 或更新版本运行。需要安装 Python 时先看[第零课](knowledge-base/第零课.md)。可选的[本机隔离沙箱](阅读器指南.md#可选的本机隔离沙箱)支持 Python 3.12，网络隔离依赖 Linux 网络命名空间。Windows 和 macOS 用户请勿假定原生环境具备相同的隔离能力。

```sh
python3 reader.py
```

打开[本机阅读器](http://localhost:8765)，点「第 1 讲 · 输出记录」。把中午 0 分钟插入早晚两条记录之间，交换后两行，运行前先猜输出顺序。已经会写循环的读者可以点「动手写代码」，尝试统计 `10, 0, 25`。要停止服务，回到终端按 `Ctrl+C`。

<a id="前四周练习"></a>
<a id="不开浏览器也能读小课"></a>
<a id="选择目标与复测"></a>

[前四周练习](练习与项目.md#前四周练习) · [终端小课](练习与项目.md#不开浏览器也能读小课) · [选择目标与复测](练习与项目.md#选择目标与复测)

<a id="用-docker-阅读和测试"></a>
<a id="可选的本机助教"></a>

阅读器支持搜索、编程练习和错题复习。个人记录默认保存在本机。多设备同步默认关闭，启用前请阅读[进度与备份](knowledge-base/知识体系补全/进度同步.md)，确认同步目录或加密中继的配置。请勿将个人记录、备份或口令提交到仓库。[离线安装](阅读器指南.md#准备离线阅读) · [Docker](阅读器指南.md#用-docker-阅读和测试) · [可选的本机助教](阅读器指南.md#可选的本机助教)

## 从一个工程问题开始

[课程实验](knowledge-base/课程实验.md)从两组容易混淆的结果出发，沿着中间状态找出第一次分歧，再独立换条件重做。

<a id="带走一组练习"></a>

- 日报只说「分钟格式错误」，怎样[沿 Python 异常链找到第一条坏记录](knowledge-base/知识体系补全/工程实战/A01.md)？
- TCP 没丢字节，为什么[换个切分位置就读不出消息](knowledge-base/知识体系补全/工程实战/D01.md)？
- 两张明细表各自对账都正确，为什么[用 SQL 合并后多收了钱](knowledge-base/知识体系补全/工程实战/E01.md)？

[工程实战目录](knowledge-base/知识体系补全/工程实战/README.md) · [十五道选课题](knowledge-base/知识体系补全/实战选课指南.md) · [带走一组练习](练习与项目.md#带走一组练习)

## 用实例学一门课

[AI 开发路线](knowledge-base/AI开发路线.md)用九章串起两件事，估算一次模型计算要用多少资源，核对工具调用有没有越过授权。

在[分拣站](knowledge-base/知识体系补全/实例课/M07/01.md)，九成错单会亮灯。亮灯的包裹里，错单也占九成吗？先用两组数据手算，再独立[安排复核预算](knowledge-base/知识体系补全/实例课/M07/项目.md)。

<a id="一次只练一个知识点"></a>

[30 门实例课与项目](knowledge-base/知识体系补全/实例课/README.md) · [一次只练一个知识点](练习与项目.md#一次只练一个知识点) · [211 道迁移题](knowledge-base/迁移题/README.md)

## 进阶与查阅

[跨学科研读](knowledge-base/跨学科研读.md)用 10 讲对读 16 部作品。先试试[三张一致的截图算几份证据](knowledge-base/知识体系补全/跨学科研读/R01.md)，也可以从[研读书目索引](knowledge-base/研读书目索引.md)按书名找到出处和对应练习。

<a id="系统项目"></a>
<a id="数据建模项目"></a>
<a id="从实现到研究"></a>

| 方向 | 选一个项目 |
|---|---|
| 服务与数据 | [P1 阅读室预约](knowledge-base/知识体系补全/P1.md) · [P2 预测阅读时长](knowledge-base/知识体系补全/P2.md) |
| 语言与系统 | [P3 小语言](knowledge-base/知识体系补全/P3.md) · [P4 权限与回执](knowledge-base/知识体系补全/P4.md) |
| 交付实战 | [周五交什么？从借阅规则到发布决定](knowledge-base/项目交付.md) |
| 设计与决策 | [P5 设计答辩](knowledge-base/知识体系补全/P5.md) · [P6 受约束决策](knowledge-base/知识体系补全/P6.md) |

[练习与项目指南](练习与项目.md) · [研究训练](knowledge-base/知识体系补全/研究训练.md) · [主题索引](knowledge-base/全库主题导航.md) · [书目与来源](阅读器指南.md#书目与来源) · [维护检查](阅读器指南.md#维护检查)

## 使用与贡献

原创程序代码采用 [MIT 许可证](LICENSE)。讲义、练习、书目、数据与图像的授权范围另行核对，未明确授权的内容请先联系相应权利人。外部资源和排版组件见[第三方声明](THIRD_PARTY_NOTICES.md)。提交修改前请阅读[贡献指南](CONTRIBUTING.md)，报告安全问题请参阅[安全策略](SECURITY.md)。

## Reading Library in English

A Chinese-language computer science study guide with a local reader. Start with the [first Python lesson](knowledge-base/知识体系补全/编程第一步/01.md) or follow the [algorithm track](knowledge-base/知识体系补全/M02.md). Run `python reader.py` with Python 3.11 or later and open the local address printed in the terminal. Run `python verify_library.py` to check the collection. No account or personal book collection is required.
