"""Replay trusted examples from the graduation cases. Never run student files."""
import argparse
from importlib.util import find_spec
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

from project_checks import KB, block, need

EXAMPLES = KB / "examples" / "finals"
SCRIPTS = {
    1: "check.py", 2: "check.py", 3: "check.py", 4: "check.py", 8: "trace.py",
    10: "delivery.py", 11: "desk.py", 12: "sorter.py", 13: "replay.py", 14: "replay.sh",
    15: "replay.py", 16: "replay.py", 17: "check.py", 18: "check.py", 19: "check.py",
    20: "replay.py", 21: "release.py", 22: "compare.py", 26: "check.py", 27: "replay.py",
    28: "history.py", 29: "replay.py", 30: "catalog.py",
}
TOOLS = {1: ("cc",), 14: ("bash", "awk", "find", "mktemp"), 17: ("rustc", "cargo"),
         18: ("c++",), 27: ("git",)}
# Expected lines are independent checkpoints for the self-contained answer snippets.
ANSWERS = {
    5: ["[1, 3, 8, 22, 60, 164]"],
    6: ["3 6.00 2.00 4 0.0004", "2 6.00 2.00 0 0.0068", "3 6.00 2.00 5 0.0004",
        "2 6.00 2.00 0 0.0104", "3 6.00 2.00 4 0.0016", "2 6.00 2.00 0 0.0080"],
    7: ["36.8 30.03 43.57", "16.0 2.35 29.65", "[1, 3, 5, 7, 9]"],
    9: ["10.4%"], 23: ["[3] [9] 8"], 24: ["6 [0, 5, 6, 8, 12, 18, 24] [0, None, 1, None, 2, 3, 4]"],
}


def execute(script, *args, encoding=None):
    command = ["bash"] if script.suffix == ".sh" else [sys.executable, "-B"]
    run = subprocess.run([*command, str(script), *args], cwd=KB.parent, timeout=90,
                         stdin=subprocess.DEVNULL, text=True, encoding=encoding, capture_output=True)
    if run.returncode:
        print(run.stdout, file=sys.stderr)
        print(run.stderr, file=sys.stderr)
        run.check_returncode()
    need(run.stdout is not None and run.stderr is not None, f"{script.name} 的输出读取失败")
    return run.stdout


def check(number):
    code = f"M{number:02}"
    missing = [tool for tool in TOOLS.get(number, ()) if not shutil.which(tool)]
    if missing:
        print(f"SKIP {code} 缺少 {', '.join(missing)}")
        return False
    folder = EXAMPLES / code.lower()
    if number in SCRIPTS:
        output = execute(folder / SCRIPTS[number], encoding="utf-8" if number == 26 else None)
        if number == 26:
            need("PASS M26 共 34 次检查。" in output, "M26 缺少完整的自检结果")
    elif number == 25:
        # This case refers explicitly to the existing shared-key and ledger lab.
        execute(KB / "tools" / "check_p4.py", "--demo")
    else:
        need(number in ANSWERS, f"{code} 缺少验算入口")
        with TemporaryDirectory() as directory:
            path = Path(directory) / "example.py"
            path.write_text(block(code), encoding="utf-8")
            output = execute(path)
            for wanted in ANSWERS[number]:
                need(wanted in output, f"{code} 缺少预期结果 {wanted}")
    if number in (9, 20, 21):
        page = (KB / "知识体系补全" / (code + ".md")).read_text(encoding="utf-8")
        snippet, = re.findall(r"^```python\n(.*?)^```", page, re.M | re.S)
        with TemporaryDirectory() as directory:
            path = Path(directory) / "trial.py"
            path.write_text(snippet, encoding="utf-8")
            expected = {9: "0.81127812", 20: "71 [('hello',)]", 21: "[]"}
            need(expected[number] in execute(path), f"{code} 的起步例子与预测不符")
    if number == 2:
        execute(folder / "check.py", "--only", "rankings", "--recent")
    if number == 3:
        execute(folder / "check.py", "--only", "roster", "--extra")
    if number in (6, 26):
        packages = ["numpy"] if number == 6 else ["numpy", "pandas"]
        if all(find_spec(pkg) for pkg in packages):
            execute(folder / ("precision.py" if number == 6 else "compare.py"))
        else:
            print(f"SKIP {code} 选做的数值库复核需要 {'、'.join(packages)}")
    print(f"PASS {code} 参考计算")
    return True


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description="只运行库内结业演练的指定参考程序。省略模块号时逐项核对。")
    cli.add_argument("module", nargs="?", type=str.upper, choices=[f"M{i:02}" for i in range(1, 31)])
    args = cli.parse_args()
    targets = [int(args.module[1:])] if args.module else range(1, 31)
    count = sum(check(number) for number in targets)
    print(f"已复算 {count}/{len(targets)} 组。证明、答辩、程序的适用范围和独立作答另行核对。")
