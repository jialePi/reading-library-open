# MCP03 · 联调顺序 · 列出工具后为什么还会失败

[研读目录](../../逐章研读.md) · [上一节](MCP02.md) · [下一节](MCP04.md)

把发现、参数检查、调用和结果验证分开。列表中的名称只是候选，客户端还要检查输入契约。对同一次失败保存方法、请求编号和错误层级，先在本地检查器重放最小样例再接入模型。此处只模拟客户端分流。

## 先预测，再对照

| 推演步骤 | 客户端 | 服务端 |
| --- | --- | --- |
| 发现 add | 缓存参数声明 | 公布两个整数 |
| 只给一个数 | 本地停止 | 没有收到请求 |
| 改成两个数 | 发起调用 | 仍可能拒绝业务请求 |

## 动手验证

```python
def stage(name, args):
    if name != "add":
        return "发现"
    if len(args) != 2 or any(type(x) is not int for x in args):
        return "参数"
    return "可调用"


print(stage("add", [2]))
```

本例输出 `参数`。把它和表中的判断对照，指出代码实际检查了哪些条件。

## 独立练习

名称是 sum，参数为两个整数。优先核对哪一层？

通过标准　先写出 `stage("sum", [2, 3])` 的结果，说明决定它的条件，再给出一个会改变判断或暴露模型局限的输入。

[核对参考解](../../answers/逐章研读/MCP03.md) · [回到推演](#先预测再对照)

## 来源与范围

[microsoft/mcp-for-beginners · bb445588 · 03](https://github.com/microsoft/mcp-for-beginners/blob/bb445588ff476177d8f511dc7b387aff0c501f40/03-GettingStarted/README.md)。本节选择一个核心问题，用自拟数据和简化模型推导。本地模拟，未调用外部服务。
