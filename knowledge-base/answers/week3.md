# 第 3 周参考答案 · 必须选一段

[返回第 3 周独立任务](../零基础前四周学习路线.md#第-3-周从暴力解走到可解释的算法) · [约束估算与暴力对照](../topics/竞赛算法与刷题/约束估算与暴力对照.md) · [循环不变式与归纳证明](../topics/离散数学、证明与逻辑/循环不变式与归纳证明.md)

先保存自己的代码和测试。对照时找出第一次算错的那一步，写下当时的变量值。

## 从手算到代码

`[-3, -1, -2]` 中任何一段多加一个数，和都会变小。选单个 `-1` 最好。`[2, -5, 4, 3]` 中，读到 4 时，重新从 4 开始比接在 `2, -5` 后面好。再接上 3 得到 7。

| 输入 | 读到的数 | 以这个数结尾的最大非空段和 ending | 到目前为止的最大非空段和 best |
|---|---:|---:|---:|
| 第一组 | -3 | -3 | -3 |
| 第一组 | -1 | -1 | -1 |
| 第一组 | -2 | -2 | -1 |
| 第二组 | 2 | 2 | 2 |
| 第二组 | -5 | -3 | 2 |
| 第二组 | 4 | 4 | 4 |
| 第二组 | 3 | 7 | 7 |

下面是本库的参考实现。核对自己的 `week3.py` 时，在仓库根目录运行 `python3 knowledge-base/tools/check_practice.py 3 week3.py`。想单独试参考实现，可另存为 `week3_ref.py`，用 `python3 week3_ref.py` 运行内置测试，保留自己的作答。

```python
def brute_nonempty(values):
    if not values:
        raise ValueError("empty list")
    best = values[0]
    for left in range(len(values)):
        total = 0
        for right in range(left, len(values)):
            total += values[right]
            best = max(best, total)
    return best


def max_nonempty(values):
    if not values:
        raise ValueError("empty list")
    ending = best = values[0]
    for i in range(1, len(values)):
        value = values[i]
        ending = max(value, ending + value)
        best = max(best, ending)
    return best


if __name__ == "__main__":
    from itertools import product

    for solve in (brute_nonempty, max_nonempty):
        assert solve([-3, -1, -2]) == -1
        assert solve([2, -5, 4, 3]) == 7
        try:
            solve([])
        except ValueError:
            pass
        else:
            raise AssertionError("empty list accepted")

    for size in range(1, 6):
        for case in product([-1, 0, 1], repeat=size):
            values = list(case)
            expected = brute_nonempty(values)
            assert values == list(case)
            assert max_nonempty(values) == expected, case
            assert values == list(case)
    print("PASS")
```

`product` 枚举这些数的所有有序组合，允许重复。长度 1 至 5 共 363 组。若断言失败，先看手算预期和原列表是否被改变，再比较两份实现。即便全部通过，仍需解释一般情况。

## 为什么成立

**暴力基线**　固定左端后，每次先加入右端的值再更新最大值，参与比较的区间至少含一项。每个非空连续区间恰有一对左右端点，都会被考察一次。共做 $n(n+1)/2$ 次累加，时间为 $O(n^2)$。

**线性扫描**　处理完前 `i` 项时，`ending` 和 `best` 满足表头的两个定义。

1. 第一项本身是唯一非空段，两者都取它的值。
2. 下一个值为 `value`。以它结尾的段要么只含它，要么接在上一步某个非空后缀之后。后者取原来的最大后缀和加上它即可。两者取大得到新的 `ending`。其余段都在旧前缀里，所以新的 `best` 只需比较旧的 `best` 和新的 `ending`。
3. 剩余项数从 `n - 1` 逐次减至 0。退出时 `best` 覆盖全部候选段。每轮做常数次加法和比较，时间为 $O(n)$。

两种实现均只读原列表，额外保存常数个整数。按每次算术、比较和每个整数占用的空间为常数估计，辅助空间均为 $O(1)$。把扫描循环换成遍历 `values[1:]` 会在 Python 中复制切片，额外占用 $O(n)$ 空间。

## 约束估算自测

1. 两份旧程序都允许空段。空列表上它们都返回 0，新契约要求抛出 `ValueError`。即使只看非空列表，`[-1]` 也能区分两种契约。允许空段得 0，必须非空得 -1。
2. 先插再查会得到 5。每一步都多把当前前缀和自身配了一次，两个空段都被误计。
3. 共 2 个，分别是 `[0, 2)` 和 `[1, 3)`。
4. 小规模对拍只比较了指定输入上的输出。大规模用时和内存还受哈希表开销、读入方式与运行环境影响，应按限制另测。

## 循环不变式自测

1. 保持步骤失效。先加下标会跳过 `A[0]`，最后访问 `A[n]` 还会越界。用 `[7]` 一轮就能复现。
2. 检查条件前，`0 <= i <= n`，且前 `i` 项不含目标。最初已读 0 项。若当前值相等，返回的 `i` 是首次位置。否则下标加一，性质保持，未检查项少一个。走到 `i == n` 时确定没有目标，返回 `-1`。
3. 第一周开始时 `count = total = 0`。每处理完前 `i` 个合法字段，`count == i`，`total` 为它们的分钟数之和。下一项通过校验后，即使为 0，也计一条并加上该值。字段有限，全部通过才返回完整结果。若遇到空字段，解析时抛出 `ValueError`，函数不会返回部分统计。

合上答案，试着用 `[4, -8, 2]` 说明为什么最后应返回 `best`。再按[第 3 周路线](../零基础前四周学习路线.md#第-3-周从暴力解走到可解释的算法)复测。
