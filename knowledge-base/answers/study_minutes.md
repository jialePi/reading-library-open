# 学习时长统计 · 参考答案

[返回第一课](../topics/Python%20与数据科学/从输入到可验证的小程序.md)　·　[前四周路线](../零基础前四周学习路线.md)

先保存自己的程序和测试结果。对照时记下第一处差异，找一个能复现它的最短输入。看过解法后，下一次换一组数据，独立重写。

## 填空与修改

依次填 `1` 和 `minutes`。三次累加得到 `(3, 8)`。改题时先置 `first = 0`，在每轮计数后检查 `if minutes == 0 and first == 0:`，条件成立才执行缩进的 `first = count`。循环结束后返回 `first`。

|输入|每轮结束时的 first|理由|
|---|---|---|
|`8,0,0`|0 → 2 → 2|第三轮已经有记录。若不检查旧记录会误报 3。|
|`0,8`|1 → 1|第一个位置就是 1。|
|`8,6`|0 → 0|没有零分钟记录。|
|`0,,8`|1 → 报错|即使已找到位置，第二项也必须校验。|

[回到循环练习](../topics/Python%20与数据科学/从输入到可验证的小程序.md#填空与修改)后，合上答案再换数据。

## 四道自测

1. `"0, 0"` 返回 `(2, 0)`。两条记录都有效。用 `if minutes:` 决定是否计数会漏掉整数零。
2. `"5,".split(",")` 得到 `["5", ""]`，`"".split(",")` 得到 `[""]`。两者都有空字段，都应抛出 `ValueError`。
3. 若返回 `(条数, 总分钟数, 达标条数)`，两个结果分别为 `(3, 55, 2)` 和 `(1, 0, 0)`。循环前把达标条数设为零，每个字段校验并转换成功后，判断 `minutes >= 20` 再加一。恰好 20 的例子能测出误写成 `>` 的问题。
4. `int("1_0")` 得到 `10`，`int("+3")` 得到 `3`。转换后无法知道原文本里有没有下划线或加号，所以要先检查字符和长度。空字段在调用 `int("")` 时也会报错，提前检查可以给出更具体的提示。

## 独立任务与迁移题

下面的代码可以单独运行。先把它保存到一个新文件 `reference.py`，保留自己的作答。运行 `python3 reference.py`。若断言全部成立，程序会输出 `PASS`。它检验的是下面这份参考实现。

```python
def parse(raw):
    values = []
    for field in raw.split(","):
        token = field.strip()
        if not (1 <= len(token) <= 9 and token.isascii() and token.isdecimal()):
            raise ValueError("expected 1 to 9 ASCII digits")
        values.append(int(token))
    return values


def summarize(raw):
    values = parse(raw)
    count = 0
    total = 0
    peak = values[0]
    for value in values:
        count += 1
        total += value
        if value > peak:
            peak = value
    return count, total, peak


def first_peak(raw):
    values = parse(raw)
    best = 0
    for i, value in enumerate(values):
        if value > values[best]:
            best = i
    return best + 1


assert summarize("2,5,2") == (3, 9, 5)
assert summarize("0,0") == (2, 0, 0)
assert summarize(" 03,7,7 ") == (3, 17, 7)
assert summarize("999999999") == (1, 999999999, 999999999)
assert first_peak(" 03,7,7 ") == 2
assert first_peak("0,0") == 1
for raw in ["", "5,", "2,,3", "2,-1", "1_0", "+3", "２", "2.5", "0000000000"]:
    for function in (summarize, first_peak):
        try:
            function(raw)
        except ValueError:
            continue
        raise AssertionError(f"{function.__name__} accepted {raw!r}")
print("PASS")
```

**为什么能取第一项？** `split(",")` 至少产生一个字段，空字段会报错。所以只要 `parse` 正常返回，列表就至少有一个数。Python 的列表下标从 0 开始，`values[0]` 就是第一个数。这里先把数据存入列表，让两道题共用一套校验规则。

**怎样检查最大值？** 对 `2,5,2`，三个状态依次为 `(1, 2, 2)`、`(2, 7, 5)`、`(3, 9, 5)`。每处理完一条，`peak` 都是目前见过的最大值。新值更大时才替换，其他情况保留原值。

**并列时为什么取首次？** `enumerate` 同时给出下标和值。只在严格变大时更新 `best`，相等时就能保留较早的下标。题目要求从 1 报位置，所以最后要加一。

## 文件任务自测

1. 把第二条 Math 记录从 15 改为 0 后，共 4 条，合计 45 分钟，其中 Math 20 分钟。
2. 第 3 行的负数使整份输入无效。标准输出应为空，错误提示要指出第 3 行，退出码为 2。
3. 第一次碰到某个学科时，字典里还没有这个键，直接取值会抛出 `KeyError`。`by_subject.get(subject, 0)` 能在第一次累加时提供起点 0。

[回到第一课](../topics/Python%20与数据科学/从输入到可验证的小程序.md)按评分表安排复测。
