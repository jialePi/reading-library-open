"""Derive the book navigator from the preserved catalog, notes and curriculum."""
from collections import defaultdict
from pathlib import Path
import posixpath
import re
from urllib.parse import unquote

# Potential editions and excerpts are leads only. Never inherit their topics.
RELATED = {
    "待核版次": [(47,52), (59,65), (73,85), (103,284), (121,122), (139,290,297),
                 (146,151), (162,171,218,249), (177,186), (206,213), (219,220),
                 (221,230), (223,224)],
    "分卷或节选": [(16,17), (43,247,248), (76,126)],
}
GUIDE = Path("知识体系补全") / "书目使用指南.md"


def topics(text):
    return list(dict.fromkeys(unquote(link) for link in
                re.findall(r"\]\((?:\.\./)+(topics/[^#)]+\.md)", text)))


def module_readings(route_text):
    """Extract the ordered assignments, retaining every context for a shared reading."""
    result = {}
    for code, title, section in re.findall(r"^## (M\d\d) ([^\n]+)\n(.*?)(?=^## |\Z)", route_text, re.M | re.S):
        core = section.partition("### 核心学习顺序")[2].partition("### 结业任务与通过标准")[0]
        items, seen, goal = [], set(), ""
        for line in core.splitlines():
            if not line.strip():
                continue
            group = re.fullmatch(r"\*\*(.+)\*\*", line)
            if group:
                goal = group[1].replace("`", "")
                continue
            link = re.fullmatch(r"(\d+)\. \[(.+?)\]\(\.\./(topics/[^#)]+\.md)\)", line)
            if not link or not goal or int(link[1]) != len(items) + 1:
                raise ValueError(f"{code} 核心阅读目标或编号有误，检查 {line[:50]}")
            path = unquote(link[3])
            if path in seen or ".." in path.split("/"):
                raise ValueError(f"{code} 重复或无效的讲义路径 {path}")
            seen.add(path)
            items.append(dict(title=link[2], path=path, goal=goal))
        if code in result or not items:
            raise ValueError(f"{code} 模块编号重复或阅读清单为空")
        result[code] = dict(title=title, items=items)
    return result


FOOTER = "<!-- reading-path -->"
END_FOOTER = "<!-- /reading-path -->"


def reading_footers(modules, route):
    """Make the route usable in any Markdown reader, including shared lectures."""
    rows = defaultdict(list)
    for code, module in modules.items():
        items = module["items"]
        drill = "M01-M15.md" if code <= "M15" else "M16-M30.md"
        for i, item in enumerate(items):
            path = item["path"]

            def link(label, target, fragment=""):
                rel = posixpath.relpath(target, posixpath.dirname(path))
                href = rel.replace("%", "%25").replace(" ", "%20").replace("(", "%28").replace(")", "%29")
                return f"[{label}]({href}{fragment})"

            anchor = "#" + code.lower()
            cells = [link(f"{code} · 第 {i+1}/{len(items)} 讲", route, anchor)]
            if i:
                cells.append(link("上一讲 · " + items[i-1]["title"], items[i-1]["path"]))
            if i+1 < len(items):
                cells.append(link("下一讲 · " + items[i+1]["title"], items[i+1]["path"]))
            else:
                cells.append(link("独立补练", posixpath.join(posixpath.dirname(route), drill), anchor))
            rows[path].append("　·　".join(cells))
    return {path: FOOTER + "\n\n---\n\n" + "\n\n".join(lines) + f"\n\n{END_FOOTER}\n"
            for path, lines in rows.items()}


def enrich(rows, kb, route_text):
    sections = module_readings(route_text)
    modules = defaultdict(list)
    for unit, module in sections.items():
        for item in module["items"]:
            modules[item["path"]].append(unit)
    same = defaultdict(list)
    by_id = {row["id"]: row for row in rows}
    for row in rows:
        same[row["title_plain"]].append(row["id"])
        note = (kb / row["path"]).resolve()
        if not note.is_relative_to((kb / "books").resolve()):
            raise ValueError("书目笔记路径越界")
        text = note.read_text(encoding="utf-8")
        heading = re.match(r"^# (.+)\n\n小课 #(\d+)　·　\[(M\d\d) ([^\]]+)\]", text)
        task = re.search(r"^\*\*自己试\*\*　?(.+)$", text, re.M)
        if not heading or heading[2] != row["id"] or not task:
            raise ValueError(f"小课 #{row['id']} 缺少课题、编号或独立练习")
        code = heading[3]
        if code not in sections or heading[4] != sections[code]["title"]:
            raise ValueError(f"小课 #{row['id']} 所属模块不符")
        row["module"] = code
        row["lesson"] = heading[1]
        row["question"] = task[1].strip().replace("`", "")
        direct = topics(text)
        row["own_topics"] = direct
        row["modules"] = sorted({u for topic in direct for u in modules[topic]})
        row["usage"] = "核心讲义" if row["modules"] else "专题讲义" if direct else "独立小课"
        row["related"] = {}
    for reason, groups in RELATED.items():
        for group in groups:
            for i in map(str, group):
                by_id[i]["related"].update({str(j): reason for j in group if str(j) != i})
    for row in rows:
        peers = [key for key in same[row["title_plain"]] if key != row["id"]]
        row["related"].update({key: "同名" for key in peers})
        merged = {}
        for key in [row["id"], *peers]:
            for path in by_id[key]["own_topics"]:
                merged.setdefault(path, dict(path=path, title=Path(path).stem, source=key))
        row["topics"] = list(merged.values())
    return rows
