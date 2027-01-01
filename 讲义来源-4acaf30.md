# 讲义来源与版次复核

[行动清单](讲义审视-9685e2f.md) · [本轮复核](讲义复核-4acaf30.md) · [上轮 11 份教材](讲义复核-36dc317.md#公开版核页)

## 增补核页

2026-12-19。以下是对 12 月 16 日记录的增补。保留原来的书号、讲义号和未核定位，复核结果以本节为准。下文的页码按 PDF 物理页计，从第一页起算，括号内另标书页。独立推导和实测另见[复证 A](knowledge-base/复证-A.md)、[复证 B](knowledge-base/复证-B.md)、[复证 C](knowledge-base/复证-C.md)。

### 34 个显式书号

此前能在公开版本定位相关正文的有 32 个。本轮核到 #230 第一版，合计 33 个。#202 只核到公开样章、预览和目录。上述计数只表示找到可核对的内容，存档文件与公开版本的逐字一致性另行判断。

**#230 · 第 24、25、134、141 篇**　[Burns，Designing Distributed Systems，微软发布的 PDF](https://azure.microsoft.com/mediahandler/files/resourcefiles/designing-distributed-systems/Designing_Distributed_Systems.pdf) 共 165 页，第 5 页标明第一版、2018 年 1 月，发行记录为 2018-01-19。第 74–78 页（书页 59–63）对应第 6 章。第 76 页的例子说明单个分片不可用会让部分用户的请求持续未命中。第 77 页明确建议分别在有缓存和无缓存时做负载测试。把全局平均命中率直接代入单个故障分片，会掩盖这批用户给后端带来的压力。另核第 61 页就绪检查、第 79 页超时和重试配置、第 81 页分片函数、第 88 页分发与汇总、第 126 页工作队列接口。第 79 页没有给出讲义的数值预算，容量和截止时间按题设另算。

**#202 · 第 118–122 篇**　Professional C++ 第 6 版的 [Wiley 样章](https://catalogimages.wiley.com/images/db/pdf/9781394193172.excerpt.pdf)第 5–6 页（书页 7–8）可查输出流示例。[出版方目录](https://catalogimages.wiley.com/images/db/pdf/9781394193172.toc.pdf)第 10、13、15、16、20、27 页可定位零法则、单一定义规则、流输入错误、清理、异常保证、容器和竞争条件，依次从书页 319、441、511、556、573、683、988 起。另读 [O’Reilly 公开预览](https://www.oreilly.com/library/view/professional-c-6th/9781394193172/)的第 1、7、9、11、13、14、18、26、27 章开头，核对资源管理、链接、流、容器、模板及线程等主题。**仍缺**元数据日期为 2024-02-13 的 EPUB（ISBN 9781394193189）。讲义记录的 OPS 文件和字符偏移不能由纸书目录确认。

### 补充来源中取得正文的五组

此前未取得正文的 12 组中，下面 5 组已读到相关段落。未标日期的本地草稿只能确认内容对应。其余 7 组中，第 175 篇现已核到同版作者发布的源码，仍缺原存档的逐字节核对。另 6 组缺指定正文。原定位保留在[首次登记表](#仍待核对的补充来源)。

|讲义序号|本次版本|核读范围与限制|
|---|---|---|
|11–13、15–17、192、195|#30 Mehlhorn、Sanders [作者分章包](https://people.mpi-inf.mpg.de/~mehlhorn/Toolbox.html)及[封面和目录](https://people.mpi-inf.mpg.de/~mehlhorn/ftp/Toolbox/CoverPrefaceTableOfContents.pdf)，日期为 2008-08-21|各文件分别计页。Sequences 1–2、10–11、16–17（59–60、68–69、74–75）讨论表示、均摊、双端队列。Introduction 7、16–17（25、34–35）对应模型和二分。HashTables 2–4、10–13（82–84、90–93）讨论链表、探查及向完美散列的过渡。SortedSequences 1–6（146–151）涉及旋转及多路树。PriorityQueues 3–6（129–132）讲堆，SortingAndSelection 10、18（108、116）核排序条件，MinimumSpanningTrees 6–8（222–224）核并查集。|
|59、81|Kochenderfer、Wheeler、Wray，[Algorithms for Decision Making](https://algorithmsbook.com/files/dm.pdf)，MIT Press 2022|219、628（197、606）说明收益上界。A* 最小代价问题中要证明的是剩余代价的下界，不能直接套用。401、403–405、408、420 涵盖状态不确定性、离散与近似滤波、过度自信。|
|123|Harper，[第 2 版缩略预览](https://www.cs.cmu.edu/~rwh/pfpl/abbrev.pdf)，2016|1–2 确认版次，51–53 核对类型判断，67–70 核对保持性、进展性及显式出错的边界。|
|146|[MITRE，2020 年 3 月版](https://attack.mitre.org/docs/ATTACK_Design_and_Philosophy_March_2020.pdf)|11、13–15 只用于核对防御分析的分类和描述范围。|
|203|Prince，[作者发布的 v5.0.3](https://github.com/udlbook/udlbook/releases/download/v5.0.3/UnderstandingDeepLearning_02_09_26_C.pdf)，正文日期为 2026-02-08|291–293 对抗生成，348–351、353 变分下界与重参数化，365、375–377 扩散过程。旧草稿日期不详。|

### 两组数据来源的版本缺口

- **第 165 篇**　[WRDS 原文件地址](https://wrds-www.wharton.upenn.edu/documents/396/CRSP_US_Stock_Indices_Data_Descriptions.pdf)此次返回 404，CRSP 旧站转至 Morningstar。已另核[三份 2026 年 7 月官方指南](knowledge-base/知识体系补全/按问题补读.md#return-fields)的回报字段及新旧口径。仍缺 WRDS 旧件与修订日期，不能视为同一份文件。
- **第 175 篇**　[DataCite 登记](https://api.datacite.org/dois/10.5281/zenodo.14902740)标明版本 0.1.0、许可 CC BY 4.0 及两份脚本路径。Kaye 等的 [GitHub 发布说明](https://github.com/EllaKaye/penguins-datasets-r/releases/tag/v0.1.0)明确指向 Zenodo 14902740。已按该标签核读下列源码。GitHub 下载包的 MD5 为 `f11498657d6d9f8a438437b197a51573`，与旧核读记录的 Zenodo 包 `38c3280aa6f6c294fec2c6246c220eb4` 不同。本次未取得旧包，不能由包指纹判断逐文件是否相同。

<a id="penguin-v010"></a>
#### 第 175 篇 · 原分组和预测结果

[练习](knowledge-base/topics/技术英语、论文与研究能力/研究报告的可复核实验清单.md#author-split) · [分离答案及逐行差异](knowledge-base/answers/企鹅留出名单.md) · [复算程序](knowledge-base/examples/research_penguins/author_split.py) · [自测](knowledge-base/tools/check_penguin_author_split.py)

|材料与位置|实际核对的内容|
|---|---|
|Gorman、Williams、Fraser（2014）[论文 PDF](https://journals.plos.org/plosone/article/file?id=10.1371/journal.pone.0090081&type=printable)第 4–7 页|第 4、5 页列训练及留出人数、性别编码和模型选择，第 6 页表 1 给出五行预测结果，第 7 页表 2 列模型平均参数与另算的体型指数。|
|Kaye 等（2025）v0.1.0 [数据脚本第 9–64 行](https://github.com/EllaKaye/penguins-datasets-r/blob/42932103400ae0bdf0a3fd7422345c815d247f62/data-raw/penguins.R#L9-L64)|依次合并 Adélie、Gentoo、Chinstrap。空串和句点性别改为缺失。训练分组另见下行，不能用文件行号代替物种内编号。|
|同版 [R 笔记第 69–160 行](https://github.com/EllaKaye/penguins-datasets-r/blob/42932103400ae0bdf0a3fd7422345c815d247f62/analysis/Gorman_2014_reproduction.Rmd#L69-L160)，另核第 199–217、259–289、319–368、404–444 行|先筛已知性别、完成产卵者核对总数，再依六份名单分组。核对 15 个候选、AICc、差值舍入、雌性概率门槛和模型平均。作者只复算表 2 的部分列，不含体型指数。|

2026-12-19，Linux x86_64、Python 3.12.14、NumPy 2.3.5。用固定 CSV 对照作者六份名单，298 个编号逐一相符。运行 `python3 knowledge-base/tools/check_penguin_author_split.py`，45 个模型中五行入选，留出正确率与论文全部吻合。与论文显示值相比，两处伪 R² 和两项平均截距有差异。本库结果与作者笔记所列相应值一致。交换同一物种、同季、同性别的两只后，LD 模型由 17/18 变为 18/18，证明匹配分母不足以确认分组。这是有意构造的反例。未重跑原始 R 环境。

### 五组仍缺指定原文的补充核查

以下序号指讲义。保留原有版次与物理页号作定位。下面另列能重读的依据及限制，不能据此勾选原书页码已核。

|讲义|本次核到的版本或材料|能支持什么、还缺什么|
|---|---|---|
|2、4–7、176–178、181、183–186、188|[Gustedt 作者页](https://gustedt.gitlabpages.inria.fr/modern-c/)将 C23 公开修订本日期列为 2024-10-15。[作者配套代码](https://gustedt.gitlabpages.inria.fr/modern-c/modernC-code.zip) README 标 C23 edition, Manning, 2024。|核读 cat.c 的分块读行循环和 fibonacci.c 的终止分支。前者没有用 ferror 区分读错，后者 n 小于 3 返回 1，不宜据此另定 F(0)。HAL 未取得正文。语言规则可另核作者所引 [WG14 N3220 工作草案](https://www.open-std.org/JTC1/SC22/WG14/www/docs/n3220.pdf) §5.1.1.2 翻译、§6.2.1–2 与 §6.2.4 作用域、链接和存储期、§6.3.1.8 算术转换、§6.5.1 求值顺序、§6.5.3.2–3 下标和调用、§6.5.7 指针运算、§6.7.3.2 布局、§6.10.5 宏、§7.23.10.2–3 文件状态、§7.24.1.7 整数转换、§7.24.3 分配和 §7.24.5.2 排序比较。|
|47|Nocedal、Wright [第 2 版目录](https://users.iems.northwestern.edu/~nocedal/book/toc.html)和[原作者勘误](https://users.iems.northwestern.edu/~nocedal/book/errata2.pdf)确认 2006 年 8 月版，勘误更新于 2008-05-27。|目录将局部极小判别列在书页 14，两种策略列在 19。第 12.4 节始于 323，Farkas 引理始于 326，定理 12.1 的证明列在 **329**。勘误 55 将书页 328 第 6 行第二式的 2t 改为 2α，56 另改 329 页式 (12.51)。不能只凭物理页 350 就认定书页 328 是完整 LICQ 证明。另核 [Boyd 与 Vandenberghe](https://web.stanford.edu/~boyd/cvxbook/bv_cvxbook.pdf) §4.2.3、§5.5.3 和算法 9.1–9.2，支持可微凸问题的一阶判别、凸问题的 KKT 条件和回溯线搜索，Slater 条件与 LICQ 要分别陈述。|
|123、127–128|[Cooper 的书目页](https://keith.rice.edu/publications-2/books-and-book-chapters/)仍把第 3 版列为筹备中，不能核对 2023 年版书页。|另核 Cornell 课程的[词法单元](https://www.cs.cornell.edu/courses/cs4120/2022sp/notes/lexing/)、[文法与推导](https://www.cs.cornell.edu/courses/cs4120/2022sp/notes/grammars/)、[SSA 的 ϕ 节点](https://www.cs.cornell.edu/courses/cs6120/2023fa/lesson/6/)、[活跃变量](https://www.cs.cornell.edu/courses/cs4120/2022sp/notes/livevar/)和[寄存器分配](https://www.cs.cornell.edu/courses/cs4120/2022sp/notes/regalloc/)。分别支持按入边选择 ϕ 值、后继入口集合取并、干涉图与溢出。|
|166–169、171|[Kissell 本人机构的著作表](https://www.kissellresearch.com/about-us)列该书为 2013 年、Elsevier/Academic Press。与讲义记的 2014 年存在日期差异，未核原件前保留双方记录。|作者机构的[交易前](https://www.kissellresearch.com/general-9-1)与[交易后](https://www.kissellresearch.com/general-9-2)资料分别说明交易成本与时机风险取舍，以及 Arrival、VWAP 等执行基准。另核 [SEC 订单类型](https://www.investor.gov/introduction-investing/general-resources/news-alerts/alerts-bulletins/investor-bulletins-14)和 [CME 撮合规则概述](https://www.cmegroup.com/education/matching-algorithm-overview)，限价不保证成交，FIFO 只是可选撮合规则之一。[Boyd 等，§4.1–4.2](https://web.stanford.edu/~boyd/papers/pdf/cvx_portfolio.pdf)的书页 23–29 同时解释成本、协方差及因子风险。|
|205–206|未取得 Enderton 第 2 版 §2.5。可直接核查 [Open Logic Text 完整版](https://builds.openlogicproject.org/open-logic-complete.pdf)，所读构建为 17052d6（2026-11-30），后续构建编号可能变化。|§18.1 说明有限推导的机械检查。定理 22.36 用归纳证明可靠性，定理 23.20 及推论 23.21 给出模型构造和语义后承到可导性的方向，定理 23.23 给出紧致性的两种表述。若语言和前提有效可枚举，按阶段枚举有限前提及有界长推导可半判定可证性。某一轮找不到证明，不能推出不可证。|

## 本轮按问题补读

[四组阅读入口与章节位置](knowledge-base/知识体系补全/按问题补读.md)　·　[分离题解](knowledge-base/answers/按问题补读.md)　·　[离线复算](knowledge-base/tools/check_reading_gaps.py)

本次核过下列原文的指定段落。表中旧书号用于标明关联课，新增材料没有替换旧编号。四个算例、证明及变式都是独立编写。以下“已复算”指算例和数值边界，有限枚举不能替代一般证明。

|讲义与补读资料|依据和限制|本轮已复算|
|---|---|---|
|[15 · M02](knowledge-base/知识体系补全/按问题补读.md#probe-cost)，#30|Morin 0.1Gβ 第 120–123 页（108–111）支持三种槽位与重建规则。#30 用移动元素修补空洞，未把固定容量的算式归给任一原书。|逐格探测与分段计数在 1 至 7 格的全部 3280 种槽位形态下相符，含无空格情形。重建前后均值为 2 和 11/7。|
|[45 · M07](knowledge-base/知识体系补全/按问题补读.md#holm)，#74|#74 书页 567 给出 Bonferroni。R 4.5.2 的 stats 帮助原稿第 28–47 行及源程序第 38–46 行支持 Holm 所控错误率、前缀最大值和下标还原。未运行 R。|Python 有理数逐步拒绝法和调整值法一致，含相等、恰达阈值及截到 1。五项变式只拒绝 E、B。|
|[57 · M10](knowledge-base/知识体系补全/按问题补读.md#assignment)，#88|Cochrane 手册第 8 章 §8.2.2、§8.5.1 与第 10 章 §10.12.3 支持按原分配分析及缺失结果敏感性。两章的版次分别为 6.5、6.5.1。未取得 #88 正文，未作真实部署。|枚举两组未知成功人数，等人数例差值最小 −1、最大 3 个百分点。变式最小 −1.25、最大 8 个百分点。至少找回两条指定失败记录才严格领先。|
|[165 · M29](knowledge-base/知识体系补全/按问题补读.md#return-fields)，#307|CRSP 2026 年 7 月 FIZ 字段说明第 171、174 页，CIZ 指南第 17 页及 FIZ/SIZ 到 CIZ 对照指南第 7、12 页。未取得 #307 正文，也未确认原 WRDS 文件。|按现金、股数及分日复合复算，月末价分别取 99、90、81 时两种再投资口径的差值依次为 1、0、−1 个百分点。未核实盘行情。|

四段 Python 示例与各一次改值重跑均符合手算。从仓库根目录运行 `python3 knowledge-base/tools/check_reading_gaps.py` 可另行复算题目并核对编号和内部链接。阅读器在 360 和 1440 像素宽度各走过四条路径，依次搜索补读页、打开原书小课、返回、进入讲义、打开答案和重做。未把机器复算列作真人口答或原平台操作。#202 仍缺指定 EPUB，另七组旧材料保留上面的版次缺口。

## 2026-12-16 首次登记

2026-12-16。书名前的 # 是书单编号，表内的讲义序号沿用原清单。**页码默认是 PDF 物理页**，从文件第一页计数。分章文件另起。网页和源码按章节查找，历史字符偏移只适用于当时的副本。这里只记录本轮看到的版本和能支持的论断，未将任何电子书上传到仓库。

## 讲义里的编号链接

逐篇提取形如 `[#数字]` 的书目链接，共 63 处、34 个编号。下面列出每个编号对应的讲义。12 个编号已有上轮记录，本次补查了另 22 个编号。合计 32 个编号能在公开版本定位相关内容，#202、#230 缺少原文。相同著作出现在多个编号下时分别保留。定位到章节不等于确认每个存档的版本、每处页码或读完全书。

|书目编号|直接链接所在讲义|核对位置和判断|
|---|---|---|
|#21|8、9、18|[Erickson 2019](https://jeffe.cs.illinois.edu/teaching/algorithms/book/Algorithms-JeffE.pdf) 见上轮。另核 10、14、19、23、58、194、196、197 的背景。44–46 递归与排序，94–96 回溯，116–119 动态规划，248–249 DFS 与环，302–304、309–310 最短路，349–350 残量与割，412 团与点覆盖。|
|#36|18、21|[Laaksonen 2018 草稿](https://cses.fi/book/book.pdf) 见上轮。另核 10 的第 75 页动态规划，20 的 31–33、94–96 复杂度与区间，21 的 96–99 区间结构，22 的 211–213 最大公因数及逆元。|
|#47、#52|各 27、40|MIT 2018 修订版共用一份。包括 30–33 的补充定位见上轮。|
|#57|35|Axler 第 4 版，含 34、36、38 的补充定位见上轮。|
|#58|68|Deisenroth 等 2024 草稿见上轮。CS224N 课件单列。|
|#61|47–50|Boyd、Vandenberghe 第七次校印，凸性、对偶及回溯见上轮。|
|#66|198、200|BDA 第 3 版，另含 43、44、63 的背景，见上轮。|
|#67、#78|各 51、199|[Murphy 2025-04-18](https://github.com/probml/pml-book/releases/download/2025-04-18/book1.pdf) 75 / 书页 45 的 §2.3、式 2.51–2.53 是贝叶斯更新。338–340 / 308–310 讨论投影与近端方法。另核 41–43 的 63–66、97、102 和 64 的 450，分别支持概率、变量变换、分布及校准背景。|
|#70|37|[VMLS](https://web.stanford.edu/~boyd/vmls/vmls.pdf) 见上轮。补查 34 的 13–14、162–164、187–189、217–219，分别是向量、线性方程、矩阵乘法、求解。37 的 241–242 转入几何解释及 QR。39 的 33 讲运算量。|
|#74|45、46、62–65|ISLP Python 版，阈值与验证集的页码修订见上轮。|
|#75|52–54|[MacKay](https://www.inference.org.uk/itprnn/book.pdf) 第 2 页标 Version 7.2，第四次印次，2005-03-28。46 / 34 是 KL 定义，106–107、109 / 94–95、97 支持可解码、码长和熵下界，162–164 / 150–152 涉及容量。未据第 108 页图形作判断。|
|#81|55、56|[Bishop 2006](https://www.microsoft.com/en-us/research/wp-content/uploads/2006/01/Bishop-Pattern-Recognition-and-Machine-Learning-2006.pdf) 312–313、315 支持核、对偶与半正定条件。444–445、453、455–456、471–472 是聚类、混合似然、责任度更新与 EM。印刷页分别小 20。|
|#83|62|[Shalev-Shwartz、Ben-David 2014](https://www.cs.huji.ac.il/~shais/UnderstandingMachineLearning/understanding-machine-learning-theory-algorithms.pdf) 54–56 页的统一收敛、ERM 比较及 Hoeffding 界可定位。使用界时要保留独立同分布等条件。|
|#93|69–72|[优化](https://www.deeplearningbook.org/contents/optimization.html)中的小批量、动量、初始化，[卷积](https://www.deeplearningbook.org/contents/convnets.html)中的参数共享与等变，[循环网络](https://www.deeplearningbook.org/contents/rnn.html)中的时间反传、teacher forcing 和 LSTM 均可定位。另核 157 的[第 11 章](https://www.deeplearningbook.org/contents/guidelines.html)。不沿用本地字符偏移。|
|#95|70|[v1.0.3 FULL](https://github.com/d2l-ai/d2l-en/releases/tag/v1.0.3) 生成于 2023-08-18 UTC。207–212、216–220、226–229、229–232 和第 5 章内容相符。未确认存档同一文件。[第二版 2026.12.02](https://d2l.ai/d2l-en.pdf) 对应第 4 章，§4.1、4.2、4.4、4.5 从 275、283、298、306 起。|
|#96|66、73–76、201|SLP 第 3 版 2026-08-19 草稿，含 202 的背景与 top-p 定位见上轮。|
|#119|77、80|Sutton 与 Barto 第 2 版，含 78、79 的更新规则见上轮。|
|#129|86|[OSTEP 分章版](https://pages.cs.wisc.edu/~remzi/OSTEP/) 的 [vm-complete](https://pages.cs.wisc.edu/~remzi/OSTEP/vm-complete.pdf) 第 9 页展示历史 32 位布局。另核 85、87、89 的 cpu-mechanisms 3、7–8，cpu-sched 2、7–8，threads-cv 3、8，threads-bugs 9，file-implementation 4、5、8 和 file-journaling 6、8–9。88 另列的章节包未逐章通读。|
|#144|207|[Bartlett 书本版](https://download.savannah.gnu.org/releases/pgubook/ProgrammingGroundUp-1-0-booksize.pdf) 59 / 53 有第 4 章 C 调用约定标题。另查 83 的 60–63 栈帧、参数和局部变量。限教材所用 32 位 x86。|
|#152|101|[Beej v3.3.3](https://beej.us/guide/bgnet/pdf/bgnet_usl_c_1.pdf) 2026-10-15，§7.4、§7.6 从 64、79 起，旧 73 不通用。另核 104 的 §5.7、§7.1–7.4，见 33、48–49、56、63–64。95 所列 22–29 在此版横跨第 4、5 章，历史版本未确认。|
|#174|111|PostgreSQL 18.7 [A4](https://www.postgresql.org/files/documentation/pdf/18/postgresql-18-A4.pdf) 556–557 / 517–518 与[美版](https://www.postgresql.org/files/documentation/pdf/18/postgresql-18-US.pdf) 589–590 / 548–549 是同一[事务隔离小节](https://www.postgresql.org/docs/18/transaction-iso.html#XACT-SERIALIZABLE)。A4 原引用 557 正确。另核 107、108、110、112 的 A4 89、261、569–570、576–577、584–587、943–946，依次涉及 SQL 语法、函数、执行计划、统计和 WAL。|
|#175|115|Rust Book 在线版[借用](https://doc.rust-lang.org/book/ch04-02-references-and-borrowing.html)与[生命周期](https://doc.rust-lang.org/book/ch10-03-lifetime-syntax.html)可定位。另核 114、116、117 对应 §1.2、9.2、12.2、12.3、12.6 和 [18.2](https://doc.rust-lang.org/book/ch18-02-trait-objects.html)。源码提交与行号未核。|
|#202|118|**未核**。Professional C++ 第 6 版，讲义记 Wiley EPUB 元数据日期 2024-02-13。未取得匹配的 EPUB。118–122 的 OPS 章节与片段保留历史记录。运行 C++ 示例不能核实书页。|
|#206、#213|各 123|[Parsing Expressions](https://craftinginterpreters.com/parsing-expressions.html) 支持歧义、优先级、递归下降。另核 124、128 的[静态绑定](https://craftinginterpreters.com/resolving-and-binding.html)、[调用帧](https://craftinginterpreters.com/calls-and-functions.html)、[可达性与根](https://craftinginterpreters.com/garbage-collection.html)。两条书目共用官网，未核归档字符偏移。|
|#227|129|[剑桥 2021–22](https://www.cl.cam.ac.uk/teaching/2122/ConcDisSys/dist-sys-notes.pdf) 48 有 Idempotence，[2024–25](https://www.cl.cam.ac.uk/teaching/2425/ConcDisSys/dist-sys-notes.pdf) 移至 51–52。前一版另查 130–133、163 对应 18–19、34–39、48–49、51–52、60–62、64–69、72、75–76 的故障模型、时钟、复制、Raft、提交及一致性。|
|#230|24、25|**未核**。Burns 第 1 版，存档记 2018 年 1 月，原 74–78 / 59–63 第 6 章。未取到可核原件。25、134、141 另引的 61、79、81、88、126 同样保留未核。容量模型按题设另算。|
|#241|137|Google 官网[代码审查](https://abseil.io/resources/swe-book/html/ch09.html)、[持续集成](https://abseil.io/resources/swe-book/html/ch23.html)、[持续交付](https://abseil.io/resources/swe-book/html/ch24.html)可定位。另核 136 的[单元测试](https://abseil.io/resources/swe-book/html/ch12.html)、138 的第 9 章。未核本地包的字符位置。|
|#260|151|[Anderson 第 3 版分章本](https://www.cl.cam.ac.uk/~rja14/book.html)，第 4 章 18–20 / 印刷 136–138 讨论密钥管理，第 5 章 37–40 / 181–184 为哈希和 HMAC。另对照 142、149–150、152–153 的印刷 19、180、190–191、234–238。物理页不能跨合订本和分章本通用。|
|#273|144|[OWASP 指南版本页](https://github.com/OWASP/wstg/releases/tag/v4.2) PDF 封面为 v4.2。核对 175、183、196、202、208 的章节标题及版本，另查 142、143、145 对应 13、22、27–29、34–36、219、225、236 的定位。仅核书目，未做外部测试。|
|#289|159|[Pro Git 第 2 版源码](https://github.com/progit/progit2/tree/main/book)列出的 9 个文件均可找到。remotes 第 109–156 行含抓取与拉取，basic-branching-and-merging 185–247 含合并冲突，remote-branches 60–87 和 212–218 分别见推送、拉取，advanced-merging 110–132、529–583 涉及中止与撤回。main 会变动，未确认同一提交。|
|#330|174|[Koopman 1997](https://users.ece.cmu.edu/~koopman/essays/abstract.html) 的摘要清单含动机、问题、方法、结果与结论。175 所指的同篇清单与注意事项可查，未比较本机抓取长度。|

## 其他来源

另查正文点名的材料。只列实际引用、章节或有定位的来源。一般网页、纯推荐、未读书目和其他同名版本不在下面的计数中。

### 补充来源的公开版核对

另列 41 组引用，按来源和讲义合并计数。其中 29 组在 52 份公开材料中核到了相关正文，包括 19 份 PDF 和 33 份源码或在线材料。只核到部分章节的组仍在结果栏列出缺口。其余 12 组未核到正文。物理页从 PDF 第 1 页算起，分章文件分别计页。源码按原始文件数行和字符，分支链接与在线章节可能更新。

|讲义序号|本次核对的版本|核对结果与边界|
|---|---|---|
|24|[MIT 6.02 第 17 章](https://web.mit.edu/6.02/www/f2011/handouts/17.pdf)，2011 年秋，11 月 27 日修订|§17.4.1 从 14 开始。15 的式 17.1 说明稳定队列中平均数量、到达率与平均等待时间的关系，16 给出按时间求平均的推导。|
|26、131|Takada [《Distributed Systems for Fun and Profit》](https://book.mixu.net/distsys/single-page.html)，在线单页本|26 的第 1 章分片与复制小节解释数据分布、局部性及一致性代价。131 的第 2 章可定位 CAP 和强一致、客户端一致、最终一致等概念。分章电子书的字符偏移未核。|
|27、29|#51 Hammack [《Book of Proof》](https://richardhammack.github.io/BookOfProof/Main.pdf)，第 3 版，版权页标 3.4|27 的集合与运算见 15–17、30–32。235–236 引入函数，定义域、陪域与像的定义应补看 237（书页 225），240–241 为单射与满射。29 的直接、逆否、反证和归纳证明分别见 130、140、150、194。|
|34|MIT 18.06SC，[《Elimination with Matrices》](https://ocw.mit.edu/courses/18-06sc-linear-algebra-fall-2011/0903b4b404284cd14b66ecccea103fd4_MIT18_06SCF11_Ses1.2sum.pdf)，2011 年秋|1 讲逐行消元、上三角方程与回代，2 说明零主元换行以及矩阵形式的行操作。课程资料与 Strang 第 6 版教材分开计。|
|42|Sheffield，[MIT 18.175 第 9 讲](https://ocw.mit.edu/courses/18-175-theory-of-probability-spring-2014/4e8a2305c745bd5a82a5f15cf8bcb8bb_MIT18_175S14_Lecture9.pdf)，2014 年春|9 给出独立同分布情形的强大数定律和几乎处处收敛结论。11 的一般证明使用一阶绝对矩有限，10 的四阶矩条件只用于简化证明。|
|44、63、175|Gorman、Williams、Fraser [企鹅研究论文](https://journals.plos.org/plosone/article/file?id=10.1371/journal.pone.0090081&type=printable)，PLOS ONE 9(3)，2014，e90081|共 14 页。44 的巢、岛屿及三个繁殖季见 2。63、175 的样本筛选、分子性别判定与建模子集见 4，三种成体数为 152、68、124。结果从 5 开始，表 1 在 6，表 2 在 7，讨论从 8 开始。第 6 页提到表 2，表体另在下一页。|
|57|Breck 等 [《The ML Test Score》](https://storage.googleapis.com/gweb-research2023-media/pubtools/4156.pdf)，IEEE 2017|5 的 Infra 6、7 涉及小范围试运行与回滚，6 继续讨论回滚和监测，含训练与服务特征一致性。|
|58|UC Berkeley [CS188 Note 2](https://inst.eecs.berkeley.edu/~cs188/fa22/assets/notes/cs188-fa22-note02.pdf)，2022 年秋|5 说明图搜索关闭已访问状态时的风险，6 给出一致性条件及 A* 图搜索最优性论证，7 继续举例。此处只核课程讲义。|
|61|Poole、Mackworth [《Planning》](https://artint.info/slides/ch08/planning.pdf)，2010 年第 8.1 讲|2 说明确定性与已知状态，5 说明动作前提和效果，10 给出 STRIPS 中未改变的基本特征保持原值的约定，13–14 定义计划及前向搜索。|
|68|Stanford [CS224N Lecture 3](https://web.stanford.edu/class/cs224n/slides_w26/cs224n-2026-lecture03-neuralnets.pdf)，2026 年冬|封面为 Neural Network Foundations，PDF 生成于 2026-01-13。56 讲反向传播中的链式法则及复用已计算的导数，计算图从 57 开始。|
|90|《Linux Device Drivers》第 3 版，2005，[第 10 章](https://static.lwn.net/images/pdf/LDD3/ch10.pdf)、[第 15 章](https://static.lwn.net/images/pdf/LDD3/ch15.pdf)|第 10 章 12、18、20、27 对应书页 269、275、277、284，可定位中断上下文、延后处理和共享数据同步。第 15 章 35–37 对应书页 446–448，可定位 DMA 地址、映射分类及方向。旧接口只支持历史背景。|
|91–93、160–161|Shotts [《The Linux Command Line》](https://sourceforge.net/projects/linuxcommand/files/TLCL/25.12/TLCL-25.12A.pdf/download)，第七互联网版 25.12A|发布记录标 2026-07-18，以下正文印刷页为物理页减 24。91 引号见 103–105。92 重定向见 84，管道与子 shell 见 460–461。93 批处理和 NUL 见 267–269，锚点、正则语法、去重和分隔符见 295、302、325、329。160 日志、进程与用量见 47、92、138–150、225–226、318、434。161 配置、编辑、差异和文本变换见 167–171、175–180、337–351。|
|95、100、102–103、105、212|Bonaventure [Computer Networking](https://www.computer-networking.info/_downloads/d2fa2bcdefb52011ae73bffe908ba250/CNP3-2021.pdf)，Release 2021|95 的 DNS、HTTP、TCP 和跟踪示例分别见 134–137、149–155 与 159–160、187–191、316–317。100 的链路层、无线退避、以太网和术语见 36、100–101、259、393。102 的检错和可靠传输见 16–17、19–20、23–28，25–26 只核图题。103 的反馈及 AIMD 见 108、110、112。105 的条件请求见 153–154。212 的链路状态分发见 51–52。|
|107、156–158|《Python Data Science Handbook》，作者仓库提交 d662314。107 引 [03.07](https://raw.githubusercontent.com/jakevdp/PythonDataScienceHandbook/d66231454ef753818dc9213c9b5942e067266966/notebooks/03.07-Merge-and-Join.ipynb)、[03.08](https://raw.githubusercontent.com/jakevdp/PythonDataScienceHandbook/d66231454ef753818dc9213c9b5942e067266966/notebooks/03.08-Aggregation-and-Grouping.ipynb)、[03.11](https://raw.githubusercontent.com/jakevdp/PythonDataScienceHandbook/d66231454ef753818dc9213c9b5942e067266966/notebooks/03.11-Working-with-Time-Series.ipynb)。156 引 [02.02](https://raw.githubusercontent.com/jakevdp/PythonDataScienceHandbook/d66231454ef753818dc9213c9b5942e067266966/notebooks/02.02-The-Basics-Of-NumPy-Arrays.ipynb)、[02.05](https://raw.githubusercontent.com/jakevdp/PythonDataScienceHandbook/d66231454ef753818dc9213c9b5942e067266966/notebooks/02.05-Computation-on-arrays-broadcasting.ipynb)、[02.06](https://raw.githubusercontent.com/jakevdp/PythonDataScienceHandbook/d66231454ef753818dc9213c9b5942e067266966/notebooks/02.06-Boolean-Arrays-and-Masks.ipynb)、[03.04](https://raw.githubusercontent.com/jakevdp/PythonDataScienceHandbook/d66231454ef753818dc9213c9b5942e067266966/notebooks/03.04-Missing-Values.ipynb)。157 引 [05.03](https://raw.githubusercontent.com/jakevdp/PythonDataScienceHandbook/d66231454ef753818dc9213c9b5942e067266966/notebooks/05.03-Hyperparameters-and-Model-Validation.ipynb)、[05.04](https://raw.githubusercontent.com/jakevdp/PythonDataScienceHandbook/d66231454ef753818dc9213c9b5942e067266966/notebooks/05.04-Feature-Engineering.ipynb)。158 引 [01.07](https://raw.githubusercontent.com/jakevdp/PythonDataScienceHandbook/d66231454ef753818dc9213c9b5942e067266966/notebooks/01.07-Timing-and-Profiling.ipynb)、[03.12](https://raw.githubusercontent.com/jakevdp/PythonDataScienceHandbook/d66231454ef753818dc9213c9b5942e067266966/notebooks/03.12-Performance-Eval-and-Query.ipynb)。|以下按文件顺序列单元号，从 1 起含文字和代码。107 的连接基数与键见 5、19–22，分组与变换见 24–25、56–57，时间索引与重采样见 30、70。156 的视图与复制见 48、56，广播见 17，布尔掩码见 48，缺失值表示见 3、6、14、24。157 的保留集、交叉验证与管道见 13、16、30，填补及流水线见 33、39–43。158 的计时与剖析见 3、15、21、26，临时数组与内存开销见 57–63。核的是 `notebooks/*.ipynb`，与讲义所记第 2 版 `notebooks_v2/*.md` 的文件对应关系未核，未执行代码。|
|108、112|《Database System Concepts》第 7 版课件，[第 7 章](https://www.db-book.com/slides-dir/PDF-dir/ch7.pdf)、[第 19 章](https://www.db-book.com/slides-dir/PDF-dir/ch19.pdf)|108 的第 7 章 6、9–22 包含无损分解、函数依赖、键、依赖保持及 BCNF。12 定义依赖集闭包，属性闭包算法和用途另见 39–41（页脚 7.43–7.45）。112 的第 19 章 12–18 讲日志、提交、撤销及重做，Steal 与 No-Force 的明确定义见 32。|
|109|[《Readings in Database Systems》](http://www.redbook.io/pdf/redbook-5th-edition.pdf)，2015 年第 5 版|28（书页 27）在在线聚合取样的语境中提及 B 树。讲义将其排除在 LSM 的直接证据之外，范围恰当。|
|114|Rust API Guidelines，[dependability.md](https://raw.githubusercontent.com/rust-lang/api-guidelines/master/src/dependability.md)，master|原始文件 2997 字符，与讲义所列长度相符。第 5 行起是参数校验，77、89 行起讨论析构错误与阻塞。另引的贡献说明未核。|
|125–126|Software Foundations，lf-current 的 [IndProp.v](https://softwarefoundations.cis.upenn.edu/lf-current/IndProp.v) 和 [Imp.v](https://softwarefoundations.cis.upenn.edu/lf-current/Imp.v)|两文件末标 2026-08-24，未能确认与历史 7.1 版逐字相同。125、126 的 Collatz 规则与有限推导见 IndProp 第 89–134 行，形式定义从 140 行起。126 的算术语法、求值和去零优化分别从 Imp 第 50、133、168 行起，正确性定理在 192 行，超出原引前 6500 字符。|
|135|《Architecture Patterns with Python》在线版，[第 2 章](https://www.cosmicpython.com/book/chapter_02_repository.html)、[第 4 章](https://www.cosmicpython.com/book/chapter_04_service_layer.html)、[第 6 章](https://www.cosmicpython.com/book/chapter_06_uow.html)|第 2 章用仓储抽象隔离存储依赖，第 4 章用服务层编排流程并用替身测试，第 6 章说明工作单元与提交、回滚。原引第 5 章及《Test-Driven Development with Python》第 1 章、附录 IX 未核，源码提交未固定。|
|140|《Game Programming Patterns》，作者站 [Observer](https://gameprogrammingpatterns.com/observer.html)、[Component](https://gameprogrammingpatterns.com/component.html)、[State](https://gameprogrammingpatterns.com/state.html)|三个章节前段可分别定位成就通知、输入与物理及图形职责拆分、多个状态标志引起的冲突。历史 HTML 存档的抓取日期未核。|
|163|《Mastering Bitcoin》第 3 版首印标签 third_edition_print1，[第 6 章](https://raw.githubusercontent.com/bitcoinbook/bitcoinbook/third_edition_print1/ch06_transactions.adoc)、[第 12 章](https://raw.githubusercontent.com/bitcoinbook/bitcoinbook/third_edition_print1/ch12_mining.adoc)|第 6 章 295–329 行涉及未花费输出及冲突交易。第 12 章 1166–1208 行讲有效链的累计工作量和重组，1487–1522 行涉及确认与不可逆交付风险。两文件与本轮 develop 同名文件逐字节相同。另引 README 和第 7、8、9、11 章未核。|
|164|《Mastering Ethereum》develop 分支，[第 6 章](https://raw.githubusercontent.com/ethereumbook/ethereumbook/develop/src/chapter_6.md)、[第 7 章](https://raw.githubusercontent.com/ethereumbook/ethereumbook/develop/src/chapter_7.md)|第 6 章第 7、197、395 行起分别讨论交易结构、nonce 和 gas，416 行起另讲基础费和优先费。第 7 章第 35、837 行起讨论合约生命周期和执行错误。当前源码与原引快照的版本对应未核。|
|167|Jansen《Machine Learning for Algorithmic Trading》第 2 版，[出版社配套第 8 章说明](https://raw.githubusercontent.com/PacktPublishing/Machine-Learning-for-Algorithmic-Trading-Second-Edition/master/08_ml4t_workflow/README.md)|第 53–71 行覆盖前瞻和幸存者偏差、盯市、交易时点与多次试验，第 93 行起说明模拟流程。该文件与作者 second-edition 分支同名文件逐字节相同。作者当前 main 分支的第 8 章主题已变。|
|167–168、170|[SEC IA-5653 最终规则](https://www.sec.gov/files/rules/final/2020/ia-5653.pdf)，[Cox、Ross、Rubinstein 二叉树论文](https://bpb-us-w2.wpmucdn.com/u.osu.edu/dist/7/36891/files/2017/07/CRR79-1yy8av8.pdf)，1979 年 7 月修订稿|167 引用的规则文本标 2021-05-04 生效，204、411、415 涉及回测与假设业绩的定义、假设及限制，未核后续修订。170 的论文 5–7 给出一期复制、无套利定价与风险中性解释。168 的 Ledoit–Wolf 论文 ole1a.pdf 未取得正文。|
|178、183、185|[C11 委员会草案 N1570](https://www.open-std.org/jtc1/sc22/wg14/www/docs/n1570.pdf)，2011-04-12|178 的 §7.21.8.1–2 在 353–354，读写返回完成的元素数。183 的 §7.22.5.2 在 373–374，比较结果用符号表达，相等项次序无保证。185 的 §6.3.1.1、§6.3.1.3、§6.3.1.8 在 68–71。仅核这份草案。|
|189|Async Rust Book，master 的 [02_future.md](https://raw.githubusercontent.com/rust-lang/async-book/master/src/02_execution/02_future.md) 与 [03_wakeups.md](https://raw.githubusercontent.com/rust-lang/async-book/master/src/02_execution/03_wakeups.md)|原始文件分别 3701、2433 字符，与讲义相符。前者第 12–27、64–72 行涉及 poll、Pending 与 Pin，后者第 5–18 行引入 Waker。另引的清理提纲未核。|
|190|Rustonomicon，master 的 [安全契约](https://raw.githubusercontent.com/rust-lang/nomicon/master/src/safe-unsafe-meaning.md)、[Send 与 Sync](https://raw.githubusercontent.com/rust-lang/nomicon/master/src/send-and-sync.md)、[FFI](https://raw.githubusercontent.com/rust-lang/nomicon/master/src/ffi.md)|在各文件前 4800 字符中，第一份第 13–30 行区分声明与履行契约，第二份第 8–23 行说明跨线程转移、共享与自动推导，第三份第 49–111 行涉及外部函数声明及调用。|
|191|Bos [《Rust Atomics and Locks》第 3 章](https://marabos.nl/atomics/memory-ordering.html)，作者在线版|本章可按 Happens-Before、Relaxed、Release and Acquire Ordering 三节定位先后关系、单变量修改顺序及读取发布值的条件，亦区分读改写操作两侧的顺序。未通核后续发布序列。|
|212|Peterson、Davie，Systems Approach [routing.rst](https://raw.githubusercontent.com/SystemsApproach/book/master/internetworking/routing.rst)，master|距离向量段第 256–299 行涵盖更新与收敛，358–397 行涵盖故障、数到无穷和水平分割。所核源码未与某一印次对齐。|

### 仍待核对的补充来源

以下页码和字符范围均据讲义记录，首次登记时尚未与所引版本的正文对照。最新结果见[增补核页](#增补核页)。文件名、目录和预览入口只能帮助定位。

|讲义序号|来源与版本|待核定位及范围|
|---|---|---|
|2、4–7、176–178、181、183–186、188|#5 Gustedt《Modern C》C23 [作者下载页](https://gustedt.gitlabpages.inria.fr/modern-c/)|作者页标 2024-10-15，HAL 记录 hal-02383654 未取到正文。2 的 §6.1 见 89–90，4 的 §13.2 见 221，5 的 §13.1 见 208、212、216，6 的第 10 章及 §10.1 见 162–163，7 的 §13.2 见 219–220。176、186 的 §8.4.5 见 135–136，177 的 §4.6 见 52–53，178 的 §6.3.4、§14.6 见 102、252，181 的 §6.3 见 100、102，183 的 §11.4 见 189–190，184 的 §17.1 见 297–298，185 的 §18.1.2 见 318–319，188 的 §7.3 见 111。需核对具体修订本。|
|11–13、15–17、192、195|#30 Mehlhorn、Sanders《Algorithms and Data Structures: The Basic Toolbox》，15 标为 2008-08-21 Springer 分章包|11 引 Sequences 1–2、16–17，目录包 7–8 仅定位。12 引 Sequences 10–11 及 Introduction 7，13 引 Introduction 16–17。15 引 HashTables 2–4、10–13 及 SortedSequences 1–6。16 引 SortedSequences 2–3，17 引 PriorityQueues 3–6，192 引 SortingAndSelection 10、18，195 引 MinimumSpanningTrees 6–8。需确认各分章同版。|
|47|#69 Nocedal、Wright《Numerical Optimization》，Springer 2006 年第 2 版|32–35、36–38、41、350。首段标书页 10–12，页数与物理页数不等，需核对是否夹有空白页及实际止页。|
|59、81|Kochenderfer、Wheeler、Wray《Algorithms for Decision Making》，本地版次未标|只取得预览网页，未得到 PDF。59 引 219、628，只作收益上界背景。81 引 401、403–405、408 及 420 的过度自信段落。|
|123、127–128|Cooper、Torczon《Engineering a Compiler》第 3 版，Elsevier 2023|123 引 34–38。127 引 200–201、213–214、476–477，另有目录 7、10 和背景 210。128 引 679、683。合并本各段印刷页偏移不同，需分段核。|
|123|Harper《Practical Foundations for Programming Languages》第 2 版，2016 年缩略预览本|预览本未取到正文。1–2 确认版本，51–53 对应第 4 章，67–70 对应第 6 章。需认准预览本。|
|146|MITRE《ATT&CK Design and Philosophy》，2020 年 3 月版|ATTACK_Design_and_Philosophy_March_2020.pdf 第 11、13–15 页，限该版。|
|165|CRSP/WRDS，CRSP_US_Stock_Indices_Data_Descriptions.pdf|未取得 PDF。讲义核对回报字段定义，未列页号与修订日期。|
|166–169、171|Kissell《The Science of Algorithmic Trading and Portfolio Management》，Academic Press 2014，ISBN 978-0-12-401689-7|合并 PDF。166 引 29–31、42–43、61，167 与 171 引 37–39，168 引 224–231、302–305、335–341，169 引 24–27、37–39、269–273。|
|175|Kaye、Turner、Gorman 等，Zenodo 14902740，v0.1.0，2025|未取得档案。数据准备脚本中的筛选与分组、表 1 和表 2 的 R 复现笔记相关段落。原记录只核读这部分，未执行完整模型。|
|203|Prince《Understanding Deep Learning》，草稿日期未标|本轮只取得站点入口。291–293、348–351、353、365、375–377，需按草稿正文核对，印本页码可能不同。|
|205–206|#53 Enderton《A Mathematical Introduction to Logic》第 2 版合并本|205 的 §2.5 引 138–139、142、149–150，206 引同节 149。|
