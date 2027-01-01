"""Refresh only the bounded navigation footer on numbered core readings."""
import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import reading_sources as sources
import study


def with_footer(text, footer):
    if sources.FOOTER not in text and sources.END_FOOTER not in text:
        return text.rstrip() + "\n\n" + footer
    before, _, tail = text.partition(sources.FOOTER)
    if text.count(sources.FOOTER) != 1 or text.count(sources.END_FOOTER) != 1 or not tail.rstrip().endswith(sources.END_FOOTER):
        raise ValueError("请先检查讲义底部的 reading-path 标记及其后的正文")
    return before.rstrip() + "\n\n" + footer


def main():
    cli = argparse.ArgumentParser(description="按模块路线同步讲义页末导航，默认只预览变动")
    cli.add_argument("--write", action="store_true", help="仅改动标记段，缺少时追加导航")
    args = cli.parse_args()
    modules = sources.module_readings((study.KB / study.MODULES).read_text(encoding="utf-8"))
    pending = {}
    for path, footer in sources.reading_footers(modules, study.MODULES).items():
        file = (study.KB / path).resolve()
        if not file.is_relative_to(study.KB / "topics"):
            raise SystemExit(f"越界的讲义路径 {path}")
        text = file.read_text(encoding="utf-8")
        try:
            updated = with_footer(text, footer)
        except ValueError as error:
            raise SystemExit(f"{path} {error}") from None
        if updated != text:
            pending[file] = updated
    for file, updated in pending.items():
        print(file.relative_to(study.KB))
        if args.write:
            file.write_text(updated, encoding="utf-8")
    print("已同步" if args.write else "待同步", len(pending), "篇讲义")


if __name__ == "__main__":
    main()
