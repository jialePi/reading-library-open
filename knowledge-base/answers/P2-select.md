# 阅读分钟预测 · 参考答案

## M10

[返回独立练习](../知识体系补全/P2-select.md#m10) · [核心路线](../知识体系补全/30模块核心路线.md#m10) · [P2 项目](../知识体系补全/P2.md)

### 先复算再看代码

训练均值为 2 页、7 分钟。中心化后，页数为 `-1, 0, 1`，分钟为 `-2, 0, 2`。乘积和为 4，页数偏差平方和为 2，故斜率为 2，截距为 3。

|验证日|实际分钟|mean 预测|mean 绝对误差|line 预测|line 绝对误差|
|---|---:|---:|---:|---:|---:|
|4|5|7|2|5|0|
|5|11|7|4|11|0|
|6|8|7|1|13|5|

三次会话等权时，mean 的 MAE 为 7/3，line 为 5/3。保存 line 的截距 3、斜率 2。两次测试预测为 7 和 11 分钟。开封后误差为 1 和 4，测试 MAE 为 5/2 分钟。这是两个合成会话上的结果，不能外推到所有读者。

### 独立实现

可另存为 `select_ref.py`，在根目录运行 `python3 select_ref.py`。本例只处理题面的两份小列表，测试标签不进入函数。

```python
from fractions import Fraction


def select_model(train, valid):
    if not train or not valid:
        raise ValueError("empty split")
    if {row[1] for row in train} & {row[1] for row in valid}:
        raise ValueError("shared reader")
    if max(row[0] for row in train) >= min(row[0] for row in valid):
        raise ValueError("time overlap")

    x_bar = Fraction(sum(x for _, _, x, y in train), len(train))
    y_bar = Fraction(sum(y for _, _, x, y in train), len(train))
    spread = sum((x - x_bar) ** 2 for _, _, x, y in train)
    if not spread:
        raise ValueError("constant pages")
    w = sum((x - x_bar) * (y - y_bar) for _, _, x, y in train) / spread
    b = y_bar - w * x_bar

    def mae(slope, intercept):
        return sum(abs(y - (intercept + slope * x)) for _, _, x, y in valid) / len(valid)

    base = mae(0, y_bar)
    line = mae(w, b)
    if base <= line:
        return "mean", base, line, 0, y_bar
    return "line", base, line, w, b


if __name__ == "__main__":
    train = [(1, "A", 1, 5), (2, "B", 2, 7), (3, "A", 3, 9)]
    valid = [(4, "C", 1, 5), (5, "C", 4, 11), (6, "D", 5, 8)]
    result = select_model(train, valid)
    assert result == ("line", Fraction(7, 3), Fraction(5, 3), 2, 3)
    assert select_model(train, [(4, "C", 2, 7)]) == ("mean", 0, 0, 0, 7)
    print(result)
```

同分例只给 2 页，两个候选都预测 7。把验证行的 C 改成 A，或把第 4 天改成第 3 天，两次都应在拟合前被拒绝。用这两条分别定位分组与时间检查。

### 改题复核

改用 MSE 时，mean 得 (4 + 16 + 1)/3 = 7，line 得 (0 + 0 + 25)/3 = 25/3，单位为分钟²。第 6 天 line 差 5 分钟，平方后这一项就超过了 mean 三项的平方和，排名翻转。MSE 对大误差惩罚更重。拿这个排名说 mean 的 MAE 更小，混淆了两种损失。原来按 MAE 做的选择保持不变。

将第 3 天划入验证集，即使日期仍有序，A 已在第 1 天进入训练，不符合新读者目标。实际完成页数要到会话结束才知道，把它当输入会引入未来信息。分组检查不能代替特征可用性检查。

合上答案后，用新训练数据重做，保留原来封存的分数。[返回练习](../知识体系补全/P2-select.md#m10)
