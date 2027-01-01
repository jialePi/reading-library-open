# BOOK 消息小实验参考答案

[返回实验](../知识体系补全/P1-c.md) · [P1 项目](../知识体系补全/P1.md)

## M01

[回到单条消息题](../知识体系补全/P1-c.md#m01) · [M01 核心路线](../知识体系补全/30模块核心路线.md#m01)

`BOOK ` 占 5 字节，末尾的空格、数量和 LF 共占 3 字节。总长度 n 应当在 9 到 16 之间。先确认 n 再算 n−8，避免无符号整数下溢。编号占半开区间 [5, n−3)，最大 8 字节，复制到独立数组后还需要 1 字节放终止符。

**改题核对**　缓冲区里有 `BOOK K1 2\nX`，长度参数给 10 时只检查到 LF，成功。长度给 11 时末尾是 X，失败。`BOOK K1 2\0\n` 中的 NUL 属于输入，不能提前停止扫描。按完整长度检查会发现数量位置不合法。所有校验都在写入输出参数之前完成，失败沿途都不会改动调用者的数据。

## M13

[回到进程题](../知识体系补全/P1-c.md#m13) · [M13 核心路线](../知识体系补全/30模块核心路线.md#m13)

**不变式**　每轮读入前，`count` 和 `total` 只统计已经完整验证的行，`line[0..used)` 存放尚未遇到 LF 的字节。新行通过后才更新统计量并清空长度。编号重复也计数，因为这里汇总的是消息。最多 1000 行，每行至多 9 个座位，故总和不超过 9000。

`fgetc` 返回 `int`。先比较 EOF，再转换字节。读循环结束后检查 `ferror` 和残留长度。即使前 999 条正确，最后还有半行也要失败。把打印推迟到确认输入结束之后，就不会在输入失败时输出半份结果。若输出设备本身出错，程序只能报告失败，不能收回已经写出的字节。

**改题核对**　完整一行后接 `BOOK A 1` 并关闭写端，残留 8 字节，退出 2，标准输出为空。再补一个 LF 后关闭写端就有两条完整消息。若父进程既不再写也不关闭写端，子进程可能一直等在下一次读取。父进程要关闭所有写端，设置超时并检查退出状态和结果格式，才能决定是否使用汇总结果。

## 完整参考程序

保留自己的 `parser.c`，把下面代码另存为根目录 `parser_reference.c`。运行 `python3 knowledge-base/tools/check_p1_c.py parser_reference.c`。独立完成前看过参考代码，请换输入重新作答。

```c
#include <stdio.h>
#include <string.h>

int parse_book(const unsigned char *data, size_t n, char id[9], int *seats)
{
    if (n < 9 || n > 16 || memcmp(data, "BOOK ", 5) != 0)
        return 0;
    if (data[n - 3] != ' ' || data[n - 1] != '\n')
        return 0;
    if (data[n - 2] < '1' || data[n - 2] > '9')
        return 0;

    for (size_t i = 5; i < n - 3; ++i) {
        unsigned char c = data[i];
        int upper = c >= 'A' && c <= 'Z';
        int digit = c >= '0' && c <= '9';
        if (!upper && (i == 5 || !digit))
            return 0;
    }
    size_t length = n - 8;
    memcpy(id, data + 5, length);
    id[length] = '\0';
    *seats = data[n - 2] - '0';
    return 1;
}

int main(void)
{
    unsigned char line[16];
    size_t used = 0;
    int count = 0, total = 0;
    int ch;
    while ((ch = fgetc(stdin)) != EOF) {
        if (used == sizeof line)
            return 2;
        line[used++] = (unsigned char)ch;
        if (ch == '\n') {
            char id[9];
            int seats;
            if (count == 1000 || !parse_book(line, used, id, &seats))
                return 2;
            ++count;
            total += seats;
            used = 0;
        }
    }
    if (ferror(stdin) || used != 0 || count == 0)
        return 2;
    if (printf("OK %d %d\n", count, total) < 0 || fflush(stdout) == EOF)
        return 3;
    return 0;
}
```

这段程序只解析并汇总输入。座位扣减、幂等和崩溃恢复仍要在 [P1 项目](../知识体系补全/P1.md) 中单独验证。
