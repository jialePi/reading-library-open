"""用临时目录编译并检查 BOOK 练习。只运行自己信任的 C 源码。"""

import argparse
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory


FLAGS = ["-std=c11", "-Wall", "-Wextra", "-Werror", "-pedantic"]
GOOD = b"BOOK K1 2\n"
LONG = b"BOOK A1234567 9\n"
RULE = re.compile(rb"BOOK ([A-Z][A-Z0-9]{0,7}) ([1-9])\n")


def records():
    cases = [GOOD, LONG, b"BOOK Z 1\n", b"BOOK AZ09 8\n", b"BOOK A12345678 9\n",
             b"BOOK  2\n", b"BOOK 0 1\n", b"BOOK A 10\n", b"BOOK A 1\r\n",
             b"BOOK  K1 2\n", b"BOOK K1  2\n", GOOD + GOOD, GOOD + b"X"]
    cases.extend(GOOD[:n] for n in range(len(GOOD)))
    for i in range(len(GOOD)):
        for byte in b" A0a9\t\n\0\xff":
            cases.append(GOOD[:i] + bytes([byte]) + GOOD[i + 1:])
    return list(dict.fromkeys(cases))


# Append a non-NUL suffix outside each span, including complete messages.
# The driver puts a sentinel in both output arguments before each call.
DRIVER = r'''
#include <stdio.h>
#include <string.h>

struct sample {
    unsigned char data[32];
    size_t n;
    char name[9];
    int seats;
};
static const struct sample cases[] = {
CASES
};

int main(void)
{
    for (size_t i = 0; i < sizeof cases / sizeof cases[0]; ++i) {
        const struct sample *p = &cases[i];
        char id[9];
        memset(id, '#', sizeof id);
        int seats = -1;
        int ok = parse_book(p->data, p->n, id, &seats);
        int valid = p->seats != 0;
        if (ok != valid || seats != (valid ? p->seats : -1)
                || (valid ? memcmp(id, p->name, strlen(p->name) + 1) != 0
                          : memcmp(id, "#########", 9) != 0)) {
            fprintf(stderr, "%zu", i);
            return 1;
        }
    }
    return 0;
}
'''


def harness(cases):
    entries = []
    for data in cases:
        match = RULE.fullmatch(data)
        name, seats = (match[1].decode(), int(match[2])) if match else ("", 0)
        raw = ", ".join(str(byte) for byte in data + b"X")
        entries.append(f'    {{{{{raw}}}, {len(data)}, "{name}", {seats}}},')
    return DRIVER.replace("CASES", "\n".join(entries))


def streams():
    yield "单条", GOOD, b"OK 1 2\n"
    yield "最长行与重复编号", LONG + GOOD * 2, b"OK 3 13\n"
    yield "恰好 1000 条", LONG * 1000, b"OK 1000 9000\n"
    for label, data in [
        ("空输入", b""), ("空行", b"\n"), ("半行", GOOD[:-1]),
        ("坏尾行", GOOD + b"BOOK A 0\n"), ("截断的尾行", GOOD + b"BOOK A 1"),
        ("多余空行", GOOD + b"\n"), ("CRLF", b"BOOK A 1\r\n"),
        ("NUL", GOOD + b"\0\n"), ("非 ASCII 字节", GOOD + b"\xff"),
        ("超长行", b"BOOK " + b"X" * 4096 + b" 1\n"),
        ("第 1001 条", GOOD * 1001), ("接近上限时失败", GOOD * 999 + b"BOOK K 0\n"),
    ]:
        yield label, data, None


def grade(cc, source):
    cases = records()
    with TemporaryDirectory(prefix="book-") as tmp:
        folder = Path(tmp)

        def invoke(command, payload=b"", timeout=3):
            try:
                return subprocess.run(command, cwd=folder, input=payload,
                                      capture_output=True, timeout=timeout)
            except subprocess.TimeoutExpired:
                raise ValueError(f"{command[0]} 超时，请检查 EOF 和循环终止条件。") from None

        def compile_c(*args):
            result = invoke([cc, *FLAGS, *args], timeout=20)
            if result.returncode:
                raise ValueError("严格编译失败。\n" + result.stderr[:2000].decode(errors="replace"))

        (folder / "parser.c").write_bytes(source)
        compile_c("parser.c", "-o", "book")
        # Keep the normal program intact. A second translation unit runs the
        # student's parser directly with an explicit byte count.
        (folder / "probe.c").write_text(
            '#define main book_main\n#include "parser.c"\n#undef main\n' + harness(cases),
            encoding="utf-8",
        )
        compile_c("probe.c", "-o", "probe")
        unit = invoke(["./probe"])
        if unit.returncode or unit.stdout or unit.stderr:
            if unit.stderr.isdigit() and len(unit.stderr) < 5 and int(unit.stderr) < len(cases):
                data = cases[int(unit.stderr)]
                raise ValueError(f"M01 输入 {data!r}，n={len(data)}。请检查返回值、编号、数量和失败时的输出参数。")
            raise ValueError(f"M01 解析函数应正常返回且不打印。退出码 {unit.returncode}。")
        for count, (label, data, output) in enumerate(streams(), 1):
            result = invoke(["./book"], data)
            code = 2 if output is None else 0
            if result.returncode != code or result.stdout != (output or b"") or (
                code == 0 and result.stderr
            ):
                raise ValueError(
                    f"M13 {label}：应退出 {code}，标准输出 {(output or b'')!r}。"
                    f"实际退出 {result.returncode}，标准输出 {result.stdout[:80]!r}，"
                    f"错误流 {result.stderr[:80]!r}。"
                )
    return f"PASS M01 {len(cases)} 个字节区间，M13 {count} 组管道输入。"


def self_test(cc):
    path = Path(__file__).resolve().parents[1] / "answers" / "P1-c.md"
    blocks = re.findall(r"^```c\n(.*?)^```", path.read_text(encoding="utf-8"), re.M | re.S)
    if len(blocks) != 1:
        raise ValueError("答案页应有一个完整 C 代码块。")
    source = blocks[0]
    print(grade(cc, source.encode()))
    errors = [
        ("M01", "i == 5 || !digit", "!digit"),
        ("M01", "n > 16", "n >= 16"),
        ("M01", "return 0;", "{ *seats = 0; return 0; }"),
        ("M13", "used != 0 || ", ""),
        ("M13", "++count;", '++count; puts("partial");'),
        ("M13", "count == 1000", "count == 1001"),
    ]
    for stage, before, after in errors:
        try:
            grade(cc, source.replace(before, after, 1).encode())
        except ValueError as error:
            if str(error).startswith(stage):
                continue
            raise ValueError(f"{stage} 错例未按预期失败。{error}") from error
        raise ValueError(f"{stage} 未识别错例 {after!r}。")
    print(f"PASS P1-c 参考程序通过，识别 {len(errors)} 个错例。")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("practice", nargs="?", type=Path, help="例如 parser.c")
    group.add_argument("--self-test", action="store_true", help="检查参考实现和错例")
    args = parser.parse_args()
    cc = shutil.which("cc")
    if not cc:
        parser.error("未找到 cc。请在有 C11 编译器的环境中确认 cc --version 可用。")
    try:
        if args.self_test:
            self_test(cc)
        elif not args.practice.is_file():
            parser.error(f"找不到 {args.practice}。")
        else:
            print(grade(cc, args.practice.read_bytes()))
    except (ValueError, OSError) as error:
        raise SystemExit(str(error)) from None


if __name__ == "__main__":
    main()
