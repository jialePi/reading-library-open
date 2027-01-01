"""检查四周改错课。无参数时核对教材，带路径时只运行自己信任的 Python 作答。"""

import argparse
from copy import deepcopy
from itertools import product
from pathlib import Path
import re
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory
import traceback

KB = Path(__file__).resolve().parents[1]
STARTER = KB / "examples" / "week_debug.py"
ANSWERS = KB / "answers" / "week-debug.md"


# 独立对照。小输入上宁可直接数清每一项，避免重复起始程序的思路。
def extra_minutes(raw):
    parts = [s.strip() for s in raw.split(",")]
    if any(not re.fullmatch(r"[0-9]{1,9}", s) for s in parts):
        raise ValueError
    return sum(max(0, int(s) - 20) for s in parts)


def button_log(buttons):
    return [[buttons[:i].count(0), buttons[:i].count(1)]
            for i in range(1, len(buttons) + 1)]


def longest_rise(readings):
    best = 0
    for start in range(len(readings)):
        end = start + 1
        while end < len(readings) and readings[end] > readings[end - 1]:
            end += 1
        best = max(best, end - start)
    return best


def min_pages(books, days):
    if not books or days < len(books):
        raise ValueError
    for limit in range(1, max(books) + 1):
        # 每本先安排一天，剩下的整批再占用若干天。
        if len(books) + sum((p - 1) // limit for p in books) <= days:
            return limit
    raise AssertionError("正页数且天数充足时总有可行上界")


REFERENCE = {1: extra_minutes, 2: button_log, 3: longest_rise, 4: min_pages}


def cases(week):
    if week == 1:
        for raw in ("0", "20", "21", "9,13", "15,022,25", "30,21,20,0,100",
                    "\t000000021, 9 ", "999999999,999999999", "", ",7", "1,",
                    "21, ,2", "21,+2", "-1", "1_0", "０", "2.0", "0000000001", "2 3"):
            yield (raw,)
    elif week == 2:
        for size in range(7):
            for clicks in product((0, 1), repeat=size):
                yield (list(clicks),)
    elif week == 3:
        for size in range(7):
            for readings in product((-2, 0, 3), repeat=size):
                yield (list(readings),)
        yield (list(range(12)),)
        yield ([2, 4, 6, 0, 0, 3, 1],)
    else:
        for args in [([8, 3], 4), ([7, 4], 4), ([], 2), ([1], -1), ([39], 40)]:
            yield args
        for size in range(1, 4):
            for books in product((1, 2, 4, 7), repeat=size):
                for days in range(12):
                    yield list(books), days


def same(a, b):
    if type(a) is not type(b):
        return False
    if isinstance(a, list):
        return len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
    return a == b


def describe(error):
    frames = traceback.extract_tb(error.__traceback__)
    last = frames[-1]
    where = f"{Path(last.filename).name} 第 {last.lineno} 行"
    return f"{where}，{type(error).__name__} {str(error)[:180]}"


class Problem(Exception):
    pass


def verify_values(week, func):
    expected = REFERENCE[week]
    previous = None
    for count, args in enumerate(cases(week), 1):
        label = f"{expected.__name__}({', '.join(map(repr, args))})"
        before = deepcopy(args)
        try:
            want = expected(*args)
        except ValueError:
            want = ValueError
        goal = "抛出 ValueError" if want is ValueError else f"返回 {want!r}"
        try:
            actual = func(*args)
        except Exception as error:
            if want is not ValueError or not isinstance(error, ValueError):
                raise Problem(f"{label} 应{goal}。\n实际在 {describe(error)}。") from None
        else:
            if want is ValueError or not same(actual, want):
                raise Problem(f"{label} 应{goal}，实际返回 {repr(actual)[:180]}。")
        if not same(args, before):
            raise Problem(f"{label} 改动了输入。请保留原列表。")
        if week == 2:
            if len({id(row) for row in actual}) < len(actual):
                raise Problem(f"{label} 的几行仍共用同一个列表。")
            if previous is not None:
                last, saved = previous
                if not same(last, saved):
                    raise Problem(f"{label} 改变了上次调用留下的历史。")
            previous = actual, want
    return count


def verify_test(week, test, fixed, old):
    """同一段作答测试要接受两种正确实现，还要在原错版上暴露问题。"""
    for target, name in [(fixed, "你的修正版"), (REFERENCE[week], "独立对照")]:
        try:
            test(target)
        except Exception as error:
            raise Problem(f"test_{week} 在{name}上未通过。\n{describe(error)}。\n"
                          "先手算预期值，再看断言调用的是不是参数 f。") from None

    if week == 1:
        # 只打印一次会报错的调用也能让旧版停下。再查是否真的核对了正值。
        def discard_extra(raw):
            extra_minutes(raw)
            return 0

        try:
            test(discard_extra)
        except AssertionError:
            pass
        else:
            raise Problem("test_1 没识别把加练总数始终算成 0 的实现。"
                          "用 assert 检查一次应返回正数的调用。")

    called = False

    def original(*args, **kwargs):
        nonlocal called
        called = True
        return old(*args, **kwargs)

    try:
        test(original)
    except (AssertionError, TypeError) as error:
        if called and (week == 1 or isinstance(error, AssertionError)):
            return
    except Exception as error:
        raise Problem(f"test_{week} 运行旧版时遇到 {describe(error)}。"
                      "请用 assert 比较返回值。") from None
    raise Problem(f"固定输入通过，但 test_{week} 没有识别原错误。"
                  "用 f 调用待测函数，加一条旧版会出错的断言。")


def require_function(source, name):
    if not callable(source.get(name)):
        raise Problem(f"请在作答里保留函数 {name}。")
    return source[name]


def self_check(week, starter):
    text = ANSWERS.read_text(encoding="utf-8")
    parts = re.split(r'^<a id="w[1-4]"></a>$', text, flags=re.M)
    if len(parts) != 5:
        raise Problem("详解应有四周标题。")
    blocks = re.findall(r"^```python\n(.*?)^```$", parts[week], re.M | re.S)
    if len(blocks) != 1:
        raise Problem("详解每周应有一段独立 Python 实现。")
    answer = {}
    exec(compile(blocks[0], f"week-debug-w{week}.py", "exec"), answer)
    old = starter[REFERENCE[week].__name__]
    try:
        verify_values(week, old)
    except Problem:
        pass
    else:
        raise Problem("起始错误未被固定用例识别，请核对库内原稿。")
    starter[f"test_{week}"](old)
    return answer


def run(path, weeks):
    starter = runpy.run_path(str(STARTER))
    if path:
        source = runpy.run_path(str(path))
    for week in weeks:
        name = REFERENCE[week].__name__
        try:
            if path is None:
                source = self_check(week, starter)
            fixed = require_function(source, name)
            count = verify_values(week, fixed)
            test = require_function(source, f"test_{week}")
            verify_test(week, test, fixed, starter[name])
        except Problem as error:
            raise Problem(f"第 {week} 周 · {error}") from None
        print(f"PASS W{week} · {name} 通过 {count} 组输入，test_{week} 能识别原错误。")
    if path:
        print("再用自己的话解释反例和修正理由。")
    else:
        print("以上是教材自检。检查自己的作答请在命令末尾加 my_debug.py。")


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("practice", type=Path, nargs="?", help="自己编写的文件，如 my_debug.py")
    parser.add_argument("--week", type=int, choices=REFERENCE, help="只检查这一周，省略时检查四周")
    parser.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.practice is not None and not args.practice.is_file():
        parser.error(f"找不到 {args.practice}，请核对保存位置和文件扩展名。")
    if args.worker:
        try:
            run(args.practice, [args.week] if args.week else REFERENCE)
        except EOFError:
            raise SystemExit("请移除 input()。练习函数从参数接收输入。")
        except SystemExit:
            raise SystemExit("作答提前退出。请在函数中用 return 返回结果。")
        except (SyntaxError, OSError, Problem) as error:
            raise SystemExit(str(error))
        except Exception as error:
            raise SystemExit(describe(error))
        return 0
    command = [sys.executable, "-I", "-B", "-X", "utf8", str(Path(__file__).resolve()), "--worker"]
    if args.practice:
        command.append(str(args.practice.resolve()))
    if args.week:
        command.extend(["--week", str(args.week)])
    with TemporaryDirectory() as directory:
        try:
            return subprocess.run(command, cwd=directory, stdin=subprocess.DEVNULL, timeout=6).returncode
        except subprocess.TimeoutExpired:
            raise SystemExit("运行超过 6 秒。先检查循环每一步有没有缩小范围。")


if __name__ == "__main__":
    sys.exit(main())
