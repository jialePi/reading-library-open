# MCP10 · 工具实验 · 离线检查器通过后该查哪一跳

[研读目录](../../逐章研读.md) · [上一节](MCP09.md) · [下一节](MCP11.md)

把模型选择、宿主注册、服务响应和最终展示分层。先用一个确定输入直接请求工具，再从宿主做同一请求，最后让模型生成参数。第一处差异能缩小排查范围，不能单凭这张表断定唯一原因。

## 先预测，再对照

| 推演步骤 | 检查器 | 宿主 |
| --- | --- | --- |
| 直接调用 | 返回 7 | 尚未接入 |
| 接入宿主 | 仍返回 7 | 发现列表为空 |
| 修复注册 | 仍返回 7 | 再测模型选参 |

## 动手验证

```python
def first_failure(results):
    return next((name for name, ok in results if not ok), "通过")


print(first_failure([("直连", True), ("注册", False), ("选参", False)]))
```

本例输出 `注册`。把它和表中的判断对照，指出代码实际检查了哪些条件。

## 独立练习

直连和注册通过，工具却收到字符串而非整数，先复查什么？

通过标准　先写出 `first_failure([("直连", True), ("注册", True), ("选参", False)])` 的结果，说明决定它的条件，再给出一个会改变判断或暴露模型局限的输入。

[核对参考解](../../answers/逐章研读/MCP10.md) · [回到推演](#先预测再对照)

## 来源与范围

[microsoft/mcp-for-beginners · bb445588 · 10](https://github.com/microsoft/mcp-for-beginners/blob/bb445588ff476177d8f511dc7b387aff0c501f40/10-StreamliningAIWorkflowsBuildingAnMCPServerWithAIToolkit/README.md)。本节选择一个核心问题，用自拟数据和简化模型推导。本地模拟，未调用外部服务。
