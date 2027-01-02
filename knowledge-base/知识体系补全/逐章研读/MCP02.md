# MCP02 · 授权边界 · 能读目录的身份能写库存吗

[研读目录](../../逐章研读.md) · [上一节](MCP01.md) · [下一节](MCP03.md)

请求到达后应把已验证的身份、目标服务与操作权限放在一起检查。示例只处理受信组件交来的结论，不解析真实令牌。受众标明凭据交给谁，权限范围标明能做什么。两者缺一都不能派发。

## 先预测，再对照

| 推演步骤 | 仅看身份 | 逐项核查 |
| --- | --- | --- |
| 身份通过 | 接受 | 继续 |
| 目标为目录 | 允许访问库存 | 目标不符停止 |
| 换为库存但只读 | 仍允许写 | 写权限不足 |

## 动手验证

```python
def may_write(verified, audience, scopes):
    return verified and audience == "stock" and "stock.write" in scopes


print(may_write(True, "stock", {"stock.read"}))
```

本例输出 `False`。把它和表中的判断对照，指出代码实际检查了哪些条件。

## 独立练习

拥有写权限但受众是目录，能否写库存？

通过标准　先写出 `may_write(True, "catalog", {"stock.write"})` 的结果，说明决定它的条件，再给出一个会改变判断或暴露模型局限的输入。

[核对参考解](../../answers/逐章研读/MCP02.md) · [回到推演](#先预测再对照)

## 来源与范围

[microsoft/mcp-for-beginners · bb445588 · 02](https://github.com/microsoft/mcp-for-beginners/blob/bb445588ff476177d8f511dc7b387aff0c501f40/02-Security/README.md)。本节选择一个核心问题，用自拟数据和简化模型推导。本地模拟，未调用外部服务。
