# MCP07 · 早期落地 · 平均等待下降，试点能扩大吗

[研读目录](../../逐章研读.md) · [上一节](MCP06.md) · [下一节](MCP08.md)

先给试点限定只读范围，再分别统计普通查询与需人工复核的请求。用户构成变化会掩盖退化。两个版本在同一请求分布下重算，能区分服务变快与简单请求变多。

## 先预测，再对照

| 推演步骤 | 原版 | 新版 |
| --- | --- | --- |
| 普通请求 | 2 秒 | 3 秒 |
| 困难请求 | 10 秒 | 11 秒 |
| 各占一半 | 平均 6 秒 | 平均 7 秒 |

## 动手验证

```python
def mean(easy, hard, fraction_easy):
    return easy * fraction_easy + hard * (1 - fraction_easy)


print(mean(3, 11, 0.5))
```

本例输出 `7.0`。把它和表中的判断对照，指出代码实际检查了哪些条件。

## 独立练习

若新版普通请求占四分之三，平均多久？与原先各半相比能否说明提速？

通过标准　先写出 `mean(3, 11, 0.75)` 的结果，说明决定它的条件，再给出一个会改变判断或暴露模型局限的输入。

[核对参考解](../../answers/逐章研读/MCP07.md) · [回到推演](#先预测再对照)

## 来源与范围

[microsoft/mcp-for-beginners · bb445588 · 07](https://github.com/microsoft/mcp-for-beginners/blob/bb445588ff476177d8f511dc7b387aff0c501f40/07-LessonsfromEarlyAdoption/README.md)。本节选择一个核心问题，用自拟数据和简化模型推导。本地模拟，未调用外部服务。
