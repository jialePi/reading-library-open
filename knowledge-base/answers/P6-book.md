# P6 逐期账本参考解

[返回 P6](../知识体系补全/P6.md#m29)

## M29

前两次收盘为 10 和 12，第三期开盘目标为 1。按 20 成交加 1 费用后现金 79，净值 97。若当期收盘变为 5，净值改成 84，买入动作、当期费用、持仓和现金都不变。

```python
def backtest(prices, fee):
    if type(fee) is not int or fee < 0:
        raise ValueError("fee")
    cash, position, rows = 100, 0, []
    for i, (opening, close) in enumerate(prices):
        if any(type(x) is not int or x <= 0 for x in (opening, close)):
            raise ValueError("price")
        target = int(i >= 2 and prices[i-1][1] > prices[i-2][1])
        refused = target != position and cash < (target-position)*opening + fee
        trade = 0 if refused else target-position
        paid = abs(trade)*fee
        cash -= trade*opening + paid
        position += trade
        rows.append((cash, position, cash+position*close, paid, refused))
    return rows
```

现金守恒要求每期末现金等于期初现金减持仓增量乘开盘价，再减实际交易费用。持有期间涨跌只改估值。若第三期开盘 99，费用 1 恰好买入，费用 2 则拒单，后来是否卖出也会不同。交付的最大跌幅要先约定口径，本练习用从初始 100 起累计峰值减当前净值的最大金额。

每期只读过去两项收盘与本期开盘作决定。用时间前缀逐步重放可发现一次性读取未来价格的错误。时间随记录数线性增长，除输出外仅需常数个滚动值。若需要考虑成交量、滑点、分红和停牌，必须先补齐新的数据契约。
