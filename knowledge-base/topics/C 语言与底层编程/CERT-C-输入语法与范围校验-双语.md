# CERT C：输入语法与范围校验 / Input syntax and range validation

把一行十进制文本转成一个有上限的数量。先判断格式，再判断范围。这里仅讨论这一处输入契约。

## 核心知识 / Core ideas

验证应同时覆盖语法和数值范围。“转换得到一个整数”不代表整个输入都合法。先确定允许的语言：这里仅接受一个或多个十进制数字，不接受正负号、空格或尾随字符；上限为1000。处理每个数字之前，检查当前值乘10加该数字是否超限。

English: Validation needs both syntax and range checks. Obtaining an integer does not prove the entire input is valid. This contract accepts one or more decimal digits, with no sign, whitespace or trailing characters, and a maximum of 1000. Check before multiplying and adding the next digit.

## 具体例子 / Example

要求输入是有效的零终止字符串，输出指针有效。失败不改变输出。这里允许前导零；若业务不允许，应另加语法约束。

English: Input must be a valid terminated string and the output pointer valid. Failure preserves the output. Leading zeros are accepted deliberately; reject them separately if required by the application.

```c
#include <assert.h>
#include <stdbool.h>
static bool parse_count(const char *s, unsigned *out) {
    unsigned value = 0;
    if (*s == '\0') return false;
    for (; *s; ++s) {
        if (*s < '0' || *s > '9') return false;
        unsigned digit = (unsigned)(*s - '0');
        if (value > (1000u - digit) / 10u) return false;
        value = value * 10u + digit;
    }
    *out = value;
    return true;
}
int main(void) {
    unsigned n = 9;
    assert(!parse_count("", &n) && n == 9);
    assert(!parse_count("12x", &n) && n == 9);
    assert(!parse_count("-1", &n));
    assert(!parse_count("1001", &n));
    assert(!parse_count("999999999999999999999", &n));
    assert(parse_count("1000", &n) && n == 1000);
    assert(parse_count("00", &n) && n == 0);
}
```

## 常见误区 / Pitfalls

不要把“非数字后停止”误当成“拒绝非法输入”。范围校验也不能代替权限校验：数量合法的请求仍可能未经授权。该解析器不限制输入总长度；若攻击者发送超长全零字符串，仍会消耗线性处理时间，输入层应另设长度限制。

English: Stopping at a nondigit is not the same as rejecting malformed input. Range checks do not establish authorization. This parser has no input-length limit: a very long all-zero string still costs linear time, so an input layer needs its own length bound.

## 从字节流得到完整记录（C-STREAM-PARSE补充）

目标：在调用parse_count前，先证明拿到的是一条完整且未截短的记录。前置：字符串容量、FILE流状态。这里每条记录由换行终止；文件最后一条允许无换行。缓冲区容量cap包含终止零，因此最多接受cap−1个内容字节。空行可以是完整记录，但随后数值解析拒绝它。

状态分层：RECORD表示可提交给解析器；END表示没有更多记录；TOO_LONG与BAD_BYTE分别拒绝过长行和内嵌零；READ_ERROR表示实际读取故障。不能把“缓冲区装满的前半条”当成成功，然后把剩下半条当成下一条。

下面函数放在同一源文件中，复用上方parse_count，不复制它。输入必须是有效的可读流、有效可写缓冲区且cap≥1。失败时缓冲区不提供可解析内容，调用者只能在RECORD状态下解析；parse_count失败时输出值仍保持原值。

```c
#include <stdio.h>
#include <stddef.h>
enum record_status { RECORD, END, TOO_LONG, BAD_BYTE, READ_ERROR };
static enum record_status read_record(FILE *in, char *buf, size_t cap) {
    size_t used = 0;
    int c;
    bool seen = false, too_long = false, bad_byte = false;
    for (;;) {
        c = fgetc(in);
        if (c == EOF || c == '\n') break;
        seen = true;
        if (c == 0) bad_byte = true;
        if (used < cap - 1) buf[used++] = (char)c;
        else too_long = true;
    }
    buf[used] = '\0';
    if (c == EOF && ferror(in)) return READ_ERROR;
    if (c == EOF && !seen) return END;
    if (too_long) return TOO_LONG;
    if (bad_byte) return BAD_BYTE;
    return RECORD;
}
```

`bool` 来自上段的 `stdbool.h`。本例假设 `UCHAR_MAX <= INT_MAX`，所有输入字节都能表示为非负的 `int`，与负值 `EOF` 区分。容量前提不满足时不要调用本函数。它读到行尾或EOF才返回，即便已经发现过长，也会丢弃余下字符以恢复下一条边界。内嵌零不能被静默解释为字符串结束，否则输入“12、零、x”可能被错误地当成12。

例如cap=5，输入`10000\n7\n`：第一次为TOO_LONG，第二次为RECORD，parse_count得到7。输入`1000`后直接EOF：返回RECORD且解析为1000，再读才是END。输入`12x\n`是完整记录RECORD，但数值语法失败；读取成功与解析成功必须分别记录。

保持容量的证明：used初始0，只在used<cap−1时写入并递增，故0≤used≤cap−1，最终终止零位置有效。fgetc的返回值先放int，再判断EOF；不能先存char把流状态与字节混淆。

### 限制与失败策略

此函数空间有界，但丢弃超长行仍需要与行长成正比的时间，并可能等待一个永不结束的流。面对不可信网络输入应另设总字节预算和超时，或发现过长后关闭连接；这会改变恢复策略。普通FILE示例不模拟网络超时。READ_ERROR后不会自动clearerr重试，应由上层决定终止或重新定位。

### 理解练习

1. cap=5时，四位内容后接换行与五位内容后接换行各是什么状态？
2. 为什么不能在第一次装满缓冲区时立即返回RECORD？
3. 流已经读到EOF，同时ferror也置位，应把读到的前缀当最终有效记录吗？

### 答案

<details>
<summary>核对上一组练习</summary>

1. 四位为RECORD，第五个槽放终止零；五位为TOO_LONG。换行不算内容字节。
2. 尚不知下一个字符是换行还是内容，无法区分刚好容纳与被截短；且未恢复下一记录边界。
3. 不应。优先报告READ_ERROR，不把故障截断的前缀认证为完整记录。

</details>

### 来源与实际覆盖

实际读取本地《Modern C (C23 public edition) — Jens Gustedt.pdf》§8.4.5，PDF135–136／书页123–124，支持fgetc/fgets与EOF状态区别；已有[文件读取结束与错误状态](文件读取结束与错误状态-双语.md)作为流状态基础复用。本函数、行协议和状态设计独立编写，不是原书例子。书单5仅所读段落；CERT及其他未读书目仍为独立主题笔记、非原书摘要，也不是完整安全合规实现。

## 三道自测及答案 / Three checks with answers

1. “12x”为何失败？ *Why reject “12x”?*
2. 失败后输出为何不写0？ *Why not output zero on failure?*
3. 接受1000能证明所有输入正确吗？ *Does accepting 1000 prove correctness?*

<details>
<summary>核对三题 / Check your reasoning</summary>

1. 契约要求消费整个合法字符串。 *The contract requires the entire string to be valid.*
2. 保留旧值并返回状态，避免0与错误混淆。 *Preserve the old value and separate status from valid zero.*
3. 不能，还需边界和非法类别测试。有限测试不等于证明。 *No. Test boundaries and invalid classes, and distinguish tests from proof.*

</details>

### 同样的输入能通过两层检查吗？ / Can a record pass both checks?

读取器给每行留 5 个字节，最后一格要放结束符。过长就丢弃本行剩余内容。合法记录再送给上面的数量解析器。开始时保存的数量为 9。

```text
00007
0007
7x
1001
0
```

五行都以换行结束。逐行写下读取结果、是否调用解析器、保存值。若读取器只取每行前四字节就报告成功，哪一行会最先出错？

*Track the reader, the parser and the saved count after each line. What fails first if the reader silently accepts four-byte prefixes?*

<details>
<summary>核对变式 / Check the variation</summary>

1. `00007` 有五个内容字节，读取层返回 `TOO_LONG`，不调用解析器。保留 9。忽略尾部的做法会误把前四个零当完整数量。
2. `0007` 恰好容纳，语法允许前导零，更新为 7。
3. `7x` 读取成功，但 x 违反语法。即使前缀和当前数量恰巧都为 7，也要检查失败状态。
4. `1001` 读取成功，语法合法，数值超限。仍保留 7。
5. `0` 两层都成功，更新为 0。最后一行证明不能把值为零当成失败。

*The stored values are 9, 7, 7, 7, 0. Check both statuses. The third row could conceal a false success if you only inspect the count.*

</details>

<details>
<summary>编写依据与参考范围</summary>

对应 The CERT C Coding Standard 第2版。原书未下载；这是独立学习笔记，不是原书摘要，也不声称满足完整CERT合规要求。主题仅为将外部十进制文本转换为受限数量。

English: An independent note for the unavailable second edition of The CERT C Coding Standard. It is neither a book summary nor a claim of CERT compliance. The topic is converting external decimal text into a bounded count.

</details>
