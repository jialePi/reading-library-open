"""Check the engineering workshops, optionally running reviewed examples.

The static check never executes lesson code. --run launches local Python programs,
not a sandbox. Use it only with a trusted copy of the course.
"""
import argparse
import ast
from difflib import unified_diff
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

KB = Path(__file__).resolve().parents[1]
LESSONS = KB / "知识体系补全" / "工程实战"
KEYS = KB / "answers" / "工程实战"
BLOCK = re.compile(r"^```([^\n]*)\n(.*?)^```[ \t]*(?:\n|$)", re.M | re.S)
CODE = re.compile(r"[A-Z][0-9]{2}")
SUPPLEMENTS = {"实战自测入门": ("start", "boxes"), "跨设备阅读时长": ("reading", "reading")}
TEST = "def _self_test():\n"


def transcripts(page, languages):
    """Each complete program is followed by a literal transcript of stdout."""
    text = page.read_text(encoding="utf-8")
    blocks = list(BLOCK.finditer(text))
    if len(blocks) * 2 != len(re.findall(r"^```", text, re.M)):
        raise ValueError(f"{page} 代码围栏未配对")
    for i, block in enumerate(blocks):
        if block[1] not in languages:
            continue
        label = f"{page.relative_to(KB)}:{text.count(chr(10), 0, block.start()) + 1}"
        if i + 1 >= len(blocks) or blocks[i+1][1] != "text" or text[block.end():blocks[i+1].start()].strip():
            raise ValueError(f"{label} {block[1]} 示例后需紧跟 text 预期输出")
        yield label, block[1], block[2], blocks[i+1][2]


def examples(page):
    count = 0
    for label, _, source, expected in transcripts(page, {"python"}):
        count += 1
        ast.parse(source, filename=label, feature_version=(3, 11))
        yield label, source, expected
    if not count:
        raise ValueError(f"{page} 缺少可独立运行的 Python 程序")


def check_compiled(codes):
    from check_case_programs import test_program

    count = 0
    for code in codes:
        for folder in (LESSONS, KEYS):
            page = folder / f"{code}.md"
            for label, lang, source, expected in transcripts(page, {"c", "cpp", "rust"}):
                try:
                    result = test_program(lang, source)
                except (OSError, RuntimeError, subprocess.TimeoutExpired) as error:
                    raise ValueError(f"{label} {error}") from error
                if result != expected.encode("utf-8"):
                    raise ValueError(f"{label} 预期 {expected!r} 实际得到 {result!r}")
                count += 1
    print(f"PASS 工程实战 C、C++ 与 Rust 对照程序 {count} 段，编译运行并逐字核对输出")


def check_output(label, source, expected):
    with TemporaryDirectory() as tmp:
        # A real file gives tracebacks the same shape as the terminal instructions.
        program = Path(tmp) / "example.py"
        program.write_text(source, encoding="utf-8")
        result = subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", str(program)],
                                cwd=tmp, stdin=subprocess.DEVNULL, capture_output=True,
                                text=True, encoding="utf-8", timeout=10)
    if result.returncode or result.stdout != expected:
        diff = "".join(unified_diff(expected.splitlines(True), result.stdout.splitlines(True),
                                    fromfile="讲义", tofile="实际输出"))
        raise ValueError(f"{label} 退出码 {result.returncode}\n{result.stderr}{diff}")


def checked_solution(code, starter, references):
    """Use the same complete, self-checking program for validation and downloads."""
    label, source, _ = starter
    program = "\n".join(item[1] for item in references)
    transcript = "".join(item[2] for item in references)
    checks = source[source.index(TEST):]
    return (label + " 参考实现自测", program + "\n\n# 以下为练习文件中的原始自测。\n" + checks,
            transcript + f"PASS {code}\n")


def check_lesson(code, run):
    question = LESSONS / f"{code}.md"
    demos = list(examples(question))
    references = list(examples(KEYS / question.name))
    starters = [item for item in demos if TEST in item[1]]
    heading = f"<summary>练习文件 · {code}.py</summary>"
    if len(starters) != 1 or question.read_text(encoding="utf-8").count(heading) != 1:
        raise ValueError(f"{code} 练习文件应与自测函数一一对应")
    if run:
        for label, source, expected in demos + references:
            check_output(label, source, expected)
        # Run the student's public checks against the reference in a fresh directory.
        check_output(*checked_solution(code, starters[0], references))
    return len(demos) + len(references), len(starters)


def main():
    parser = argparse.ArgumentParser(description="检查工程实战示例及其预期输出")
    parser.add_argument("--run", action="store_true", help="执行已审阅的本地代码。没有沙箱，只对可信版本使用")
    parser.add_argument("--compiled", action="store_true", help="与 --run 一起使用，另编译运行 C、C++ 和 Rust 对照程序")
    parser.add_argument("lessons", nargs="*", help="可指定一讲或多讲，例如 A01 D02。默认检查全部")
    args = parser.parse_args()
    if args.compiled and not args.run:
        parser.error("编译执行需要同时传入 --run")
    codes = sorted(set(code.upper() for code in args.lessons) or
                   {p.stem for folder in (LESSONS, KEYS) for p in folder.glob("*.md") if p.stem != "README"})
    if not codes or any(not CODE.fullmatch(code) for code in codes):
        parser.error("课号应为一个大写字母和两位数字")
    count = starters = 0
    for code in codes:
        total, templates = check_lesson(code, args.run)
        count += total
        starters += templates
    mode = "实际运行并逐字核对输出" if args.run else "仅检查语法与输出围栏"
    print(f"PASS 工程实战 {len(codes)} 讲及独立参考答案，{count} 段 Python，含 {starters} 份练习文件，{mode}")
    if args.compiled:
        check_compiled(codes)
    if not args.lessons:
        for title, (_, stem) in SUPPLEMENTS.items():
            question, = examples(LESSONS.parent / (title + ".md"))
            answer, = examples(KEYS.parent / (title + ".md"))
            if args.run:
                for sample in (question, answer, checked_solution(stem, question, [answer])):
                    check_output(*sample)
            print(f"PASS {title}与独立参考，" + mode)


if __name__ == "__main__":
    main()
