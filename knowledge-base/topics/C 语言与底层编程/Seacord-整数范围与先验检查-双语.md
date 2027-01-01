# Effective C：整数范围与先验检查 / Integer ranges and precondition checks

两个非负计数都能放进 `size_t`，它们的和还放得下吗？这里练习在相加前完成检查。

## 核心知识 / Core ideas

机器整数范围有限。做容量运算时，必须在执行可能越界的运算前判断结果能否表示。无符号回绕虽然有定义，但回绕后的较小值可能导致分配容量不足；“语言允许”与“业务结果正确”不同。有符号溢出不能当成可移植的回绕策略。

English: Machine integers have finite ranges. Check representability before an operation that could exceed the range. Defined unsigned wraparound can still produce an undersized allocation, so defined behavior is not necessarily correct behavior. Signed overflow is not a portable wrapping strategy.

## 具体例子 / Worked example

用最大值减去第二项，判断第一项是否仍能加入。由于第二项本身在size_t范围内，减法不会下溢。输出指针必须有效，失败时输出值保持不变。

English: Subtract the second operand from the maximum and compare the first operand against the remaining space. The subtraction cannot underflow because the second operand is representable. The output pointer must be valid and remains unchanged on failure.

```c
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <stddef.h>
static bool add_size(size_t a, size_t b, size_t *out) {
    if (a > SIZE_MAX - b) return false;
    *out = a + b;
    return true;
}
int main(void) {
    size_t out = 17;
    assert(!add_size(SIZE_MAX, 1, &out) && out == 17);
    assert(add_size(SIZE_MAX, 0, &out) && out == SIZE_MAX);
    assert(add_size(8, 5, &out) && out == 13);
    assert(add_size(0, 0, &out) && out == 0);
}
```

## 常见误区 / Pitfalls

检查了加法不等于检查了后续乘法。元素数量乘以每元素字节数仍需单独检查。先把负数转换到无符号类型再验证，也可能丢掉原来需要拒绝的负数语义。解析外部输入时先验证符号、格式、范围，再进入计数运算。

English: Checked addition does not protect later multiplication. Element-count times element-size needs its own check. Converting a negative input to an unsigned type before validation may lose the original invalid-input meaning. Validate syntax, sign and range before treating external input as a count.

## 三道自测及答案 / Three checks with answers

1. 最大值加0应成功吗？ *Should maximum plus zero succeed?*
2. 可以先做有符号加法再看结果是否变小吗？ *Can signed overflow be detected portably by adding first and checking for a smaller result?*
3. 算术检查通过代表一定能分配内存吗？ *Does representability guarantee allocation success?*

<details>
<summary>核对三题 / Check your reasoning</summary>

1. 应成功，结果可表示。 *Yes. It is representable.*
2. 不可以据此实现可移植溢出检测。 *No.*
3. 不代表，分配仍可能失败。 *No. Allocation can still fail.*

</details>

### 先乘还是先检验？ / Check before multiplying

用只能表示 0 到 255 的纸上计数器。每条记录占 6 格，另有固定的 9 格表头。想装 n 条。禁止先做超出范围的运算。推导一个只用减法、整除和比较的判断。找出刚好能装下与刚好装不下的 n。

如果表头大小也来自输入，且可能超过 255，第一步应该检查什么？

*Derive a precondition for fitting n six-unit records and a nine-unit header. What comes first if the header itself can be too large?*

<details>
<summary>核对变式 / Check the variation</summary>

先确认各输入为非负整数，表头 h 在 0 到 255 之间，每条大小为正。余量 `255 − h` 此时才有意义。能放下当且仅当 `n ≤ (255 − h) // 6`，整除向下取整。

h 为 9 时，余量 246，最多 41 条，正好占 255 格。第 42 条让数学总数变成 261。程序应在执行乘加前就拒绝它。若拿 42 先乘 6 得 252，单独的乘法检查仍会通过，最后加 9 才越界。

*Validate the header before subtraction. The limit is 41. For 42 records the product fits, but adding the header would exceed 255.*

</details>

<details>
<summary>编写依据与参考范围</summary>

对应 Robert C. Seacord 的 Effective C 第2版。未取得原书；这是按主题独立编写的学习单，不是书籍摘要。只讨论非负计数使用size_t时的安全加法，不覆盖全部整数转换规则。

English: This independent note accompanies the unavailable second edition of Effective C. It covers checked size_t addition for nonnegative counts, not the complete set of integer conversion rules or a summary of the book.

</details>
