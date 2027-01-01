"""Check follow-up tasks against their module-specific reference solvers."""
import argparse
from contextlib import redirect_stdout
from io import StringIO
import random
import sys
from unittest.mock import patch

from project_checks import KB, need

sys.path.insert(0, str(KB.parent))
import drill_bank
import study
import variants
from variants import algorithms, languages, systems


def rendered(code, item, response="", **opts):
    with patch("builtins.input", return_value=response), redirect_stdout(StringIO()) as out:
        drill_bank.follow_up(code, 1, item, **opts)
    return out.getvalue()


def check_module(code, exhaustive):
    tasks = [variants.generate(code, n) for n in range(1, 65)]
    first = tasks[0]
    need(first == variants.generate(code, 1), f"{code} 相同题号得到了不同问题")
    need(len({t.prompt for t in tasks}) >= 8 and len({t.answer for t in tasks}) >= 3, f"{code} 输入变化不足")
    heading = drill_bank.load(code).groups[f"k{first.group}"].title
    need(first.prompt in rendered(code, first) and heading in rendered(code, first)
         and first.explanation not in rendered(code, first) and first.hint not in rendered(code, first),
         f"{code} 变式题面、知识点或答案隔离")
    need(first.hint in rendered(code, first, hint=True) and first.explanation in rendered(code, first, answer=True)
         and "参考值一致" in rendered(code, first, " " + first.answer, check=True)
         and "写法不同" in rendered(code, first, first.answer + "?", check=True), f"{code} 变式反馈")
    for n in (range(1, 10000) if exhaustive else [*range(1, 65), 137, 7000, 9999]):
        task = variants.generate(code, n)
        need(1 <= task.group <= 4 and task.group == first.group and
             all(isinstance(text, str) and text.strip() for text in
                 (task.prompt, task.hint, task.answer, task.explanation)) and
             len(task.answer) <= 40 and not any(c.isspace() for c in task.answer),
             f"{code} 第 {n} 号变式的知识点或字段格式")


def main():
    parser = argparse.ArgumentParser(description="检查三十类变式的独立参考计算与题面格式")
    parser.add_argument("--all", action="store_true", help="另遍历全部题号检查生成和格式")
    args = parser.parse_args()
    state = random.getstate()
    codes = {code for code in study.curriculum() if code.startswith("M")}
    need(set(variants.bank()) == codes, "变式和模块编号不一致")
    for key, seed in [("M00", 4), ("M05", -1), ("M05", 0), ("M05", 10000), ("M05", True)]:
        try:
            variants.generate(key, seed)
        except ValueError:
            continue
        raise ValueError(f"意外接受 {key} {seed}")
    for source in (algorithms, languages, systems):
        source.check()
    for code in sorted(codes):
        check_module(code, args.all)
    need(state == random.getstate(), "变式不应修改全局随机状态")
    print("PASS 30 类变式的独立复算、分组、可重复性、提示与核对。"
          + ("另核对 299970 个模块与题号组合的生成格式。" if args.all else ""))


if __name__ == "__main__":
    main()
