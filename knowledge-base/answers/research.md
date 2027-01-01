# 研究练习参考复算

[返回 R1–R3](../知识体系补全/研究训练.md) · [验收与复测](../知识体系补全/验收与复测.md)

**R1**　旧版总体为 63/100，新版为 77/100，提高 14 个百分点。小单从 90% 到 80%，大单从 60% 到 50%，分别降低 10 个百分点。实际构成从小单占 10% 变成 90%，高按时率组的权重增加，可以同时观察到两种方向。

**R2**　两组各占一半时，旧版 75%，新版 65%。下面用有理数交叉检查。保存为 `research_check.py`，在根目录运行 `python3 research_check.py`。

```python
from fractions import Fraction as F

def compare(groups, p):
    if len(groups) != 2 or not 0 <= p <= 1:
        raise ValueError("invalid groups or weight")
    if any(n <= 0 or not 0 <= k <= n for k, n in groups):
        raise ValueError("invalid counts")
    (a, n), (b, m) = groups
    return F(a + b, n + m), p * F(a, n) + (1 - p) * F(b, m)

old, new = [(9, 10), (54, 90)], [(72, 90), (5, 10)]
assert compare(old, F(1, 2)) == (F(63, 100), F(3, 4))
assert compare(new, F(1, 2)) == (F(77, 100), F(13, 20))
for p in (0, F(1, 2), 1):
    assert compare(new, p)[1] - compare(old, p)[1] == F(-1, 10)
try:
    compare([(0, 0), (5, 10)], F(1, 2))
except ValueError:
    pass
else:
    raise AssertionError("zero denominator accepted")
print("PASS")
```

**R3**　旧版为 0.6 + 0.3p，新版为 0.5 + 0.3p。两者相减恒为 −0.1，不存在交点。控制订单类型后，两版仍可能在时期、人员、任务难度和观察条件上不同。原表不能单独识别版本的因果效应。可以预先固定入组和计时规则，在适当条件下按订单类型分层随机分配版本，并核查缺失、组间干扰及不确定性。

**从报告迁移到项目**　例如 P1 有 3 次唯一预约，其中 2 次成功，另一次失败后又重试了两次，均未成功。按预约计是 2/3，按请求计是 2/5。定义分母时要说明重试的身份与去重时点。另造一份只给成功预约重复投递的输入，检查差异方向是否反过来。把你选择的口径、原始记录和反例一起交付。

个人项目没有唯一答案。复核者应能从报告找到原始输入、对照选择与复算方法，区分直接观察、模型假设和外推。若只有这道合成题的答案，仍缺独立项目证据。
