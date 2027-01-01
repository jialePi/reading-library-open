"""第一周自测。会在本机执行指定的 Python 文件，只检查自己的练习。"""

import argparse
from pathlib import Path
import runpy
import subprocess
import sys

# 输入、汇总结果、最大值第一次出现的位置。
VALID = [
    ("0", (1, 0, 0), 1),
    ("1,\t2", (2, 3, 2), 2),
    ("\u300003\t,2\u00a0,3", (3, 8, 3), 1),
    ("0, 0", (2, 0, 0), 1),
    ("10, 0, 25", (3, 35, 25), 3),
    (" 02, 7,7,1 ", (4, 17, 7), 2),
    ("999999999,000000001", (2, 1000000000, 999999999), 1),
]
INVALID = [
    "", "  ", ",1", "1,", "1,,2", "1, ,2", "2,5,bad", "1 2", "1\t2", "1,\t,2", "-1",
    "+3", "1.5", "1_0", "２", "0000000000", "1000000000",
]


def invoke(name, func, raw, valid):
    try:
        result = func(raw)
    except EOFError:
        raise
    except Exception as error:
        if not valid and isinstance(error, ValueError):
            return
        goal = "返回结果" if valid else "抛出 ValueError"
        raise SystemExit(f"{name}({raw!r}) 应{goal}，实际抛出 {type(error).__name__}（{error}）。")
    if not valid:
        raise SystemExit(f"{name}({raw!r}) 应抛出 ValueError。请检查每个字段的格式和长度。")
    return result


def check(name, func):
    if not callable(func):
        raise SystemExit(f"请在练习文件中定义函数 {name}(raw)。")
    for raw, summary, peak in VALID:
        expected = summary if name == "summarize" else peak
        actual = invoke(name, func, raw, valid=True)
        if (type(actual) is not type(expected) or actual != expected
                or (isinstance(actual, tuple) and any(type(x) is not int for x in actual))):
            raise SystemExit(f"{name}({raw!r}) 应返回 {expected!r}，实际返回 {actual!r}。")
    for raw in INVALID:
        invoke(name, func, raw, valid=False)
    print(f"PASS {name} 通过 {len(VALID)} 组合法输入和 {len(INVALID)} 组非法输入。")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("practice", type=Path, help="练习文件的路径，如 practice.py")
    parser.add_argument("--peak", action="store_true", help="同时检查 first_peak")
    parser.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if not args.practice.is_file():
        parser.error(f"找不到 {args.practice}，请检查文件名和当前目录。")

    # 关闭子进程的标准输入，避免练习中的 input() 等待键盘输入。
    if not args.worker:
        command = [sys.executable, "-I", "-X", "utf8", __file__, "--worker", *sys.argv[1:]]
        try:
            result = subprocess.run(command, stdin=subprocess.DEVNULL, timeout=5)
        except subprocess.TimeoutExpired:
            raise SystemExit("自测超时，请检查循环的退出条件。")
        return result.returncode

    try:
        functions = runpy.run_path(str(args.practice))
        check("summarize", functions.get("summarize"))
        if args.peak:
            check("first_peak", functions.get("first_peak"))
    except SystemExit as error:
        if error.code in (None, 0):
            raise SystemExit("练习提前退出了。请用 return 返回函数结果。")
        raise
    except EOFError:
        raise SystemExit('请将 input() 放在 if __name__ == "__main__": 下，函数直接使用 raw。')
    print("再用自己设计的输入复测，并解释一个失败案例。")


if __name__ == "__main__":
    sys.exit(main())
