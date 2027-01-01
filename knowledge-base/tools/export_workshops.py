"""Export selected public workshops as a portable ZIP. Never execute or collect student code."""
import argparse
from io import BytesIO
import json
from pathlib import Path
import posixpath
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from urllib.parse import unquote, urlsplit
import zipfile

from check_workshops import KB, KEYS, LESSONS, SUPPLEMENTS, TEST, checked_solution, examples

sys.path.insert(0, str(KB.parent))
import reader
import reader_assets


GUIDES = {"实战选课指南": "choose", "故障复盘": "incidents", "实战术语速查": "terms"}


def html_pages(archive, pages, entries):
    """Build standalone pages once. No server, CDN or runtime Markdown parser."""
    node = shutil.which("node")
    if not node:
        raise ValueError("生成网页需要 Node.js 20 或更新版本")
    assets = reader_assets.load(reader.ROOT / ".reader-cache")
    scripts = [next((val[0] for key, val in assets.items() if key.endswith("/" + name)), None)
               for name in ("marked.umd.js", "katex.min.js")]
    if not all(scripts):
        raise ValueError("生成网页前请在仓库根目录运行 python3 reader.py --prepare-offline")
    compiler = Path(__file__).with_name("build_workshop_html.js")
    with TemporaryDirectory() as tmp:
        modules = [Path(tmp) / name for name in ("marked.cjs", "katex.cjs")]
        for dest, source in zip(modules, scripts):
            dest.write_bytes(source)
        result = subprocess.run([node, compiler, *modules], capture_output=True, text=True,
                                encoding="utf-8", timeout=90,
                                input=json.dumps({"pages": pages, "entries": entries}, ensure_ascii=False))
    if result.returncode:
        raise ValueError("生成网页失败 " + result.stderr)
    for name, content in json.loads(result.stdout).items():
        archive.writestr(name, content)
    for name in ("workshops.css", "workshops.js", "workshop-models.js", "workshop-pack.css", "workshop-pack.js"):
        archive.writestr("assets/" + name, (reader.WEB / name).read_bytes())


def page_text(file, destinations):
    """Preserve external references and rewrite links to the selected, packaged pages."""
    source = file.relative_to(KB).as_posix()
    folder = posixpath.dirname(destinations[source])

    def rewrite(match):
        label, href = match.groups()
        parts = urlsplit(href)
        if parts.scheme or parts.netloc or not parts.path:
            return match[0]
        absolute = posixpath.join(posixpath.dirname(source), unquote(parts.path))
        target = destinations.get(posixpath.normpath(absolute))
        if target:
            fragment = "#" + parts.fragment if parts.fragment else ""
            return f"[{label}]({posixpath.relpath(target, folder)}{fragment})"
        return label + "（见主库）"

    in_code = False
    lines = []
    for line in file.read_text(encoding="utf-8").splitlines(keepends=True):
        if line.startswith("```"):
            in_code = not in_code
        if not in_code:
            line = re.sub(r"\[([^\[\]\n]+)\]\(([^)\n]+)\)", rewrite, line)
        lines.append(line)
    return "".join(lines)


def build_pack(requested, answers=False, html=False):
    catalog = {row["code"]: row for row in reader.workshop_lessons()}
    selected = {name.upper() for name in requested}
    missing = selected - catalog.keys()
    if missing:
        raise ValueError("目录里没有这些课号 " + "、".join(sorted(missing)))
    codes = [name for name in catalog if not selected or name in selected]
    if not codes:
        raise ValueError("实战目录为空")
    destinations = {reader.WORKSHOP_INDEX: "README.md"}
    guides = {}
    for title, (slug, _) in SUPPLEMENTS.items():
        if slug == "start" or len(codes) == len(catalog):
            guides[f"知识体系补全/{title}.md"] = slug + ".md"
            if answers:
                guides[f"answers/{title}.md"] = f"answers/{slug}.md"
    if len(codes) == len(catalog):
        for title, stem in GUIDES.items():
            guides[f"知识体系补全/{title}.md"] = stem + ".md"
            if answers and title != "实战术语速查":
                guides[f"answers/{title}.md"] = f"answers/{stem}.md"
    destinations.update(guides)
    for code in codes:
        destinations[catalog[code]["path"]] = f"lessons/{code}.md"
        if answers:
            destinations[f"answers/工程实战/{code}.md"] = f"answers/{code}.md"
    intro = ["# 工程实战练习包", "",
             "用支持 Markdown 的编辑器打开 lessons 里的讲义。标注「见主库」的先修、延伸和其他资料在完整课程中。"
             "外部参考链接需要联网，程序和练习只需要 Python 3.11 或更高版本。", "",
             "先解压到自己的练习目录。选一讲，写下预期，再去 demo 文件夹运行对应程序。"
             "例如在 demo 目录中运行 `python3 " + codes[0] + "-demo-1.py`。预期输出放在 expected。", "",
             "带自测的练习文件在 practice 目录。读完独立练习要求，补全函数，保留自测部分。"
             "直接运行修改后的文件，别加 `-O`。看到 PASS 后再自己加一条能识别错误解法的测试。", "",
             "[第一次运行自测](start.md) 时，可以用 practice/boxes.py 走一遍纸盒练习。", "",
             ("参考答案单放在 answers 目录。想给参考实现跑同一套自测，运行对应的 -checked.py 文件。"
              "最后一行应为 PASS 和课号。" if answers else "本包未附参考答案。交卷后可在主库按课号核对。"), ""]
    if html:
        intro[2:2] = ["解压全部文件后，打开 [index.html](index.html) 阅读和推演。可调实验在本地浏览器运行。", ""]
    if "choose.md" in guides.values():
        intro.extend(["[从十五道自查题选课](choose.md) · [做一次故障复盘](incidents.md) · [查中英术语](terms.md)"
                      " · [综合练习，核对跨设备阅读时长](reading.md)", ""])
    data = BytesIO()
    with zipfile.ZipFile(data, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        pages = {}
        def write_page(page):
            location = destinations[page.relative_to(KB).as_posix()]
            pages[location] = page_text(page, destinations)
            archive.writestr(location, pages[location])

        for name in guides:
            write_page(KB / name)
        for title, (slug, stem) in SUPPLEMENTS.items():
            if slug + ".md" not in guides.values():
                continue
            question, = examples(LESSONS.parent / (title + ".md"))
            archive.writestr(f"practice/{stem}.py", question[1])
            archive.writestr(f"expected/{stem}.txt", question[2])
            if answers:
                source, = examples(KEYS.parent / (title + ".md"))
                archive.writestr(f"answers/{stem}-answer-1.py", source[1])
                archive.writestr(f"answers/{stem}-answer-1.txt", source[2])
                _, program, expected = checked_solution(stem, question, [source])
                archive.writestr(f"answers/{stem}-checked.py", program)
                archive.writestr(f"answers/{stem}-checked.txt", expected)
        group = None
        for code in codes:
            entry = catalog[code]
            if entry["group"] != group:
                group = entry["group"]
                intro.extend(["## " + group, ""])
            links = [f"[{code} {entry['title']}](lessons/{code}.md)"]
            starter = None
            for base in [LESSONS, KEYS] if answers else [LESSONS]:
                page = base / f"{code}.md"
                if page.is_symlink() or page.resolve().parent != base.resolve():
                    raise ValueError("仅打包库内讲义 " + code)
                write_page(page)
                samples = list(examples(page))
                for i, (label, source, expected) in enumerate(samples, 1):
                    if base == KEYS:
                        stem = f"answers/{code}-answer-{i}"
                    elif TEST in source:
                        starter = (label, source, expected)
                        stem = f"practice/{code}"
                        links.append(f"[自测文件]({stem}.py)")
                    else:
                        stem = f"demo/{code}-demo-{i}"
                    archive.writestr(stem + ".py", source)
                    output = stem if base == KEYS else "expected/" + posixpath.basename(stem)
                    archive.writestr(output + ".txt", expected)
            if answers:
                if starter is None:
                    raise ValueError(f"{code} 没有配套自测")
                _, program, expected = checked_solution(code, starter, samples)
                archive.writestr(f"answers/{code}-checked.py", program)
                archive.writestr(f"answers/{code}-checked.txt", expected)
                links.append(f"[核对答案](answers/{code}.md)")
            intro.extend([" · ".join(links), ""])
        archive.writestr("README.md", "\n".join(intro))
        if html:
            html_pages(archive, pages, [catalog[code] for code in codes])
    return data.getvalue(), len(codes)


def main():
    parser = argparse.ArgumentParser(description="打包离线工程实战。只复制公开材料，不执行示例。")
    parser.add_argument("file", type=Path, help="要新建的 ZIP 文件")
    parser.add_argument("lessons", nargs="*", help="课号，可选多讲，如 Z01 A01。不填则导出全部实战")
    parser.add_argument("--answers", action="store_true", help="另附参考答案及其程序，默认不附")
    parser.add_argument("--html", action="store_true", help="附带可直接打开的离线网页，需 Node.js 和已校验的本地排版组件")
    args = parser.parse_args()
    try:
        content, count = build_pack(args.lessons, args.answers, args.html)
        with args.file.open("xb") as output:
            output.write(content)
    except FileExistsError:
        parser.error(f"{args.file} 已存在，请改用新文件名")
    except (OSError, ValueError, subprocess.TimeoutExpired) as error:
        parser.error(str(error))
    print(f"已导出 {count} 讲到 {args.file}")


if __name__ == "__main__":
    main()
