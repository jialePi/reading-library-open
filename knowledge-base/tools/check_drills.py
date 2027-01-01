"""Exercise the printed prompts, CLI feedback and independent reference calculations."""
import argparse
from contextlib import redirect_stdout
from io import StringIO
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

from project_checks import KB, need

sys.path.insert(0, str(KB.parent))
import drill_bank
import study


def render(*args, response="", **kwargs):
    with redirect_stdout(StringIO()) as output, patch("builtins.input", return_value=response):
        drill_bank.practice(*args, **kwargs)
    return output.getvalue()


def invalid(code, question, answer):
    for bad_question, bad_answer in [
        (question.replace('id="k2"', 'id="k1"'), answer),
        (question.replace("先想一步</summary>", "详细解法</summary>", 1), answer),
        (question.replace("### B · ", "### C · ", 1), answer),
        (question.replace(f"{code}.md#day30", f"{code}.md#k4"), answer),
        (question, answer.replace("**B 的解法**", "B", 1)),
        (question, answer.replace("**A 的答案**", "A", 1)),
        (question, answer.replace("第 30 天复测详解 · ", "第 30 天复测详解 · 另一题", 1)),
    ]:
        try:
            drill_bank.parse(code, bad_question, bad_answer)
        except ValueError:
            continue
        raise ValueError(f"{code} 未能识别精练的错误结构或链接")


def check(code):
    book = drill_bank.load(code)
    invalid(code, *((KB / drill_bank.page(code, key)).read_text(encoding="utf-8") for key in (False, True)))
    overview = render(code)
    for part, task in book.groups.items():
        n = "30" if part == "day30" else part[1]
        prompt = render(code, n)
        result = render(code, n, answer=True)
        need(task.title in overview and task.prompt in prompt and task.solution in result
             and task.solution not in prompt, f"{code} {part} 题解隔离")
        if n == "30":
            for option in ("check", "hint"):
                try:
                    render(code, n, **{option: True})
                except ValueError:
                    continue
                raise ValueError(f"{code} 复测误用短答核对")
            continue
        need(task.hint not in prompt and task.hint in render(code, n, hint=True), f"{code} {part} 提示提前出现")
        correct = render(code, n, check=True, response=" " + task.short + " ")
        wrong = render(code, n, check=True, response=task.short + "?")
        example, nudge = drill_bank.retries()[code, part]
        need(nudge in render(code, n, check=True, response=example) and nudge not in correct
             and nudge not in prompt, f"{code} {part} 错答反馈")
        blank = render(code, n, check=True, response=" ")
        need("与参考值一致" in correct and "与参考写法不同" in wrong
             and "与参考" not in blank and task.solution not in wrong, f"{code} {part} 核对写法")

    path = KB / "examples" / "drills" / (code.lower() + ".py")
    with TemporaryDirectory() as folder:
        # Use a fresh working folder, the standard library, assertions enabled.
        # Isolated mode ignores PYTHONUTF8, even when the caller captures UTF-8.
        subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", str(path)], cwd=folder,
                       timeout=60, stdin=subprocess.DEVNULL, check=True)
    print(f"PASS {code} · {book.title}（四组与第 30 天）", flush=True)


def main():
    codes = [code for code in study.full_route(study.curriculum()) if code.startswith("M")]
    parser = argparse.ArgumentParser(description="复核精练的题面、提示、详解与示例计算，默认全部模块")
    parser.add_argument("module", nargs="?", type=str.upper, choices=codes)
    args = parser.parse_args()
    for code in ([args.module] if args.module else codes):
        check(code)
    print("示例重算的是题中数据。请另行核对自己的代码、证明和适用条件。")


if __name__ == "__main__":
    main()
