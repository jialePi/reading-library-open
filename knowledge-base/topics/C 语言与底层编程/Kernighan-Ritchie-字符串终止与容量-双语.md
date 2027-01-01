# K&R：字符串终止与容量 / String termination and capacity

`char out[4]` 能存下 `"cat"`。如果改成 `"cats"`，明明还是四个字母，为什么就放不下了？先在纸上画出四个字节，填完字母后再找一个位置写入字符串的结束标志。

**前置要求**：理解 C 语言字符数组、`size_t` 与指针基础。

---

## 1. 为什么“3 个字符”需要至少 4 字节？

在 C 语言中，字符串并不是一种自带长度字段的独立数据类型，而是一段**以零字节（`'\0'`）结尾的连续字节序列**：
- **逻辑字节长度**：从起始位置到第一个 `'\0'` 之前的字节数（不包含 `'\0'` 本身）。例如 `"cat"` 的逻辑长度是 `3`。
- **最小存储容量**：至少需要 `逻辑字节长度 + 1` 字节，因为末尾必须留出 1 个字节存放 `'\0'`。所以 `"cat"` 至少需要 4 字节空间。

|下标|0|1|2|3|
|---|---|---|---|---|
|存入 `"cat"`|`'c'`|`'a'`|`'t'`|`'\0'`|
|放入四个字母|`'c'`|`'a'`|`'t'`|`'s'`|

第二行四个字节可以作为一段定长数据传递，但缺少终止符，不能直接当成 C 字符串。数字字符 `'0'` 也不能充当零字节。

> **常见误区**：字节长度不等于 Unicode 字符数！在 UTF-8 编码下，一个汉字或特殊符号往往占 2~4 个字节，因此“字符个数”和“需要多少字节的存储空间”不能混为一谈。

---

## 2. 安全复制示例：显式传入长度与容量

`n` 是要复制的正文字节数，`cap` 是目标缓冲区的总容量。空间不够时返回 `false`，保留原内容。先预测第一次调用失败后 `out` 里的字符串，再把程序保存为 `copy.c`。

```c
#include <assert.h>
#include <stdbool.h>
#include <stddef.h>
#include <string.h>
static bool copy_text(char *dst, size_t cap, const char *src, size_t n) {
    if (cap == 0 || n >= cap) return false;
    for (size_t i = 0; i < n; ++i) dst[i] = src[i];
    dst[n] = '\0';
    return true;
}
int main(void) {
    char out[4] = "old";
    assert(!copy_text(out, sizeof out, "abcd", 4));
    assert(strcmp(out, "old") == 0);
    assert(copy_text(out, sizeof out, "cat", 3));
    assert(strcmp(out, "cat") == 0);
    assert(copy_text(out, sizeof out, "", 0));
    assert(out[0] == '\0');
    assert(!copy_text(out, 0, "", 0));
}
```

在文件所在目录运行 `cc -std=c11 -Wall -Wextra -Werror -pedantic copy.c -o copy && ./copy && echo PASS`。保留断言。预期只打印 `PASS`。

使用这个接口时需要注意三条契约：
1. `src` 在 `[0, n)` 范围内必须可读，`dst` 在 `[0, cap)` 范围内必须可写，且两块内存**不能重叠**；
2. 如果 `src` 中间本身就混入了零字节 `'\0'`，后续把它当作 C 字符串读取时会在第一个零字节处提前结束（本例假设输入文本不含内部零字节）；
3. **不静默截断**：当 `cap == 0 || n >= cap` 时函数选择直接失败返回，而不是悄悄截断字符串——这是一种明确的接口设计选择，调用方必须知晓并处理返回值。

> **细节提醒**：注意判断条件写的是 `n >= cap` 而不是 `n + 1 > cap`。直接比较 `n >= cap` 可以避免 `n + 1` 在极端情况下发生整数溢出。

---

## 3. 常见陷阱

- **只按文本长度分配空间**：分配了恰好 `n` 字节却忘了给 `'\0'` 留位置，写入终止符时就会发生 1 字节写越界。
- **把未保证终止的缓冲区交给标准字符串函数**：像 `strlen`、`strcmp`、`printf("%s", ...)` 这类函数都要求传入有效的字符串。`strcmp` 可能在第一个不同字节处就停止。即使某次运行提前停止，也不能保证未终止的缓冲区可以安全传入。

---

## 4. 自测与练习

先写下三个判断，再改一次代码验证。

1. 空字符串 `""` 至少需要多少字节的存储空间？
2. 为什么当 `n == cap` 时 `copy_text` 必须判定为失败？
3. 为什么判断容量时写 `n >= cap` 比写 `n + 1 > cap` 更安全？

**改题**　把 `out` 改成 `char out[3] = "ok";`。只尝试复制 `"cat"` 的 3 个正文字节。写两条断言，分别检查返回值和失败后保留的内容。

<details>
<summary>点击查看自测答案</summary>

1. 至少 **1 个字节**（用来存放零字节 `'\0'`）。
2. 因为写入 `n` 个正文字节后，已经占满了 `[0, cap)` 全部位置，没有多余空间存放末尾的 `'\0'`。
3. 若加法按 `size_t` 计算，且 `n` 已是该类型的最大值 `SIZE_MAX`，加 1 就会回绕成 0。直接比较 `n >= cap` 可避开这次加法。

把 `main` 的函数体换成以下三行。越界写之前就应返回，两个断言必须同时通过。

```c
char out[3] = "ok";
assert(!copy_text(out, sizeof out, "cat", 3));
assert(strcmp(out, "ok") == 0);
```

</details>

---

<details>
<summary>英文对照与来源说明 / English Summary & Scope</summary>

- **Scope / 范围**：对应 *The C Programming Language* 第 2 版。原书未下载；本文独立讲解字节字符串的终止符与目标容量，不声称重现原书实现。
- **English Summary**：
  - *Scope*: This independently authored note accompanies the unavailable second edition of *The C Programming Language*. It explains byte-string termination and destination capacity, without reconstructing the book's implementation.
  - *Core ideas*: A C string ends with a zero byte. Its logical byte length excludes the terminator, but capacity includes it. Three ASCII characters therefore require at least four bytes. Byte length is not a Unicode character count; UTF-8 characters may occupy multiple bytes.
  - *Worked example*: The function accepts an explicit byte length and leaves the destination untouched on insufficient capacity. Source and destination ranges must be valid and nonoverlapping. An embedded zero would end subsequent C-string interpretation early; the example has none.
  - *Pitfalls*: Allocating exactly the text length omits the terminator. Passing a buffer without guaranteed termination to a string-scanning function can scan beyond valid storage. This interface rejects insufficient capacity rather than silently truncating; callers must know that contract.
  - *Three checks with answers*: (1) At least one zero byte. (2) There is no room for the terminator. (3) Comparing `n >= cap` avoids a potentially overflowing `n + 1` calculation.

</details>

<!-- reading-path -->

---

[M01 · 第 3/7 讲](../../知识体系补全/30模块核心路线.md#m01)　·　[上一讲 · King · 数组长度与半开区间（双语）](King-数组长度与半开区间-双语.md)　·　[下一讲 · 作用域与对象生存期](作用域与对象生存期.md)

<!-- /reading-path -->
