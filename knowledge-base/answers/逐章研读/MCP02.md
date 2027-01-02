# MCP02 · 授权边界 · 能读目录的身份能写库存吗

[返回独立练习](../../知识体系补全/逐章研读/MCP02.md#独立练习) · [研读目录](../../逐章研读.md)

## 推理与复核

结果为 `False`。对别的服务签发的授权不能挪用。真实系统还需按服务约束校验凭据与资源归属。

把下面的检查接在讲义的代码后运行。第一条固定原例，第二条检查新条件。

```python
assert may_write(True, "stock", {"stock.read"}) == False
assert may_write(True, "catalog", {"stock.write"}) == False
```
