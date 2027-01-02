"""Check published lesson pairs and execute their teaching examples in order."""
from pathlib import Path
import re
import subprocess
import sys

KB = Path(__file__).resolve().parents[1]
COURSES = "9020 9021 9024 9311 9331 9414 9417 9444 9820".split()


def check_routes():
    """Keep the course map, module and exercise navigable in both directions."""
    modules = {
        "9020": "05", "9021": "02", "9024": "01", "9311": "16", "9331": "15",
        "9414": "10", "9417": "10", "9444": "11", "9820": "21",
    }
    overview = (KB / "课程地图.md").read_text("utf-8")
    core = (KB / "知识体系补全/30模块核心路线.md").read_text("utf-8")
    index = (KB / "课程实验.md").read_text("utf-8")
    for code in COURSES:
        module = f"M{modules[code]}.md"
        page = f"课程实验/COMP{code}.md"
        module_text = (KB / "知识体系补全" / module).read_text("utf-8")
        lesson = (KB / "知识体系补全" / page).read_text("utf-8")
        anchor = "m" + modules[code]
        section = core.partition(f'<a id="{anchor}"></a>')[2].split('<a id="m', 1)[0]
        if (f"](知识体系补全/30模块核心路线.md#{anchor})" not in overview
                or f"]({module})" not in section
                or f"](知识体系补全/{module})" not in index
                or module_text.count(f"]({page})") != 1
                or f"](../{module})" not in lesson):
            raise SystemExit(f"COMP{code} 与 {module} 或课程地图之间缺少入口")
    print("PASS 九门实验从八阶段课程地图、模块讲义到独立题的双向导航")


def check_reading_sources():
    """Cross-check the two indexes and the cited material without fetching books."""
    # Short title, lesson(s), and a distinguishing link for each work's use.
    works = {
        "方法谈": ("R01", "www.gutenberg.org/files/59/"),
        "The Demon-Haunted World": ("R01", "theness.com/neurologicablog/invisible-pink-unicorns/"),
        "Brilliant Blunders": ("R01", "www.nybooks.com/articles/2014/04/24/reading-brilliant-blunders/"),
        "国富论": ("R02 R10", "www.gutenberg.org/files/38194/"),
        "Behave": ("R03", "preposterousuniverse.com/podcast/2021/02/15/134-robert-sapolsky"),
        "The 7 Habits of Highly Effective People": ("R03", "www.franklincovey.com/courses/the-7-habits/habit-3/"),
        "Sapiens": ("R04", "www.ynharari.com/book/sapiens/"),
        "Homo Deus": ("R04", "www.ynharari.com/homo-deus-after-god-and-man-algorithms-"),
        "Nexus": ("R04", "www.ynharari.com/book/nexus/"),
        "Cosmos": ("R05", "www.penguinrandomhouse.com/books/159730/cosmos"),
        "The Invisible Man": ("R12", "www.gutenberg.org/ebooks/5230"),
        "The Island of Doctor Moreau": ("R13", "www.gutenberg.org/ebooks/159"),
        "The War of the Worlds": ("R14", "www.gutenberg.org/ebooks/36"),
        "The Time Machine": ("R05 R11", "www.gutenberg.org/files/35/"),
        "三体": ("R05", "us.macmillan.com/books/9780765377067/thethreebodyproblem/"),
        "两门新科学的对话": ("R06", "en.wikisource.org/wiki/Dialogues_Concerning_Two_New_Sciences/Third_Day"),
        "The Selfish Gene": ("R07", "books.google.com/books/about/The_Selfish_Gene.html?id=WkHO9HI7koEC"),
        "Predictably Irrational": ("R08", "danariely.com/excerpts/"),
        "两大世界体系的对话": ("R09", "pages.jh.edu/rrynasi1/PrincipleOfRelativity/Literature/Galileo/Galileo1632"),
    }
    guide = (KB / "跨学科研读.md").read_text("utf-8").split("### 逐书核读")[-1].split("\n### ")[0]
    catalog = (KB / "研读书目索引.md").read_text("utf-8")
    selected, _, rest = catalog.partition("\n## 另有")
    rows = re.findall(r"^\| ([^|]+) \| ([^|]+) \| ([^|]+) \| ([^|]+) \|$", selected, re.M)[2:]
    if len(rows) != len(works) or {row[0] for row in rows} != works.keys():
        raise SystemExit("研读书目索引的选读作品有遗漏或重复")
    for title, entries, links, scope in rows:
        codes, source = works[title]
        reference = f"《{title}》· {codes.replace(' ', '、')}"
        if guide.count(reference + " |") != 1 or not scope.strip():
            raise SystemExit(f"{title} 缺少逐书核读、讲次或证据范围")
        expected = 2 if title in {"The Time Machine", "The Selfish Gene"} else 1
        if len(entries.split("、")) != expected:
            raise SystemExit(f"{title} 的目录条目数量不符")
        for code in codes.split():
            page = f"知识体系补全/跨学科研读/{code}.md"
            lesson = (KB / page).read_text("utf-8")
            sources = lesson.partition("\n## 来源与范围\n")[2].split("\n## ")[0]
            if f"[{code}]({page}#来源与范围)" not in links or f"](https://{source}" not in sources:
                raise SystemExit(f"{title} 与 {code} 的来源链接不匹配")

    entry = r"(小说|非虚构|生物|物理|心理) (EPUB|PDF|MOBI) `([0-9a-f]{12})`"
    if (selected.count("分章导读 · "), selected.count("主题选读 · "), rest.count("待核可用正文与版本")) != (5, 14, 80):
        raise SystemExit("书目的分章、选读或待核状态有误")
    pending = re.findall(r"^\| ([^|]+) \| [^|]+ \| 待核可用正文与版本 \|$", rest, re.M)
    if len(pending) != 80 or len(set(pending)) != 76:
        raise SystemExit("待核条目与短题名数量不符")
    used = re.findall(entry, selected)
    other = re.findall(entry, rest)
    entries = used + other
    if (len(used), len(other), len(set(entries)), len({e[2] for e in entries})) != (21, 80, 101, 100):
        raise SystemExit("目录条目、跨目录重复或作品范围与固定目录不符")
    for fmt, count in {"EPUB": 48, "PDF": 45, "MOBI": 8}.items():
        if sum(e[1] == fmt for e in entries) != count:
            raise SystemExit(f"{fmt} 记录数与固定目录不符")
    print(f"PASS 研读来源 · {len(works)} 部作品，{len(used)} 条对应记录，另有 {len(other)} 条线索、{len(set(pending))} 个短题名")


def check_wells_sections():
    """Check both halves of all chapter links, including separate prefaces and epilogues."""
    def chapters(n, volume=""):
        return [f"{volume}第{i}章" for i in range(1, n + 1)]

    expected = {
        "R11": chapters(16) + ["尾声"],
        "R12": chapters(28) + ["尾声"],
        "R13": ["引言"] + chapters(22),
        "R14": chapters(17, "上卷") + chapters(10, "下卷"),
    }
    for code, labels in expected.items():
        route = f"跨学科研读/{code}.md"
        lesson, solution = ((KB / folder / route).read_text("utf-8")
                            for folder in ("知识体系补全", "answers"))
        for doc, target, action in [(lesson, "answers", "对照"), (solution, "知识体系补全", "回到")]:
            chapters_only = doc.split("## 换一个场景")[0].split("## 独立题复核")[0]
            if re.findall(r"^## (.+)$", chapters_only, re.M) != labels:
                raise SystemExit(f"{code} 分章缺失、重复或顺序有误")
            for label, section in zip(labels, chapters_only.split("\n## ")[1:], strict=True):
                link = f"[{action}{label}](../../{target}/{route}#{label})"
                if section.count(link) != 1 or not section.partition("\n")[2].partition(link)[0].strip():
                    raise SystemExit(f"{code} {label} 缺少内容或双向链接")
        if lesson.count("**追问**") != len(labels):
            raise SystemExit(f"{code} 缺少逐章问题")
    print("PASS 威尔斯四部分章导读与 96 组追问、参考解和返回链接")


def check_pairs(folder, codes, *, expected=None):
    index = (KB / (folder + ".md")).read_text("utf-8")
    for code in codes:
        name = code + ".md"
        lesson = KB / "知识体系补全" / folder / name
        answer = KB / "answers" / folder / name
        first, second = (p.read_text("utf-8") for p in (lesson, answer))
        if index.count(f"]({lesson.relative_to(KB).as_posix()})") != 1:
            raise SystemExit(f"{code} 入口缺失或重复")
        if first.splitlines()[0] != second.splitlines()[0] or "## 独立练习" not in first:
            raise SystemExit(f"{code} 题面与参考解标题不匹配")
        if f"../../answers/{folder}/{name}" not in first or f"{name}#独立练习" not in second:
            raise SystemExit(f"{code} 练习与答案未双向链接")
        if "通过标准" not in first or "## 来源与范围" not in first:
            raise SystemExit(f"{code} 缺少自查或来源")
        if folder in {"跨学科研读", "逐章研读", "方法谈"}:
            # The reader mounts a comparison from the first three-column step table.
            lines = first.splitlines()
            start = next((i for i, row in enumerate(lines) if row.startswith("| 推演步骤 |")), None)
            if start is None:
                raise SystemExit(f"{code} 缺少逐步对照表")
            rows = []
            for line in lines[start:]:
                if not line.startswith("|"):
                    break
                rows.append(line)
            if len(rows) < 4 or any(row.count("|") != 4 for row in rows):
                raise SystemExit(f"{code} 对照表需要三列和至少两个步骤")
        blocks = []
        for text in (first, second):
            snippets = re.findall(r"^```python\n(.*?)^```", text, re.S | re.M)
            if not snippets:
                raise SystemExit(f"{code} 缺少可运行示例")
            blocks.append("\n".join(snippets))
        if expected is not None:
            # These examples and solutions also work when copied individually.
            for block, output in zip(blocks, expected[code], strict=True):
                result = subprocess.run([sys.executable, "-I", "-c", block], check=True,
                                        timeout=10, stdout=subprocess.PIPE, text=True)
                if result.stdout.strip() != output:
                    raise SystemExit(f"{code} 运行结果不符：{result.stdout!r}")
            continue
        # Each answer reuses the student's initial definitions, in a fresh interpreter per pair.
        subprocess.run([sys.executable, "-I", "-c", "\n".join(blocks)],
                       check=True, timeout=10, stdout=subprocess.DEVNULL)
    print(f"PASS {folder} · {len(codes)} 组题面、推演与参考解")


def check_method():
    index = (KB / "方法谈.md").read_text("utf-8")
    catalog = (KB / "研读书目索引.md").read_text("utf-8")
    row = next((line for line in catalog.splitlines() if line.startswith("| 方法谈 |")), "")
    if not all(token in row and token in index for token in ("43acaa98ee1f", "正文未读")) or "](方法谈.md)" not in row:
        raise SystemExit("方法谈缺少作品入口、目录版本或核读范围")
    codes = [f"DM{i:02}" for i in range(1, 7)]
    if re.findall(r"\]\(知识体系补全/方法谈/(DM\d+)\.md\)", index) != codes:
        raise SystemExit("方法谈分部编号或顺序有误")
    expected = {
        "DM01": ("60 140\n60 60", "44\n77"),
        "DM02": ("['pm'] 2\n[] 2", "7"),
        "DM03": ("[]\n['A']", "['B'] ['B']\n[] []\n['A'] []"),
        "DM04": ("[True, False] False", "2 False True\n3 False False"),
        "DM05": ("2 2\nNone 2\n2 3", "(None, None, 5)\n(5, 7, 7)\n(None, 7, 7)"),
        "DM06": ("2 0 False\n3 2 False\n6 8 True", "17 ['A']\n18 []\n19 ['B']"),
    }
    for part, code in enumerate(codes, 1):
        path = f"知识体系补全/方法谈/{code}.md"
        lesson = (KB / path).read_text("utf-8")
        source = f"](https://www.gutenberg.org/files/59/59-h/59-h.htm#part{part})"
        if (not any(source in line and f"]({path})" in line for line in index.splitlines())
                or source not in lesson.partition("\n## 来源与范围\n")[2]):
            raise SystemExit(f"{code} 与英译本分部不匹配")
    check_pairs("方法谈", codes, expected=expected)


def check_source_units():
    index = (KB / "逐章研读.md").read_text("utf-8")
    tracks = {
        "AG": ("microsoft/ai-agents-for-beginners", "645f056ee3d15485211d1a0347d233931f35356b", range(0, 19)),
        "MCP": ("microsoft/mcp-for-beginners", "bb445588ff476177d8f511dc7b387aff0c501f40", range(0, 13)),
        "CS": ("stanford-cs336/lectures", "8b59b50730766695c2ffedd1a79c50cd09b9eb91", range(1, 18)),
    }
    codes = []
    for key, (repo, revision, numbers) in tracks.items():
        for number in numbers:
            code = f"{key}{number:02}"
            codes.append(code)
            path = KB / "知识体系补全" / "逐章研读" / f"{code}.md"
            lesson = path.read_text("utf-8")
            suffix = rf"lecture_{number:02}\.(?:py|pdf)" if key == "CS" else rf"{number:02}-[^/]+/README\.md"
            pattern = re.escape(f"https://github.com/{repo}/blob/{revision}/") + suffix
            matches = re.findall(pattern, lesson)
            if len(matches) != 1 or index.count(f"]({matches[0]})") != 1:
                raise SystemExit(f"{code} 缺少固定版本或目录链接")
    check_pairs("逐章研读", codes)


if __name__ == "__main__":
    check_method()
    check_source_units()
    check_routes()
    check_reading_sources()
    check_wells_sections()
    check_pairs("跨学科研读", [f"R{i:02}" for i in range(1, 15)])
    check_pairs("课程实验", ["COMP" + n for n in COURSES])
    check_pairs("AI开发路线", [f"AI{i:02}" for i in range(1, 8)])
