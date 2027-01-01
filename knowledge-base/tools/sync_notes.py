"""Register reviewed notes without counting catalog stubs as knowledge content."""
import json
from pathlib import Path
from urllib.parse import quote

KB=Path(__file__).resolve().parents[1]
entries=json.loads((KB/'index/catalog.json').read_text())
notes={
 'topics/计算机系统、体系结构与操作系统/Bartlett-栈指针与后进先出-双语.md':([144], '第四批逐书双语主题笔记；限定来源与覆盖范围'),
 'topics/计算机网络/Perlman-转发环路与树形拓扑-双语.md':([155], '第四批逐书双语主题笔记；限定来源与覆盖范围'),
 'topics/计算机网络/APUE-管道关闭与EOF-双语.md':([156], '第四批逐书双语主题笔记；限定来源与覆盖范围'),
 'topics/计算机网络/Packet-Analysis-观测证据与重传推断-双语.md':([157], '第四批逐书双语主题笔记；限定来源与覆盖范围'),
 'topics/深度学习、Transformer 与 LLM/SLP-二元语言模型与计数归一化-双语.md':([96], '第四批逐书双语主题笔记；限定来源与覆盖范围'),
 'topics/离散数学、证明与逻辑/Concrete-Mathematics-望远镜求和-双语.md':([50], '第三批逐书双语主题笔记；范围与来源见正文'),
 'topics/概率与统计/Murphy-先验似然与归一化-双语.md':([67], '第三批逐书双语主题笔记；范围与来源见正文'),
 'topics/人工智能与经典机器学习/AIMA-统一代价搜索的停止条件-双语.md':([76], '第三批逐书双语主题笔记；范围与来源见正文'),
 'topics/计算机系统、体系结构与操作系统/Kerrisk-子进程回收与退出状态-双语.md':([135], '第三批逐书双语主题笔记；范围与来源见正文'),
 'topics/计算机系统、体系结构与操作系统/Elements-全加器与组合逻辑-双语.md':([143], '第三批逐书双语主题笔记；范围与来源见正文'),
 'topics/C 语言与底层编程/CERT-C-输入语法与范围校验-双语.md':([6], '第一版逐书双语独立主题笔记；非原书摘要'),
 'topics/C 语言与底层编程/Expert-C-优先级与求值顺序-双语.md':([7], '第一版逐书双语独立主题笔记；非原书摘要'),
 'topics/C 语言与底层编程/Intermediate-C-链表删除与链接所有权-双语.md':([10], '第一版逐书双语独立主题笔记；非原书摘要'),
 'topics/C 语言与底层编程/Extreme-C-二进制编码与内存布局-双语.md':([14], '第一版逐书双语独立主题笔记；非原书摘要'),
 'topics/C 语言与底层编程/Love-文件描述符与共享偏移-双语.md':([15], '第一版逐书双语独立主题笔记；非原书摘要'),
 'topics/C 语言与底层编程/Moffat-抽象接口与表示不变量-双语.md':([1], '第一版逐书中英双语独立主题笔记；非原书摘要'),
 'topics/C 语言与底层编程/King-数组长度与半开区间-双语.md':([2], '第一版逐书中英双语独立主题笔记；非原书摘要'),
 'topics/C 语言与底层编程/Kernighan-Ritchie-字符串终止与容量-双语.md':([3], '第一版逐书中英双语独立主题笔记；非原书摘要'),
 'topics/C 语言与底层编程/Seacord-整数范围与先验检查-双语.md':([4], '第一版逐书中英双语独立主题笔记；非原书摘要'),
 'topics/C 语言与底层编程/Reese-动态内存与所有权契约-双语.md':([9], '第一版逐书中英双语独立主题笔记；非原书摘要'),
 'topics/安全与逆向工程/威胁模型与信任边界.md':([260,263,265,272,273], '安全需求与授权边界的基础主题；不等同测试指南或整书覆盖'),
 'topics/密码学/未下载教材学习单-哈希认证与签名的边界.md':([266,267,268], '独立密码学入门：认证、保密与新鲜性分别建模'),
 'topics/C++与现代工程语言/未下载教材学习单-资源管理与异常安全.md':([195,196,197,198,204], '独立学习资源所有权与异常路径；不冒充未下载教材摘要'),
 'topics/Shell与开发工具/引用展开与参数边界.md':([139,290,297], 'Bash引用与参数边界；正文定位和独立验证例子'),
 'topics/Python 与数据科学/未下载教材学习单-可变对象别名与浅拷贝.md':([275,276,277,279,280,285,286], 'Python对象身份与共享可变状态的独立学习单'),
 'topics/Rust/所有权移动与借用边界.md':([175,176,177,180,183,184,185,186,193,194], 'Rust基础所有权与有效借用；仅覆盖相应语言主题'),
 'topics/编译器、语言理论与程序设计语言/未下载教材学习单-类型判断与程序性质.md':([207,212,216,217], '类型环境、进展与保持的入门说明；明确非完整形式证明'),
 'topics/线性代数与数值计算/线性无关基与坐标.md':([56,57,58,70], '向量表示的存在性与唯一性；基础概念覆盖'),
 'topics/概率与统计/未下载教材学习单-估计量与抽样不确定性.md':([60,63,64,66], '统计估计与区间解释的主题学习；明确概率模型与假设'),
 'topics/离散数学、证明与逻辑/未下载教材学习单-量词顺序与反例.md':([46,48,49,51,53,55], '命题、量词与反例的基础学习；不是整书摘要'),
 'topics/数据库与数据工程/未下载教材学习单-数据粒度与重复记录.md':([172,278,282,283], '数据行粒度、事件身份与连接倍增的主题学习单'),
 'topics/软件工程与代码质量/未下载教材学习单-重构与行为保持.md':([231,232,233,235,239,242], '结构调整、行为边界与遗留系统保护的主题学习单'),
 'topics/竞赛算法与刷题/前缀和与区间边界.md':([32,36,37,38,39,40,41,42,44,45], '静态区间和与索引约定；竞赛面试基础练习的部分覆盖'),
 'topics/Git、Linux、Shell 与开发工具/提交图分支与合并.md':([289,292], 'Git提交历史与分支基础；不执行真实仓库改写'),
 'topics/系统设计与架构/未下载教材学习单-模块边界与依赖方向.md':([228,234,236,237,250,251,252,254,255,256,257], '模块职责、模型边界与变化隔离的主题学习单；不等同各书方法'),
 'topics/系统设计面试/未下载教材学习单-容量估算与瓶颈.md':([43,247,248], '系统设计中的数量模型、假设和瓶颈；独立练习'),
 'topics/计算机系统、体系结构与操作系统/虚拟地址分页与缺页.md':([128,129,130,131,132,133,134,136,137,140], '地址翻译与页级保护基础；区分硬件模型、系统机制和语言对象'),
 'topics/编译器、语言理论与程序设计语言/从词法单元到抽象语法树.md':([205,206,208,209,210,211,212,213], '词法与表达式解析基础；不替代类型理论或完整编译器课程'),
 'topics/深度学习、Transformer 与 LLM/计算图与反向传播.md':([77,87,93,94,95,102,103,104,105,106,109,111,112], '可微计算的链式法则与梯度累积；仅为基础主题覆盖'),
 'topics/强化学习、机器人与智能体/状态奖励与长期回报.md':([119,120,121,122,123,124,125,126,127], '顺序决策的状态与价值基础；只覆盖相关部分'),
 'topics/人工智能与经典机器学习/数据划分与评估泄漏.md':([73,74,79,80,81,82,83,84,85,88,89,90,91,92], '监督学习评估的独立性与数据可用时点；只覆盖部分主题'),
 'topics/数据库与数据工程/未下载教材学习单-索引选择与访问成本.md':([159,160,161,163,164,166,167,168,169,170,173], '索引访问路径与成本的独立主题学习单'),
 'topics/数据库与数据工程/事务隔离与写偏差.md':([159,160,161,162,164,165,171,174], '并发事务与跨行约束；仅为相关主题的部分覆盖'),
 'topics/计算机网络/TCP字节流与消息边界.md':([145,146,147,148,149,150,151,152,153,154], '传输层字节流与应用层分帧；只覆盖相关网络编程主题'),
 'topics/技术英语、论文与研究能力/未下载教材学习单-论点证据与适用范围.md':([321,322,323,324,325,326,328,329], '研究写作的论证基础；独立主题学习单，不代替各书内容'),
 'topics/技术英语、论文与研究能力/摘要结构与结果陈述.md':([321,323,325,326,330], '研究摘要的结构与结果边界；来源为Koopman公开文章'),
 'topics/分布式系统与云计算/超时重试与幂等.md':([218,219,220,222,225,226,227,229], '分布式请求的重复副作用与失败窗口；部分主题'),
 'topics/软件工程与代码质量/测试边界与行为契约.md':([238,239,240,241,281,287], '测试边界与可观察行为；独立主题学习，不代表整书摘要'),
 'topics/信息论/熵交叉熵与KL散度.md':([75], '离散分布的信息量与相对熵；不混合其他同名概念'),
 'topics/数据结构与算法基础/广度优先搜索与最短边数.md':([17,18,21,23,25,26,27,29,36], '图遍历与无权最短路径；仅覆盖相应算法主题'),
 'topics/数据结构与算法基础/贪心算法与交换论证.md':([19,20,21,22,28,31,36], '算法设计的证明方法；不是这些教材的整书摘要'),
 'topics/数据结构与算法基础/未下载教材学习单-复杂度与摊还分析.md':([16,18,24,25,26,27,30,33,34,35], '数据结构操作成本与算法分析的主题学习单'),
 'topics/离散数学、证明与逻辑/循环不变式与归纳证明.md':([47,52], '正文概念：归纳法用于状态机'),
 'topics/数据结构与算法基础/动态规划的状态与依赖顺序.md':([21,36], '正文概念：状态递推和计算顺序'),
 'topics/C 语言与底层编程/作用域与对象生存期.md':([5], '正文概念：作用域与存储期'),
 'topics/离散数学、证明与逻辑/未下载教材学习单-如何选择证明方法.md':([48,54], '未下载书籍的主题入门；不归于原作者'),
 'topics/线性代数与数值计算/最小二乘与正交投影.md':([56,58,70], '线性代数应用；来源为已下载Boyd教材'),
 'topics/数学优化/凸性与全局最优.md':([61,69,71], '优化前置概念；不代表非线性规划全是凸问题'),
 'topics/概率与统计/条件概率与基率.md':([59,60,62,63,64,65], '概率与统计的基础学习单；非原书摘要'),
 'topics/线性代数与数值计算/未下载教材学习单-条件数与数值稳定性.md':([72], '未下载数值线性代数教材的主题学习单'),
}
registry=[]
for path,(ids,reason) in notes.items():
    assert (KB/path).is_file(),path
    registry.append({'path':path,'catalog_ids':ids,'relationship':reason,'coverage':'partial_topic'})
for entry in entries:
    related=[x for x in registry if entry['id'] in x['catalog_ids']]
    entry['notes']=[x['path'] for x in related]
    entry['note_status']='partial' if related else 'pending'
    if not related:continue
    path=KB/entry['path'];body=path.read_text();head=body.split('## 学习笔记')[0]
    body=head+'## 学习笔记\n\n以下仅覆盖所标出的主题，不表示已完成全书提炼。\n\n'
    body+='\n'.join(f'- [{Path(x["path"]).stem}](../../{quote(x["path"])})：{x["relationship"]}' for x in related)+'\n'
    path.write_text(body)
for domain in {Path(x['path']).parent for x in registry}:
    path=KB/domain/'资料入口.md';body=path.read_text().split('## 已写知识笔记')[0]
    body+='## 已写知识笔记\n\n'+'\n'.join(f'- [{Path(x["path"]).stem}]({quote(Path(x["path"]).name)})' for x in registry if Path(x['path']).parent==domain)+'\n'
    path.write_text(body)
path=KB/'README.md';body=path.read_text().split('## 已写知识笔记')[0]
body+='## 已写知识笔记\n\n'+'\n'.join(f'- [{Path(x["path"]).stem}]({quote(x["path"])})' for x in registry)+'\n'
path.write_text(body)
(KB/'index/catalog.json').write_text(json.dumps(entries,ensure_ascii=False,indent=2))
(KB/'index/notes.json').write_text(json.dumps(registry,ensure_ascii=False,indent=2))
progress=json.loads((KB/'progress.json').read_text());progress['substantive_notes']=len(registry)
progress['entries_with_partial_notes']=sum(x['note_status']=='partial' for x in entries)
progress['entries_pending_notes']=sum(x['note_status']=='pending' for x in entries)
extraction=json.loads((KB/'index/extraction-report.json').read_text())
progress['indexed_artifacts']=sum(x['chunks']>0 for x in extraction)
progress['source_chunks']=sum(x['chunks'] for x in extraction)
(KB/'progress.json').write_text(json.dumps(progress,ensure_ascii=False,indent=2))
print(json.dumps({k:v for k,v in progress.items() if k!='remaining'},ensure_ascii=False))
