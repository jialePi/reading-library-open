"""Inventory course examples. With --run, compile and run only trusted local examples."""
import argparse
from collections import Counter
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

KB = Path(__file__).resolve().parents[1]
COURSES = KB / "知识体系补全" / "实例课"
SOLUTIONS = KB / "answers" / "实例课"
LANGUAGES = {"python": "py", "c": "c", "cpp": "cpp", "rust": "rs", "bash": "sh"}


def test_program(language, source):
    with TemporaryDirectory() as folder:
        path = Path(folder) / ("example." + LANGUAGES[language])
        path.write_text(source, encoding="utf-8")
        binary = Path(folder) / "example"
        commands = {
            "python": [[sys.executable, "-I", path]],
            "bash": [["bash", "--noprofile", "--norc", path]],
            "c": [["cc", "-std=c11", "-Wall", "-Wextra", path, "-o", binary], [binary]],
            "cpp": [["c++", "-std=c++20", "-Wall", "-Wextra", "-pthread", path, "-o", binary], [binary]],
            "rust": [["rustc", "--edition=2024", path, "-o", binary], [binary]],
        }
        for command in commands[language]:
            run = subprocess.run(command, cwd=folder, timeout=30, stdin=subprocess.DEVNULL,
                                 capture_output=True)
            if run.returncode:
                # Shell quoting and compiler diagnostics can mix encodings. Preserve
                # arbitrary bytes without hiding either the status or readable text.
                detail = "\n".join(f"{name}: {data.decode('utf-8', errors='backslashreplace')}"
                                   for name, data in (("stderr", run.stderr), ("stdout", run.stdout)) if data)
                raise RuntimeError(f"{command[0]} 退出码 {run.returncode}\n{detail}")
        return run.stdout


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", action="store_true", help="执行仓库里的示例代码，仅用于已审阅的可信版本")
    args = parser.parse_args()
    counts = Counter()
    projects = 0
    for directory in sorted(COURSES.glob("M[0-9][0-9]")):
        solution = SOLUTIONS / (directory.name + ".md")
        for page in [*sorted(directory.glob("*.md")), solution]:
            text = page.read_text(encoding="utf-8")
            blocks = re.findall(r"^\x60{3}(\w+)\n(.*?)^\x60{3}$", text, re.M | re.S)
            examples = [(language, code) for language, code in blocks if language in LANGUAGES]
            if page == solution:
                if not examples:
                    raise SystemExit(f"{directory.name} 缺少可运行项目实现")
                projects += 1
            for index, (language, source) in enumerate(examples, 1):
                counts[language] += 1
                if args.run:
                    try:
                        test_program(language, source)
                    except (OSError, RuntimeError, subprocess.TimeoutExpired) as error:
                        raise SystemExit(f"{page.relative_to(KB)} 第 {index} 段 {error}") from error
    print("运行通过" if args.run else "仅清点，未运行", projects, "个项目，共", sum(counts.values()), "段程序", dict(counts))


if __name__ == "__main__":
    main()
