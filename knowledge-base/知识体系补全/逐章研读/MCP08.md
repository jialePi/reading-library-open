# MCP08 · 可靠性 · 超时以后什么时候可以重试

[研读目录](../../逐章研读.md) · [上一节](MCP07.md) · [下一节](MCP09.md)

超时只说明没有及时看到响应。读操作可以在预算内重试，写操作要先知道服务是否支持同一操作编号去重。对没有去重保障的写入，优先查询既有回执，不创造第二笔操作。

## 先预测，再对照

| 推演步骤 | 读取馆规 | 提交扣款 |
| --- | --- | --- |
| 请求发出 | 无副作用 | 可能已记账 |
| 响应超时 | 可再读 | 先对账 |
| 预算耗尽 | 返回超时 | 保留待核实状态 |

## 动手验证

```python
def retry(read_only, dedup, remaining):
    return remaining > 0 and (read_only or dedup)


print(retry(False, False, 2))
```

本例输出 `False`。把它和表中的判断对照，指出代码实际检查了哪些条件。

## 独立练习

有可靠去重保证但重试预算为零，下一步能否直接重试？

通过标准　先写出 `retry(False, True, 0)` 的结果，说明决定它的条件，再给出一个会改变判断或暴露模型局限的输入。

[核对参考解](../../answers/逐章研读/MCP08.md) · [回到推演](#先预测再对照)

## 来源与范围

[microsoft/mcp-for-beginners · bb445588 · 08](https://github.com/microsoft/mcp-for-beginners/blob/bb445588ff476177d8f511dc7b387aff0c501f40/08-BestPractices/README.md)。本节选择一个核心问题，用自拟数据和简化模型推导。本地模拟，未调用外部服务。
