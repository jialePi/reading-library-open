"""Exercise every choice and check that the terminal path is independent of progress."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

from project_checks import KB, fails, need

sys.path.insert(0, str(KB.parent))
import quiz_bank
import study


def answer(code, choices):
    output = StringIO()
    with patch.object(sys, "stdin", StringIO(choices)), redirect_stdout(output):
        quiz_bank.practice(code, bank[code])
    return output.getvalue()


def check_feedback():
    count = 0
    for code, questions in bank.items():
        for option, letter in enumerate(quiz_bank.LETTERS):
            text = answer(code, (letter.lower() + "\n") * 3)
            parts = re.split(r"\n第 \d 题 · ", text)[1:]
            need(len(parts) == 3, f"{code} 题号")
            score = 0
            for item, part in zip(questions, parts):
                first, _, after = part.partition("你的选择 > ")
                correct = item["answer"]
                score += int(correct == option)
                need(item["prompt"] in first and "答案 " not in first and
                     all(value in first for value in item["options"]), f"{code} 题干或选项")
                need(item["feedback"][option] in after and item["feedback"][correct] in after,
                     f"{code} 未解释作答或正确选项")
                need((item["target"] in after) == (option != correct), f"{code} 错题复习入口")
                count += 1
            need(f"答对 {score}/3" in text, f"{code} 分数")
    need(count == 270, "自测选项数量")
    for line in ("", "q\n", "\nAC\nx\nq\n"):
        text = answer("M01", line)
        need("本轮结束" in text and "第 2 题" not in text and "答案 " not in text, "退出或非法输入")


def check_format():
    source = (KB / quiz_bank.PAGE).read_text(encoding="utf-8")
    with TemporaryDirectory() as directory:
        path = Path(directory) / "cases.md"
        for old, new in (('id="m09"', 'id="m01"'), ("### 2 ·", "### 3 ·"), ("- B. ", "- A. "),
                         ("**答案 ", "**答案 D"), ("[复习 · ", "[解题 · "), ("</details>", "")):
            changed = source.replace(old, new, 1)
            need(changed != source, f"无效的错例 {old}")
            path.write_text(changed, encoding="utf-8")
            fails(quiz_bank.read_bank, units, path)
        log = Path(directory) / "progress"
        with patch.object(study, "LOG", log), patch.object(study, "read_log", side_effect=AssertionError), \
                patch.object(sys, "argv", ["study.py", "quiz", "m09"]), \
                patch.object(sys, "stdin", StringIO("a\nb\nc\n")), redirect_stdout(StringIO()) as out:
            study.main()
        need("答对 " in out.getvalue() and not log.exists(), "自测不应要求或创建学习记录")


if __name__ == "__main__":
    units = study.curriculum()
    bank = quiz_bank.read_bank(units)
    check_feedback()
    check_format()
    print("PASS 90 道随堂自测、270 个选项与反馈、6 组格式错例、退出与记录隔离")
