# MCP01 · 架构 · 检索提示模板为什么不会直接借出一本书

[研读目录](../../逐章研读.md) · [上一节](MCP00.md) · [下一节](MCP02.md)

宿主（host）负责用户体验和授权，客户端承接协议消息，服务端公布能力。资源提供可读内容，提示提供可复用的消息模板，工具执行操作。一次模板读取可以帮助拟定请求，却没有产生借出回执。

## 先预测，再对照

| 推演步骤 | 读取模板 | 执行借出 |
| --- | --- | --- |
| 发现能力 | prompts/list | tools/list |
| 带参数请求 | prompts/get | tools/call |
| 核查产物 | 消息列表 | 业务结果与回执 |

## 动手验证

```python
def method(kind):
    return {"模板": "prompts/get", "文档": "resources/read", "借出": "tools/call"}[kind]


print(method("模板"))
```

本例输出 `prompts/get`。把它和表中的判断对照，指出代码实际检查了哪些条件。

## 独立练习

已经知道一份馆规的资源地址，要读取内容应该走哪个方法？能否据此判定借出成功？

通过标准　先写出 `method("文档")` 的结果，说明决定它的条件，再给出一个会改变判断或暴露模型局限的输入。

[核对参考解](../../answers/逐章研读/MCP01.md) · [回到推演](#先预测再对照)

## 来源与范围

[microsoft/mcp-for-beginners · bb445588 · 01](https://github.com/microsoft/mcp-for-beginners/blob/bb445588ff476177d8f511dc7b387aff0c501f40/01-CoreConcepts/README.md)。本节选择一个核心问题，用自拟数据和简化模型推导。本地模拟，未调用外部服务。
