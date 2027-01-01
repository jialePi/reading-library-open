# C基础练习 / C fundamentals exercises

依据现有书单ID 2、3、4的独立学习笔记设计，不是原书习题。先完成题目区，再看文末答案。统一使用C11；size_t的最大值记为SIZE_MAX，不假定机器位数。代码与公式不重复翻译。

These original exercises use the existing notes, not textbook exercise sets. Work through the questions before reading the answers. Assume C11 and no fixed machine word size. SIZE_MAX is the maximum size_t value.

## 题目区 / Questions

### 1. 判断调用是否满足数组契约 / Judge array contracts

对应：[ID 2：数组边界](topics/C%20%E8%AF%AD%E8%A8%80%E4%B8%8E%E5%BA%95%E5%B1%82%E7%BC%96%E7%A8%8B/King-%E6%95%B0%E7%BB%84%E9%95%BF%E5%BA%A6%E4%B8%8E%E5%8D%8A%E5%BC%80%E5%8C%BA%E9%97%B4-%E5%8F%8C%E8%AF%AD.md)。

有数组 `int a[3] = {5, 0, 5};`。函数count_value的契约是：n大于0时，指针指向至少n个有效整数；n为0时不解引用指针。行为是统计前n个元素中等于目标值的数量。

分别判断下列调用是否满足契约。满足时写出结果；不满足时说明原因，不猜测运行结果，不执行它。这里NULL是空指针，a+1指向第二个元素。

|调用 / Call|你的判断及结果 / Your judgment and result|
|---|---|
|count_value(a, 3, 5)| |
|count_value(a + 1, 2, 5)| |
|count_value(a + 1, 3, 5)| |
|count_value(NULL, 0, 5)| |

English: Classify each call under the stated contract. For valid calls give the count; for invalid calls explain why without executing them or guessing their output.

### 2. 追踪字符串状态 / Trace string state

对应：[ID 3：字符串容量](topics/C%20%E8%AF%AD%E8%A8%80%E4%B8%8E%E5%BA%95%E5%B1%82%E7%BC%96%E7%A8%8B/Kernighan-Ritchie-%E5%AD%97%E7%AC%A6%E4%B8%B2%E7%BB%88%E6%AD%A2%E4%B8%8E%E5%AE%B9%E9%87%8F-%E5%8F%8C%E8%AF%AD.md)。

使用笔记中的copy_text契约：容量为0或n不小于容量时返回false，目标完全不变；否则复制n个字节并添加终止符。源和目标有效且不重叠。按以下顺序操作，每步填写返回值、out的全部四个字节，以及作为C字符串的内容。初始缓冲区是四字节，不只是显示的三个字符。

```c
char out[4] = "dog";
/* In order, using the copy_text contract stated above: */
copy_text(out, sizeof out, "cats", 4);
copy_text(out, sizeof out, "hi", 2);
copy_text(out, sizeof out, "", 0);
```

English: Trace all four destination bytes after each call, as well as the Boolean return and visible C string. Use the stated contract; unused trailing bytes are part of the requested state.

### 3. 判断容量是否可表示 / Decide representability

对应：[ID 4：整数安全](topics/C%20%E8%AF%AD%E8%A8%80%E4%B8%8E%E5%BA%95%E5%B1%82%E7%BC%96%E7%A8%8B/Seacord-%E6%95%B4%E6%95%B0%E8%8C%83%E5%9B%B4%E4%B8%8E%E5%85%88%E9%AA%8C%E6%A3%80%E6%9F%A5-%E5%8F%8C%E8%AF%AD.md)。

要求add_size返回“数学和是否能由size_t表示”。失败时不改输出；成功时写出精确结果。每组独立开始，out都初始化为23。请给出返回值及最终out，结果可用SIZE_MAX表达，不要假定其十进制数值。

|a|b|返回值与out / Return and out|
|---|---|---|
|0|0| |
|SIZE_MAX|0| |
|SIZE_MAX|1| |
|SIZE_MAX - 2|2| |
|SIZE_MAX - 2|3| |

English: For each independent pair, determine representability and the resulting output under the contract. Each case starts with out equal to 23. Use symbolic SIZE_MAX rather than assuming a word size.

### 4. 修复遍历边界 / Repair traversal bounds

对应：[ID 2：数组边界](topics/C%20%E8%AF%AD%E8%A8%80%E4%B8%8E%E5%BA%95%E5%B1%82%E7%BC%96%E7%A8%8B/King-%E6%95%B0%E7%BB%84%E9%95%BF%E5%BA%A6%E4%B8%8E%E5%8D%8A%E5%BC%80%E5%8C%BA%E9%97%B4-%E5%8F%8C%E8%AF%AD.md)。

**故意有错，仅静态分析；不要运行下列函数。 / Intentionally faulty: inspect only; do not execute.**

```c
size_t count_bad(const int *a, size_t n, int target) {
    size_t count = 0;
    for (size_t i = 0; i <= n; ++i)
        if (a[i] == target) ++count;
    return count;
}
```

输入契约与第1题一致。修复函数，使空输入返回0，非空输入只检查有效元素。提交修改和理由，并设计至少三个测试，覆盖空输入、单元素、多个匹配。不要通过更改调用者的长度来掩盖函数错误。

English: Repair the loop to honor question one's contract. Explain the change and propose empty, single-element and multiple-match tests. Do not conceal the defect by changing the caller's length.

### 5. 修复复制接口 / Repair a copying interface

对应：[ID 3：字符串容量](topics/C%20%E8%AF%AD%E8%A8%80%E4%B8%8E%E5%BA%95%E5%B1%82%E7%BC%96%E7%A8%8B/Kernighan-Ritchie-%E5%AD%97%E7%AC%A6%E4%B8%B2%E7%BB%88%E6%AD%A2%E4%B8%8E%E5%AE%B9%E9%87%8F-%E5%8F%8C%E8%AF%AD.md)、[ID 4：整数安全](topics/C%20%E8%AF%AD%E8%A8%80%E4%B8%8E%E5%BA%95%E5%B1%82%E7%BC%96%E7%A8%8B/Seacord-%E6%95%B4%E6%95%B0%E8%8C%83%E5%9B%B4%E4%B8%8E%E5%85%88%E9%AA%8C%E6%A3%80%E6%9F%A5-%E5%8F%8C%E8%AF%AD.md)。

**故意有错，仅静态分析；不要运行下列函数。 / Intentionally faulty: inspect only; do not execute.**

```c
bool copy_bad(char *dst, size_t cap, const char *src, size_t n) {
    if (n > cap) return false;
    for (size_t i = 0; i < n; ++i) dst[i] = src[i];
    dst[n] = '\0';
    return true;
}
```

要求：cap大于0时dst有cap字节可写；n大于0时src有n字节可读；有效范围不重叠。容量不足必须返回false且一个字节也不改，禁止静默截断。零长度输入也要遵守此契约；零大小范围允许空指针。

提交修复，并分别说明“长度等于容量”“空文本且容量为1”“空文本且容量为0”的行为。容量判断必须对所有size_t值成立，不用可能回绕的加法作为判断依据。

English: Repair copying so that success includes termination and insufficient capacity leaves every byte untouched. Explain equal length/capacity and empty text with capacity one or zero. The size test must work across the full size_t range without a potentially wrapping addition.

### 6. 综合：计算文本分配容量 / Combined capacity calculation

对应：[ID 4：整数安全](topics/C%20%E8%AF%AD%E8%A8%80%E4%B8%8E%E5%BA%95%E5%B1%82%E7%BC%96%E7%A8%8B/Seacord-%E6%95%B4%E6%95%B0%E8%8C%83%E5%9B%B4%E4%B8%8E%E5%85%88%E9%AA%8C%E6%A3%80%E6%9F%A5-%E5%8F%8C%E8%AF%AD.md)、[ID 3：字符串容量](topics/C%20%E8%AF%AD%E8%A8%80%E4%B8%8E%E5%BA%95%E5%B1%82%E7%BC%96%E7%A8%8B/Kernighan-Ritchie-%E5%AD%97%E7%AC%A6%E4%B8%B2%E7%BB%88%E6%AD%A2%E4%B8%8E%E5%AE%B9%E9%87%8F-%E5%8F%8C%E8%AF%AD.md)。

只计算容量，不分配、不读取字符串。a和b分别是两段文本的字节长度；需要同时容纳两段以及一个终止符。out是有效输出指针，失败时必须保持原值。输出容量必须等于数学意义下的a加b加1且可由size_t表示。

**故意有错，仅静态分析；不要把下列函数作为正确性测试运行。 / Intentionally faulty: inspect only; do not run as a correctness test.**

```c
bool capacity_bad(size_t a, size_t b, size_t *out) {
    *out = a + b + 1;
    return *out >= a;
}
```

写一个满足契约的替代函数，不改变输入类型。用逻辑推理给出原函数会违反契约的输入；为修复版设计普通值、恰好最大值、超过最大值及失败输出不变的测试。不得实际尝试分配SIZE_MAX字节。

English: Replace this function with a checked calculation for both lengths plus one terminator, preserving output on failure. Reason about a counterexample without executing the faulty function. Test ordinary, exact-limit and excessive sizes, without allocating large buffers.

---

## 答案与解释 / Answers and explanations

### 1. 数组契约答案 / Array answers

四行分别：满足、结果2；满足、结果1；不满足，从第二个元素起只剩两个有效元素却声称长度3；满足、结果0。长度参数是调用者的承诺，不是内存检测机制。第三行不运行，也没有可依赖的预期返回值。

English: The rows are valid/count two; valid/count one; invalid because only two elements remain; valid/count zero. A length is a caller promise, not a memory check. The invalid call has no dependable expected result and is not executed.

### 2. 字符串追踪答案 / String trace answers

|步骤 / Step|返回 / Return|全部字节 / All bytes|字符串 / String|
|---|---|---|---|
|复制cats|false|`{'d','o','g','\0'}`|dog|
|复制hi|true|`{'h','i','\0','\0'}`|hi|
|复制空文本|true|`{'\0','i','\0','\0'}`|空 / empty|

第一次失败完全保留原内容。第二次只写前三个字节。第三次只写第0字节；字符串变空不代表缓冲区全部清零。

English: Failure preserves every byte. The second call writes only three bytes; the third writes only byte zero. An empty string does not imply an entirely zeroed buffer.

### 3. 整数判断答案 / Integer answers

依次为：true/0；true/SIZE_MAX；false/23；true/SIZE_MAX；false/23。检查的对象是数学和能否表示，不是回绕后的机器结果。对失败案例，必须在写out之前拒绝。

English: Results are true/zero; true/SIZE_MAX; false/23; true/SIZE_MAX; false/23. Check mathematical representability rather than the wrapped result, and reject before modifying output.

### 4. 遍历修复解释 / Traversal repair

循环上界改为严格小于n，见文末统一代码的count_fixed。原条件会检查a[n]；n为0时也会进入循环，违背空输入不解引用的契约。测试空输入、匹配及不匹配单元素、多个匹配；有效后缀也应正确处理。

English: Use a strict upper bound, as in count_fixed below. The faulty condition accesses a[n] and even enters for zero length. Tests cover empty input, matching and nonmatching singletons, multiple matches and a valid suffix.

### 5. 复制修复解释 / Copy repair

先拒绝cap为0或n不小于cap，见copy_fixed。长度等于容量时无法再写终止符；容量1的空文本成功并写一个零字节；容量0失败且不访问指针。该比较不计算n加1，因此不会在检查时回绕。

English: Reject zero capacity or length at least capacity, as in copy_fixed. Equal length leaves no terminator slot; empty text fits capacity one but not zero. The test does not evaluate a potentially wrapping length-plus-one expression.

### 6. 容量修复解释 / Capacity repair

分两次检查加法，并且只在全部成功后写调用者输出。中间结果必须放在局部变量，不可让第二次失败后留下部分结果。见capacity_fixed。

原函数在a为0、b为SIZE_MAX时，赋值转换得到0，比较却报告true；在a为SIZE_MAX、b为0时即使报告false，也已经破坏输出。这里只做无符号值及赋值转换的静态推理，不运行原函数。有符号溢出不能照此推理为可移植回绕。

English: Check both additions with local intermediate results, committing the caller's output only after both succeed. With zero and SIZE_MAX the faulty function stores zero and reports success; with SIZE_MAX and zero it overwrites output despite failure. These are static arguments about unsigned values and conversion, not executions of the faulty function or rules for signed overflow.

### 统一可运行参考与测试 / Runnable reference and tests

下面是完整C11程序，只有安全调用与修复函数；不含上述故意有错的函数。最大值测试仅操作整数，不申请大内存。正常运行无输出，任一断言失败会终止程序。不要定义NDEBUG，否则assert里的检查与调用会被跳过。

English: This complete C11 program contains safe calls and repaired functions only. Limit tests manipulate integers, not large allocations. Success produces no output; a failed assertion terminates the program. Do not define NDEBUG, which would remove assertions and calls inside them.

```c
#include <assert.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <string.h>

static size_t count_fixed(const int *a, size_t n, int target) {
    size_t count = 0;
    for (size_t i = 0; i < n; ++i)
        if (a[i] == target) ++count;
    return count;
}
static bool copy_fixed(char *dst, size_t cap, const char *src, size_t n) {
    if (cap == 0 || n >= cap) return false;
    for (size_t i = 0; i < n; ++i) dst[i] = src[i];
    dst[n] = '\0';
    return true;
}
static bool add_fixed(size_t a, size_t b, size_t *out) {
    if (a > SIZE_MAX - b) return false;
    *out = a + b;
    return true;
}
static bool capacity_fixed(size_t a, size_t b, size_t *out) {
    size_t total, capacity;
    if (!add_fixed(a, b, &total)) return false;
    if (!add_fixed(total, 1, &capacity)) return false;
    *out = capacity;
    return true;
}
int main(void) {
    int a[] = {5, 0, 5};
    assert(count_fixed(a, 3, 5) == 2);
    assert(count_fixed(a + 1, 2, 5) == 1);
    assert(count_fixed(NULL, 0, 5) == 0);
    assert(count_fixed(a, 1, 5) == 1);
    assert(count_fixed(a, 1, 9) == 0);

    char out[4] = "dog";
    const char step1[4] = {'d','o','g','\0'};
    const char step2[4] = {'h','i','\0','\0'};
    const char step3[4] = {'\0','i','\0','\0'};
    assert(!copy_fixed(out, sizeof out, "cats", 4));
    assert(memcmp(out, step1, 4) == 0);
    assert(copy_fixed(out, sizeof out, "hi", 2));
    assert(memcmp(out, step2, 4) == 0);
    assert(copy_fixed(out, sizeof out, "", 0));
    assert(memcmp(out, step3, 4) == 0);
    char empty[1] = {'x'};
    assert(copy_fixed(empty, 1, NULL, 0) && empty[0] == '\0');
    assert(!copy_fixed(NULL, 0, NULL, 0));
    assert(!copy_fixed(out, 0, NULL, 0));
    assert(memcmp(out, step3, 4) == 0);

    const size_t left[] = {0, SIZE_MAX, SIZE_MAX, SIZE_MAX-2, SIZE_MAX-2};
    const size_t right[] = {0, 0, 1, 2, 3};
    const bool ok[] = {true, true, false, true, false};
    const size_t expected[] = {0, SIZE_MAX, 23, SIZE_MAX, 23};
    for (size_t i = 0; i < 5; ++i) {
        size_t result = 23;
        assert(add_fixed(left[i], right[i], &result) == ok[i]);
        assert(result == expected[i]);
    }
    size_t result = 23;
    assert(capacity_fixed(2, 3, &result) && result == 6);
    assert(capacity_fixed(0, 0, &result) && result == 1);
    assert(capacity_fixed(SIZE_MAX-2, 1, &result) && result == SIZE_MAX);
    result = 23;
    assert(!capacity_fixed(0, SIZE_MAX, &result) && result == 23);
    assert(!capacity_fixed(SIZE_MAX, 0, &result) && result == 23);
    assert(!capacity_fixed(SIZE_MAX, 1, &result) && result == 23);
    return 0;
}
```

## 验证记录 / Verification

已将文末完整参考程序以C11、严格警告（-Wall -Wextra -Werror -pedantic）、AddressSanitizer及UndefinedBehaviorSanitizer编译运行，全部断言通过且无输出。只运行参考程序，三段故意有错的函数及第1题无效调用均未运行。6题、对应链接与原笔记未修改已检查。有限测试不等于所有输入的正确性证明。

The reference program compiled with strict C11 warnings, ASan and UBSan and passed all assertions without output. No deliberately faulty function or invalid call was executed. All six questions and note links were checked; source notes are unchanged. Finite tests are not a universal correctness proof.
