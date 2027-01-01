"""手动运行 python3 knowledge-base/tools/check_first_steps.py，只复算编程第一步六讲。"""

from contextlib import redirect_stdout
from hashlib import sha256
from io import StringIO
from itertools import product
from pathlib import Path
import re


LESSONS = Path(__file__).resolve().parents[1] / "知识体系补全" / "编程第一步"
# 只校验 Python 围栏。修改示例后先审阅代码、输出和下方的改题，再更新相应摘要。
REVIEWED = {
    "01": "1ec28ed7cbb6ec317dca3c60f45bdd5596a546ef8813ccc16f89b7dbc982ff48",
    "02": "5e04e7083e3e55ab56d401b73cc8635478eec7290288104296453b5e46a04112",
    "03": "426ba6015a116a7897a2d6add7dff201e1a1f81dba74207df79e47f3670adb81",
    "04": "1da586c041a0e400779e042ca782a9d84bd09cfb11b48736ea4a1d109e414f07",
    "05": "f99b4c06a0d1f04c681af61d4291416c51560e85be07c762e9a3ff9e7e01a597",
    "06": "8d493690a6082a4686ab09b74caa4cc9ec094a35b1619dba59f9029843e8a9e4",
}
EXPECTED = {
    "01": ["今天学了 10 分钟", "早上 10 分钟\n晚上 25 分钟", "早上 10 分钟\n中午 0 分钟\n晚上 25 分钟"],
    "02": ["1025\n35", "35", "35"],
    "03": ["['10', '0', '25']\n['10', '', '25']", "['10', ' 0', ' 25']", "0"],
    "04": ["3 35"],
    "05": ["3"],
    "06": ["12", "(4, 37)"],
}


def reviewed_examples():
    lessons = {}
    for number, digest in REVIEWED.items():
        path = LESSONS / f"{number}.md"
        if path.resolve() != path or not path.is_file():
            raise SystemExit(f"缺少原讲义或路径含符号链接，拒绝执行 {path}")
        blocks = re.findall(r"^```python\n(.*?)^```$", path.read_text(encoding="utf-8"), re.M | re.S)
        actual = sha256("\0".join(blocks).encode()).hexdigest()
        if actual != digest or len(blocks) != len(EXPECTED[number]):
            raise SystemExit(f"{path.name} 示例已变，未执行。请复核代码与输出。当前摘要 {actual}")
        lessons[number] = blocks
    return lessons


def check_output(code, label, expected, **inputs):
    stream = StringIO()
    try:
        with redirect_stdout(stream):
            exec(code, inputs)
    except ValueError:
        if expected is None and not stream.getvalue():
            return
        raise AssertionError(f"{label} 报错前输出 {stream.getvalue()!r}") from None
    if expected is None or stream.getvalue() != expected + "\n":
        target = "ValueError 且无输出" if expected is None else repr(expected)
        raise AssertionError(f"{label} 预期 {target}，实际输出 {stream.getvalue()!r}")
    return inputs


def check_boundaries(lessons):
    indented = lessons["04"][0].replace("print(count, total)", "    print(count, total)")
    check_output(indented, "第四讲缩进预测", "1 10\n2 10\n3 35")

    # 第五讲把第四讲的整数转换换成 parse。用独立传入的 raw 代替第一行常量。
    parser = lessons["05"][0].split("\nprint(", 1)[0]
    loop = lessons["04"][0].split("\n", 1)[1].replace("int(field.strip())", "parse(field)")
    checked = compile(parser + "\n" + loop, "第 4、5 讲", "exec")

    # 第六讲的纸笔改题。仅在原循环更新最大值时，同步记下当前位置。
    peak = lessons["06"][0].split("\n", 1)[1]
    peak = peak.replace("for minutes in values:", "first = 1\ncount = 0\nfor minutes in values:\n    count += 1")
    peak = peak.replace("peak = minutes", "peak = minutes\n        first = count")
    peak = peak.replace("print(peak)", "print(peak, first)")
    check_output(peak.replace(" > ", " >= "), "并列时覆盖位置", "12 4", values=[8, 12, 5, 12])
    earliest = compile(peak, "第 6 讲", "exec")

    # 第一周验收和讲中改题。依次核对条数、总和，再核对最大值、首次位置。
    valid = [
        ("0", "1 0", "0 1"),
        ("1,\t2", "2 3", "2 2"),
        ("\u300003\t,2\u00a0,3", "3 8", "3 1"),
        ("0, 0", "2 0", "0 1"),
        ("10, 0, 25", "3 35", "25 3"),
        (" 02, 7,7,1 ", "4 17", "7 2"),
        ("999999999,000000001", "2 1000000000", "999999999 1"),
        ("0,0", "2 0", "0 1"),
        ("4,09,9", "3 22", "9 2"),
    ]
    invalid = [
        "", "  ", ",1", "1,", "1,,2", "1, ,2", "2,5,bad", "1 2", "1\t2", "1,\t,2",
        "-1", "+3", "1.5", "1_0", "２", "0000000000", "1000000000", "9,1,", "10, 0, +3",
    ]
    for raw, totals, best in valid:
        state = check_output(checked, repr(raw), totals, raw=raw)
        values = [state["parse"](field) for field in raw.split(",")]
        check_output(earliest, repr(raw), best, values=values)
    for raw in invalid:
        check_output(checked, repr(raw), None, raw=raw)

    count = 0
    for size in range(1, 6):
        for values in product(range(3), repeat=size):
            best = max(values)
            check_output(earliest, repr(values), f"{best} {values.index(best) + 1}", values=list(values))
            count += 1
    print(f"PASS 合法输入 {len(valid)} 组，非法输入 {len(invalid)} 组，首次位置 {count} 组及并列反例")


def main():
    lessons = reviewed_examples()
    for number, blocks in lessons.items():
        for i, (code, output) in enumerate(zip(blocks, EXPECTED[number], strict=True), 1):
            check_output(code, f"{number}.md 第 {i} 段", output)
    print(f"PASS 编程第一步 {len(lessons)} 讲，{sum(map(len, lessons.values()))} 段 Python 输出")
    check_boundaries(lessons)


if __name__ == "__main__":
    main()
