# P6 规划参考解

[返回 P6](../知识体系补全/P6.md#m12)

## M12

设 V 为从现在开始的最优期望。普通路线得 1 加 V(t−1,b)。快速路线期望为 p 乘以 4 加后续价值的和，再减 (1−p) 乘失败成本。失败后没有未来回报。只需比较两个动作，子问题各有更少的步数，按步数归纳即可证明最优性。

```python
def plan(t, b, p, cost):
    values = {(0,j): (0,"") for j in range(b+1)}
    for i in range(1,t+1):
        for j in range(b+1):
            safe = 1 + values[i-1,j][0]
            values[i,j] = (safe,"S")
            if j:
                fast = p*(4+values[i-1,j-1][0]) - (1-p)*cost
                if fast > safe:
                    values[i,j] = fast,"R"
    return values[t,b]


def rollout(moves, tape, b, cost):
    score = used = 0
    for i, success in enumerate(tape):
        action = moves[len(tape)-i,b-used]
        if action == "S":
            score += 1
        elif action == "R" and used < b:
            used += 1
            if not success:
                return score-cost, used, True
            score += 4
        else:
            raise ValueError("invalid move")
    return score, used, False
```

在训练条件下最优的成功路径是 S、S、R、R，先锁定普通步的两分。三种结局为 −1、3、10，概率为 1/4、3/16、9/16。期望是 95/16。成功率降为 2/5 后，固定策略期望为 43/25，普通路线恒为 4。失败成本翻倍且成功率不变时，固定策略减少 3×7/16。即使用固定种子也应报告波动和失败率。重新求解回答的是已知新条件时能做到什么。

表有 (t+1)(b+1) 个状态。若只要初值，可保留相邻两层。调度不等于物理控制，本例未建模速度、传感误差与实际机器人故障。
