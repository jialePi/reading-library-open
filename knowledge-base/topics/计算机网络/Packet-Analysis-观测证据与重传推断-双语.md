# Practical Packet Analysis：观测与重传推断 / Observation and retransmission inference

**先手算**　有三段记录，长度都为 100 字节。把它们加起来是 300 字节。去掉被观察过多次的字节位置后，还剩多少？重复的位置能证明某个包在路上丢过吗？

Three 100-byte observations may cover fewer than 300 distinct byte positions. What can this tell us about loss?

这里用给定的传输记录练习区分观察与推断。结论只限于记录中能看到的事件。

## 核心知识 / Core ideas

抓包记录的是某个观测点看见的事件，不是网络里发生的所有事件。相同字节序号区间被多次记录，只能先描述为“重复观察”；重传、镜像重复和采集问题等原因需要额外证据。诊断应把原始字段、工具标签和原因假设分开。

English: A capture records events visible at an observation point, not everything in the network. Seeing the same byte-sequence interval twice is initially a repeated observation. Retransmission, mirror duplication or capture artifacts require further evidence. Separate raw fields, tool labels and causal hypotheses.

## 具体例子 / Example

虚构同方向数据段：序号1000长度100，随后1100长度100，再出现1000长度100。下面仅找完全重复区间，不实现TCP分析器；假设没有 SYN、FIN、序号回绕或部分重叠，允许完全相同的区间再次出现。若缺少ACK方向，不能据此精确推断触发原因。

English: Fictional same-direction segments cover 1000–1100, 1100–1200 and again 1000–1100. The code identifies exact repeated intervals only, excluding SYN, FIN, wraparound and partial overlap. Without reverse-direction ACK evidence it cannot establish the trigger.

```python
segments = [(0.00, 1000, 100), (0.02, 1100, 100), (0.20, 1000, 100)]
seen, repeated = set(), []
for time, seq, length in segments:
    interval = (seq, seq + length)
    if interval in seen: repeated.append((time, interval))
    seen.add(interval)
assert repeated == [(0.20, (1000, 1100))]
assert len(seen) == 2
```

## 常见误区 / Pitfalls

工具提示不是因果证明；单点没看到包不代表发送端没发。时间间隔包含观测路径因素，不能直接当成应用处理耗时。下一步应核对抓包位置、方向、采集丢包信息、序号与ACK及端点日志，而不是立即更改网络参数。

English: A tool label is not causal proof, and absence at one point does not prove a sender sent nothing. Timing includes observation-path effects, not just application processing. Check capture location, direction, capture-drop information, sequence/ACK data and endpoint logs before changing network settings.

## 三道自测及答案 / Three checks with answers

1. 示例能证明拥塞丢包吗？ / Does it prove congestion loss?
2. 为什么需要反向流量？ / Why inspect reverse traffic?
3. 代码能识别部分重叠吗？ / Does the code detect partial overlaps?

**通过标准**　能逐项标出观测事实与原因假设，说明代码遗漏的部分重叠情形。/ Separate observations from causal claims.

<details>
<summary>核对推断范围 / Check the limits of inference</summary>

1. 不能，只证明模型里出现重复区间。 / No; only a repeated interval in the model.
2. ACK能补充接收进度证据。 / ACKs add evidence about receive progress.
3. 不能，它只匹配完全相同区间。 / No; it matches exact intervals only.

</details>

## 从观测点建立证据链

本节扩展NET-OBSERVE范围，前置是[可靠传输](序号确认与滑动窗口.md)与[Socket部分IO](套接字部分IO与背压.md)。上文只识别完全相同区间；以下不把它扩大为通用TCP分析器。

端点抓包、交换机镜像和远端接收抓包处于不同位置。每份记录应注明接口、方向、时间范围、过滤条件、截取长度、工具版本、丢包计数和卸载设置。捕获过滤器在采集时排除的数据不能靠事后显示过滤器恢复。显示过滤器隐藏记录，则不代表文件中不存在它们。

单点未看见报文可能来自网络丢失、采集丢失、过滤条件、抓包启动较晚或路径绕过观测点。即使采集器报告零丢包，也不能自动排除上游镜像口过载。比较两个点前，应先确认它们本来就应该覆盖同一方向和路径。

## 完整例题：重复字节、重复报文与丢失解释

下表采用时钟已对齐的虚构记录。只有普通数据，没有 SYN、FIN 或序号回绕。这里 `ACK 1100` 按 TCP 的字节编号理解，表示下一期望字节为 1100。和前面按“已连续收到的最后一帧”编号的教学协议不同。

| 时间ms | 位置 | 方向与记录 |
|---:|---|---|
| 0 | 发送端S | 数据[1000,1100) |
| 20 | 接收端R | 数据 [1000,1100)，下一期望字节为 1100 |
| 21 | 接收端R | 发ACK1100 |
| 200 | 发送端S | 再次记录数据[1000,1100) |
| 220 | 接收端R | 再次收到相同区间 |
| 221 | 接收端R | 再发ACK1100 |
| 241 | 发送端S | 收到ACK1100 |

R在20ms已经记录原数据，故“原数据一定丢失”与这份证据冲突。更合适的假设包括首个ACK在返程丢失、延迟，或发送端未及时处理；仅凭表格还不能确认是哪一种。若S的200ms记录只是镜像重复而非新的线上发送，解释又不同，需要端点发送日志或独立链路观测补证。

再换一个例子。前两段是 `[1000, 1100)` 和 `[1100, 1200)`，合并后覆盖 `[1000, 1200)`。分别考虑以下两种第三段。区间右端的字节不算在内。

|第三段|与原有覆盖的交集|新增位置数|重复位置数|总覆盖位置数|
|---|---|---:|---:|---:|
|`[1050, 1150)`|`[1050, 1150)`|0|100|200|
|`[1150, 1250)`|`[1150, 1200)`|50|50|250|

这两种第三段都和前两段的起止位置不同。因此上面的 `seen` 集合都查不到完全相同的一对端点。如果要回答覆盖问题，就得求区间并集。

“重复覆盖字节”是区间统计，不证明发生了100字节的真实重传；不同分段、重复采集及缺失记录都影响解释。用区间而非包数比较两点，也能避免分段批次不同导致的简单误判。

## 时间戳分辨率不等于准确度

Wireshark使用采集系统提供的时间戳；显示纳秒位数不保证误差只有纳秒，不同文件和接口也可能有不同分辨率。依据[Wireshark时间戳文档](https://www.wireshark.org/docs/wsug_html_chunked/ChAdvTimestamps.html)。

独立计算：真实单程传播为20ms，接收端时钟比发送端快80ms，则两端记录相减得到100ms。若已知偏移范围为[75,85]ms，且暂忽略其他采集误差，则单程延迟范围为[15,25]ms，而不是精确100ms。加入时间戳位置和排队误差后，范围还会扩大。

同一时钟记录请求到响应的间隔不受固定跨机偏移影响，却仍包含链路传播、服务排队、应用处理和采集延迟，不能全算成服务CPU耗时。先定义想测的是哪段时间，再决定在哪些边界记录事件。

## 校验和与分段卸载

发送端可能在网卡填好校验和之前就被抓包，因此本地看到无效校验和，不等于线上报文损坏。分段卸载也可能让端点记录的大缓冲区在链路上变成多个较小报文。Wireshark对部分校验和的识别有版本差异；文档说明4.2.0起相关处理变化。依据[Checksums §7.10.2—7.10.3](https://www.wireshark.org/docs/wsug_html_chunked/ChAdvChecksums.html)。

独立例子：端点看到3000字节数据区间，线路侧分成1000字节的三段；唯一字节覆盖相同，不需要推断另外“丢了两个包”。诊断应核对方向、抓包位置与卸载元数据，并比较接收端记录。不能把任意坏校验和都归咎于卸载，也不能仅关闭工具校验显示就宣布网络已修复。

## 怎样设计能排除假设的实验

先固定可重复请求、负载、路径与软件配置，保存基线。若怀疑卸载造成显示差异，优先比较本地发送点与接收点的同一字节范围；如需改变设置，在隔离环境一次只改一个变量并记录前后值。改变卸载可能影响CPU负载和时序，不能无视这项干扰。

若怀疑返程ACK问题，应增加反向观测与发送端计时/重传日志；只在接收数据方向重复抓包，无法区分ACK丢失和发送端处理延迟。若怀疑采集器丢包，应检查采集统计和负载，并缩小或调整采集范围验证，而不是直接从“缺帧”推出“路由器丢帧”。

可交付结论应列成“观测事实—仍兼容的原因—能区分原因的下一项证据”。证据不足时给出边界，是分析结果的一部分；无需编出唯一根因。

## 扩展练习与答案

1. 两端时间相差100ms，接收钟快80ms，理想单程延迟多少？
2. 三段[1000,1100)、[1100,1200)、[1050,1150)的唯一覆盖多少？
3. 发送端显示无效校验和，接收端有效，首先核查什么？
4. 采集器零丢包能证明镜像路径无遗漏吗？
5. 将Wireshark时间显示改成更多小数位能提高原记录准确度吗？

**通过标准**　能用半开区间重算覆盖位置数，并根据时钟偏差给出时间范围。结论中保留单点观察无法排除的其他解释。

<details>
<summary>核对区间、时钟与证据范围</summary>

1. 20ms；若偏移不确定，则只能给带误差的范围。
2. 200字节，长度合计300，重复覆盖100；不等于已证明100字节网络重传。
3. 捕获位置、发送方向及卸载机制；仍需确认记录对应同一数据，而不是立刻归因线路损坏。
4. 不能，计数覆盖范围可能不包括镜像设备或未进入采集器的数据。
5. 不能，显示格式不增加采集信息。

</details>

## 扩展来源与验证记录

2026-09-14实际读取上述Wireshark时间戳页面及校验和卸载/部分校验和段落；原TCP分析来源保留既有阅读范围。候选artifact43是Kurose/Ross第9版实验抓包压缩包，本轮仅核对索引身份（no_text_index），未打开或分析其pcap，不把这些虚构轨迹计为教材实验结果，也不当作第8版资料。

[验证脚本](../../tools/check_capture_evidence.py)核对重叠区间、分段不变性和时钟偏移范围。脚本对小型整数区间使用集合充当独立算术基准，不处理真实pcap、TCP回绕或抓包缺失因果。其他映射书目未计为已读。

<details>
<summary>编写依据与参考范围</summary>

第3版原书未下载；独立主题笔记，不是原书摘要。依据[Wireshark TCP Analysis](https://www.wireshark.org/docs/wsug_html_chunked/ChAdvTCPAnalysis.html)核对自动分析依赖会话状态且重传与乱序判断可能存在歧义（2026-09-08）。以下是虚构数据，不是真实抓包。

English: The third edition is unavailable. This independent note uses the linked Wireshark guide for state-based TCP analysis and ambiguity between retransmission and reordering. The example is fictional, not an actual packet capture.

</details>

<!-- reading-path -->

---

[M15 · 第 12/12 讲](../../知识体系补全/30模块核心路线.md#m15)　·　[上一讲 · 从名称到响应的分层诊断](从名称到响应的分层诊断.md)　·　[独立补练](../../知识体系补全/M01-M15.md#m15)

<!-- /reading-path -->
