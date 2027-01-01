"""Exercise a trusted local copy of Tiny with numeric <=, including its CLI."""
import argparse
from itertools import product
from pathlib import Path
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory

from project_checks import KB, block, fails, need


def check(path):
    work = runpy.run_path(str(path))
    tree = work["parse"]("print 1+2<=3*4;")[0][1]
    need((tree[0], tree[1][0], tree[2][0], tree[3]) == ("<=", "+", "*", 9), "优先级或偏移")
    for a, b in product(range(-3, 4), repeat=2):
        values = work["run"](f"let a={a}; print a<={b}; print a=={b};")
        need(len(values) == 2 and values[0] is (a <= b) and values[1] is (a == b), f"比较 {a}, {b}")
    for expr, phase in [("true<=3","type"), ("1<=2<=3","type"), ("if true then false else 1<=false","type"),
                        ("1<2","lex"), ("3<=","parse"), ("if 3<=2 then 4 else 2/0","runtime"),
                        ("if 3<=3 then 4 else 2/0", None)]:
        p = subprocess.run([sys.executable, path, f"print 9; print {expr};"], timeout=5,
                           capture_output=True, text=True)
        if phase:
            need(p.returncode == 2 and not p.stdout and p.stderr.startswith(phase + " "), expr)
        else:
            need(p.returncode == 0 and p.stdout == "9\n4\n", expr)


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    group = cli.add_mutually_exclusive_group(required=True)
    group.add_argument("file", nargs="?", type=Path)
    group.add_argument("--self-test", action="store_true")
    args = cli.parse_args()
    if args.file:
        check(args.file)
    else:
        source = (KB / "examples/tiny_language.py").read_text(encoding="utf-8")
        for line in block("P3", "text").splitlines():
            old, new = line.split("  →  ")
            need(source.count(old) == 1, f"检查答案中的替换位置 {old}")
            source = source.replace(old, new.replace("\\n", "\n"))
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "extension.py"
            path.write_text(source, encoding="utf-8")
            check(path)
            path.write_text(source.replace("return left <= right", "return left < right"), encoding="utf-8")
            fails(check, path)
    print("PASS P3 扩展比较、49 组边界和 7 个进程检查")
