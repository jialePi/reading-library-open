# K. N. King：数组长度与半开区间 / Array lengths and half-open ranges

给定 `int a[] = {3, 1, 3, 8};`。要跳过第一项，统计剩下的数里有几个 3。起点改成 `a + 1` 后，还能把长度写成 4 吗？先把允许读取的下标列出来。

*Skip the first element. How many integers may a function read from `a + 1`?*

## 范围 / Scope

会写循环、调用函数就可以开始。读完应能给数组函数写清三件事，分别是从哪里读、最多读多少项、区间为空时做什么。

*Given a starting address, state how many elements are readable and what the function does for an empty range.*

## 从对象到接口 / From object to interface

数组对象存放所有元素。指针值可以指向其中一个元素。从第二项开始，把 `a + 1` 传给形参 `p`，函数从 `p[0]` 开始重新编号。

|原数组下标|值|从 `p = a + 1` 看|
|---:|---:|---|
|0|3|不计入|
|1|1|`p[0]`|
|2|3|`p[1]`|
|3|8|`p[2]`|

只剩 **3 项**，其中一个 3。若传入长度 4，最后一次就会读取 `p[3]`，相当于读 `a[4]`，已经越界。可以形成指向末尾后一位的指针，但不能在那里读取元素。

*The array contains four integers. The suffix begins at `a[1]` and contains three. Reading `p[3]` would dereference the one-past pointer.*

## 核心知识 / Core ideas

半开区间（half-open range）`[lo, hi)` 含左端，不含右端。已知数组长 `n`，先确认 `0 <= lo <= hi <= n`，再传入起点 `a + lo` 和长度 `hi - lo`。右端相同的两个区间 `[0, 4)` 和 `[1, 4)` 长度分别是 4 和 3。

当 `lo == hi` 时，循环执行零次。下例还允许把 `NULL` 和长度 0 一起传入。函数不解引用它，也不对它做指针运算，无需声明零长度数组。

*For a valid half-open range, pass the starting pointer and the length `hi - lo`. This function also accepts a null pointer with length zero.*

## 具体例子 / Worked example

把代码保存为 `count.c`。先读 `main` 中的五条断言，再追踪循环。每轮开始时，`count` 等于前 `i` 项里目标值出现的次数。计数最多为 `n`，无需把整数元素相加。

```c
#include <assert.h>
#include <stddef.h>

static size_t count_value(const int *p, size_t n, int target) {
    size_t count = 0;
    for (size_t i = 0; i < n; ++i)
        if (p[i] == target) ++count;
    return count;
}

int main(void) {
    int a[] = {3, 1, 3, 8};
    size_t n = sizeof a / sizeof a[0];
    assert(count_value(a, n, 3) == 2);
    assert(count_value(a, n, 9) == 0);
    assert(count_value(NULL, 0, 3) == 0);
    assert(count_value(a, 1, 3) == 1);
    assert(count_value(a + 1, n - 1, 3) == 1);
}
```

在文件所在目录运行以下命令。成功时程序安静退出，终端再打印 `PASS`。保留断言，不要定义 `NDEBUG`。

```sh
cc -std=c11 -Wall -Wextra -Werror -pedantic count.c -o count && ./count && echo PASS
```

*Before iteration `i`, the count equals the number of matches in `[0, i)`. The tests cover a full array, an absent value, an empty range, a singleton and a suffix.*

## 常见误区 / Pitfalls

- `i <= n` 会多读一项。即使程序看似正常，越界读取也属于未定义行为。
- 在 `main` 里，`sizeof a` 是整个数组的字节数。函数里 `sizeof p` 只给出指针的字节数。即使把形参写成 `const int p[]`，C 也会将其调整为指针。
- `const` 限制通过 `p` 写入。若另有可写指针指向同一可变数组，仍能通过那条路径修改元素。

*An inclusive upper bound reads past the range. An array parameter adjusts to a pointer, so `sizeof` cannot recover the caller’s array length. The `const` qualifier restricts writes through this access path.*

## 三道自测及答案 / Three checks with answers

1. 长度 4 时最后一个合法下标是多少？*What is the last valid index?*
2. 长度传大了，函数能自动拒绝吗？*Can the function detect an oversized length?*
3. 长度 0 和 1 分别能检查什么？*Which boundary errors can these cases expose?*

**换一个区间**　为原数组的 `[1, 3)` 和 `[4, 4)` 各写一条断言，统计 3 的出现次数。先在纸上标出哪些下标真的会被读取，再把两条断言加到 `main` 末尾。通过标准是下标、长度和计数三者都能对应，且断言通过。

<details>
<summary>核对下标和两条断言 / Check the ranges</summary>

1. 最后下标为 3。*The last index is 3.*
2. 不能。调用者应保证非零长度对应至少这么多个可读整数。*The caller must guarantee that the stated range is readable.*
3. 空区间不读元素，单元素区间恰读一次。用目标值作为唯一元素能查出漏读。*An empty range requires no reads. A matching singleton catches a skipped first element.*

```c
assert(count_value(a + 1, 2, 3) == 1);
assert(count_value(a + 4, 0, 3) == 0);
```

第一条只读原下标 1 和 2，第二条不读任何元素。*The first range reads indices 1 and 2. The second reads nothing.*

</details>

## 学习目标与来源分层 / Goals and source distinctions

书单 1、2、5 共用这篇笔记。书单 2 对应 K. N. King 的 *C Programming: A Modern Approach* 第 2 版。书单 1、2 的原书均未下载。书单 5 的 *Modern C* 第 6.1 节（PDF 第 89–90 页，书页 77–78）仅用于数组对象与指针的区别。长度契约、区间示例和测试为独立编写。

*This note accompanies entries 1, 2 and 5. Books 1 and 2 were unavailable. Only the array-object distinction draws on Modern C section 6.1, PDF pp. 89–90, printed pp. 77–78. The interface and exercises are original.*

**返回 COMP9024**　[2026 T2 第 01 周](../../COMP9024.md#2026-t2-第-01-周) · [2025 T2 第 01 周](../../COMP9024.md#2025-t2-第-01-周)

<!-- reading-path -->

---

[M01 · 第 2/7 讲](../../知识体系补全/30模块核心路线.md#m01)　·　[上一讲 · 从控制流到第一个完整 C 程序](从控制流到第一个完整C程序.md)　·　[下一讲 · Kernighan-Ritchie · 字符串终止与容量（双语）](Kernighan-Ritchie-字符串终止与容量-双语.md)

<!-- /reading-path -->
