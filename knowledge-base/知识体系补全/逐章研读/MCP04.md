# MCP04 · 实现与分页 · 最后一页为什么没有下一张票

[研读目录](../../逐章研读.md) · [上一节](MCP03.md) · [下一节](MCP05.md)

把游标当服务端交回的续读凭据，客户端不要假设它是页码。返回条目数可能小于页长，仍有下一页。遍历靠游标是否存在判断结束，另外记录已经见过的值，防止服务端重复给同一张票。

## 先预测，再对照

| 推演步骤 | 按条数结束 | 按游标结束 |
| --- | --- | --- |
| 第一页 2 条 | 继续 | 收到 x |
| 第二页 1 条 | 误判结束 | 收到 y |
| 第三页 1 条 | 遗漏 | 无游标才停 |

## 动手验证

```python
def collect(pages):
    seen, total = set(), 0
    for size, token in pages:
        total += size
        if token is None:
            return total
        if token in seen:
            return "重复游标"
        seen.add(token)
    return "未结束"


print(collect([(2, "x"), (1, "y"), (1, None)]))
```

本例输出 `4`。把它和表中的判断对照，指出代码实际检查了哪些条件。

## 独立练习

连续两次收到 x，为什么不能把这两页的条数直接相加上报？

通过标准　先写出 `collect([(2, "x"), (1, "x")])` 的结果，说明决定它的条件，再给出一个会改变判断或暴露模型局限的输入。

[核对参考解](../../answers/逐章研读/MCP04.md) · [回到推演](#先预测再对照)

## 来源与范围

[microsoft/mcp-for-beginners · bb445588 · 04](https://github.com/microsoft/mcp-for-beginners/blob/bb445588ff476177d8f511dc7b387aff0c501f40/04-PracticalImplementation/README.md)。本节选择一个核心问题，用自拟数据和简化模型推导。本地模拟，未调用外部服务。
