# 还原最少硬币方案 · 独立题参考解

[回到动态规划独立题](../../知识体系补全/算法推演/dp.md#practice)

每次找到更短的付法时，顺手把最后一枚记入 `last[i]`。从 6 元倒着走，若 `last[6]` 为 3，就拿一枚 3 元，接着去查 `last[3]`。剩余金额严格减少，每次正好少一枚，最后到达 0。

```python
def coin_plan(coins, amount):
    inf = float("inf")
    dp = [inf] * (amount + 1)
    last = [None] * (amount + 1)
    dp[0] = 0
    for i in range(1, amount + 1):
        for coin in coins:
            if coin <= i and dp[i - coin] + 1 < dp[i]:
                dp[i] = dp[i - coin] + 1
                last[i] = coin
    if dp[amount] == inf:
        return None
    plan = []
    while amount > 0:
        coin = last[amount]
        plan.append(coin)
        amount -= coin
    return plan


assert coin_plan([1, 3, 4], 6) == [3, 3]
coins = [2, 3, 4]
plan = coin_plan(coins, 6)
assert all(value in coins for value in plan)
assert sum(plan) == 6 and len(plan) == 2
assert coin_plan([2], 3) is None
assert coin_plan([], 0) == []
print(plan)
```

这里打印 `[2, 4]`，同样最优的还有 `[4, 2]` 和 `[3, 3]`。没有 6 元硬币，所以不可能只用一枚。程序按输入顺序试面值，并列时保留先找到的最后一枚。由于题目只关心拿哪些硬币，倒着取出也合法。

两张表各有 A + 1 个位置。除填表外，回溯只需每枚一步，最多 A 步。若把整份方案都存进每一格，即使只有面值 1，总共也要存下 1 到 A 的长度之和。

**再测一次**　调换 2 和 3 在输入中的次序，再凑一次 6 元。预测程序打印的方案和枚数分别会不会变。
