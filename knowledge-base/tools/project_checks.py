"""Shared command line for the advanced labs. Execute only trusted submissions."""
import argparse
from pathlib import Path
import re
import runpy
import sys
from tempfile import TemporaryDirectory

KB = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KB / "examples"))


def block(stem, language="python"):
    page = (KB / "answers" / f"{stem}.md").read_text(encoding="utf-8")
    code, = re.findall(rf"^```{language}\n(.*?)^```", page, re.M | re.S)
    return code


def need(ok, hint):
    if not ok:
        raise ValueError(hint)


def fails(function, *args, error=ValueError):
    try:
        function(*args)
    except error:
        return
    raise ValueError(f"{function.__name__} 应拒绝这组输入")


def run(stem, check, demo, mistakes):
    cli = argparse.ArgumentParser(description="只执行自己信任的本地作答。")
    group = cli.add_mutually_exclusive_group(required=True)
    group.add_argument("file", type=Path, nargs="?")
    group.add_argument("--self-test", action="store_true")
    group.add_argument("--demo", action="store_true")
    args = cli.parse_args()
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / "answer.py"
        if args.file:
            path = args.file
        else:
            text = block(stem)
            path.write_text(text, encoding="utf-8")
        student = runpy.run_path(str(path))
        if args.demo:
            demo(student)
            return
        stats = check(student)
        print(f"PASS {stem} {stats}")
        if args.self_test:
            for old, bad in mistakes:
                need(text.count(old) == 1, f"更新错例位置 {old}")
                path.write_text(text.replace(old, bad), encoding="utf-8")
                altered = runpy.run_path(str(path))
                try:
                    check(altered)
                except (ValueError, AssertionError):
                    continue
                raise AssertionError(f"漏检错例 {bad}")
            print(f"PASS {stem} 拦住 {len(mistakes)} 个故意错误版本")
        else:
            print("还需独立提交推理、反例与迁移证据。")
