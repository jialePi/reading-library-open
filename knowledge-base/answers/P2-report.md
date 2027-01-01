# 阅读时长预测 · 参考计算与摘要

先保留自己的预测表和英文初稿，再核对。以下只说明题设的合成数据。[回到 P2 项目](../知识体系补全/P2.md)

## M07

|会话|读者|实际分钟|页数法预测|页数法绝对误差|基线绝对误差|
|---|---|---:|---:|---:|---:|
|s1|A|4|4|0|6|
|s2|A|14|14|0|4|
|s3|A|16|16|0|6|
|s4|B|10|20|10|0|
|s5|C|缺失|20|未知|未知|

v0 的两列误差总和为 10、16，除以 4 得 2.5、4。若先按人平均，A 的两项是 0、16/3，B 的两项是 10、0。两人再等权平均得 5、8/3。A 的权重从 3/4 降到 1/2，结果发生反转。

将完整代码块另存为根目录的 `report_ref.py`，运行 `python3 report_ref.py` 生成未舍入的数值。可以用 `python3 knowledge-base/tools/check_p2_report.py report_ref.py` 复核。

```python
def report(rows):
    seen = set()
    groups = {}
    for session, reader, pages, minutes in rows:
        if session in seen:
            raise ValueError("duplicate session")
        seen.add(session)
        if minutes is None:
            continue
        errors = (abs(2 * pages - minutes), abs(10 - minutes))
        groups.setdefault(reader, []).append(errors)
    if not groups:
        raise ValueError("no observed sessions")

    def mean(pairs):
        return tuple(sum(col) / len(pairs) for col in zip(*pairs))

    sessions = [pair for group in groups.values() for pair in group]
    readers = [mean(group) for group in groups.values()]
    return len(sessions), len(readers), mean(sessions), mean(readers)


if __name__ == "__main__":
    v0 = [("s1", "A", 2, 4), ("s2", "A", 7, 14), ("s3", "A", 8, 16),
          ("s4", "B", 10, 10), ("s5", "C", 10, None)]
    print("v0", report(v0))
    for minutes in (10, 20):
        version = v0[:-1] + [("s5", "C", 10, minutes)]
        print(f"v{minutes}", report(version))
```

补录为 10 时，C 的两项误差为 10、0。补录为 20 时，两项为 0、10。两种情景都新增一次有效会话，也首次把 C 纳入读者分母。若补录的是 A 的另一条记录，只会增加会话数，读者数不变。用 `minutes is None` 判断缺失，可以保留实际 0 分钟的记录。若在筛选之后才查重复，含缺失的一对重复记录可能悄悄通过。

维护者可在根目录运行 `python3 knowledge-base/tools/check_p2_report.py --self-test`，从本页提取参考实现并验证三种错误能否被识别。

[回 M07 题目](../知识体系补全/P2-report.md#m07) · [核心路线](../知识体系补全/30模块核心路线.md#m07)

## M30

下表按分钟表示 MAE，保留分数方便复算。每个版本都从 v0 出发。

|版本与来源变化|会话数|读者数|会话等权 · 页数法|会话等权 · 基线|读者等权 · 页数法|读者等权 · 基线|
|---|---:|---:|---:|---:|---:|---:|
|v0 原始，排除 s5|4|2|5/2|4|5|8/3|
|v10 仅将 s5 补为 10|5|3|4|16/5|20/3|16/9|
|v20 仅将 s5 补为 20|5|3|2|26/5|10/3|46/9|

读者 B 的页数法误差为 10 分钟，基线为 0 分钟。这一个反例就推翻了“每个人都预测得更准”。实验没有对阅读行为施加干预，无法据此断言提高阅读速度。合成样本也没有真实总体的抽样依据。

**v0 英文摘要**

> We excluded one of five synthetic reading sessions because its duration was missing. Across four sessions from two readers, predicting two minutes per planned page yielded a mean absolute error of 2.5 minutes, compared with 4.0 for a constant ten-minute prediction. Giving each reader equal weight reversed the ranking (5.0 versus 2.67 minutes). These data cannot establish an effect on reading speed or performance in other populations.

**确认 s5 后的 v10 更正示例**

> After adding the confirmed ten-minute session, the page rule had a higher session-weighted MAE than the baseline (4.0 versus 3.2 minutes across five sessions), reversing the original session-level comparison.

按读者口径，v0 与 v10 都是基线误差更小。v20 只供敏感性分析，不合并到 v10。脚本核对的是数字，因果、样本范围和写作仍需人工审阅。

[回 M30 题目](../知识体系补全/P2-report.md#m30) · [核心路线](../知识体系补全/30模块核心路线.md#m30)
