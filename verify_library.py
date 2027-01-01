"""Read-only checks for the portable study library."""
from functools import cache
import csv
import posixpath
import re
from pathlib import Path
from urllib.parse import unquote, urlsplit

import drill_bank
import quiz_bank
import reader
import reading_sources
import study
import variants

root = Path(__file__).resolve().parent
kb = root / "knowledge-base"
with (root / "catalog.csv").open(encoding="utf-8") as stream:
    rows = list(csv.DictReader(stream))
ids = [row["id"] for row in rows]
if len(set(ids)) != len(rows) or not all(i.isdecimal() for i in ids):
    raise SystemExit("书目编号为空、重复或格式错误")
missing_ids = {str(i) for i in range(1, 331)} - set(ids)
if missing_ids or len(rows) != 330:
    raise SystemExit(f"catalog.csv 应有 330 条原书单编号，实际 {len(rows)} 条，缺少 {sorted(missing_ids, key=int)}")
paths = {(kb / row["path"]).resolve() for row in rows}
if len(paths) != len(rows) or paths != set((kb / "books").rglob("*.md")):
    raise SystemExit("请核对 catalog.csv 与 books 下的笔记是否一一对应")
route = kb / "知识体系补全" / "30模块核心路线.md"
route_text = route.read_text(encoding="utf-8")
headings = list(re.finditer(r"^## (M[0-9]{2})\s", route_text, re.MULTILINE))
modules = [m[1] for m in headings]
expected = {f"M{i:02}" for i in range(1, 31)}
if variants.bank().keys() != expected:
    raise SystemExit("变式生成器和三十个模块的编号不符")
if sorted(modules) != sorted(expected):
    missing = sorted(expected - set(modules))
    extra = sorted({m for m in modules if m not in expected or modules.count(m) > 1})
    raise SystemExit(f"{route.name} 正文标题缺失 {missing}，重复或多余 {extra}")
for index, match in enumerate(headings):
    end = headings[index + 1].start() if index + 1 < len(headings) else len(route_text)
    section = route_text[match.end():end]
    for field in ("**先修**", "### 核心学习顺序", "### 结业任务与通过标准", "**材料待补/待核**"):
        if section.count(field) != 1:
            raise SystemExit(f"{route.name} {match[1]} 缺少或重复 {field}")
    if not re.search(r"^\*\*先想一想\*\*[^\n]+\n\n<details>\n<summary>核对开头的问题</summary>\n\n[^\n]+\n\n</details>", section, re.M):
        raise SystemExit(f"{match[1]} 缺少导读问题或折叠推演")
    try:
        study.module_exam(section)
    except ValueError as error:
        raise SystemExit(f"{route.name} {match[1]} {error}") from None
    if not re.search(r"^1\. \[.+?\]\(\.\./topics/", section, re.M):
        raise SystemExit(f"{match[1]} 缺少首篇核心讲义")
    if not route_text[:match.start()].endswith(f'<a id="{match[1].lower()}"></a>\n'):
        raise SystemExit(f"{match[1]} 缺少入口锚点")


@cache
def page_anchors(target):
    text = target.read_text(encoding="utf-8")
    if target.suffix == ".html":
        return set(re.findall(r'\bid="([^"]+)"', text))
    anchors = set(re.findall(r'<a\s+id="([^"]+)"', text))
    for heading in re.findall(r"^#{1,6} (.+)$", text, re.M):
        label = re.sub(r"\[([^]]+)\]\(.+?\)", r"\1", heading)
        base = re.sub(r"[^\w -]", "", label.strip().lower()).replace(" ", "-")
        fragment = base
        n = 0
        while fragment in anchors:
            n += 1
            fragment = f"{base}-{n}"
        anchors.add(fragment)
    return anchors


def check_anchor(target, fragment, source):
    if not target.is_file():
        raise SystemExit(f"{source} 缺少 {target.relative_to(root)}")
    if fragment and fragment not in page_anchors(target):
        raise SystemExit(f"{source} 找不到 {target.name}#{fragment}")


def check_links(page):
    """Follow inline references from the published course, excluding private scratch files."""
    linked = set()
    in_code = False
    text = page.read_text(encoding="utf-8")
    if re.search(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", text):
        raise SystemExit(f"{page.relative_to(root)} 含有控制字符")
    for number, line in enumerate(text.splitlines(), 1):
        if line.startswith("```"):
            in_code = not in_code
        for path in re.findall(r"\b(?:python3?|bash|sh) +(?:(?:\.\./|reading-library/)*knowledge-base/)?"
                               r"((?:examples|tools)/[\w./-]+\.(?:py|sh))\b", line):
            target = (kb / path).resolve()
            if not target.is_relative_to(kb) or not target.is_file():
                raise SystemExit(f"{page.name}:{number} 命令指向缺失的库内程序 {path}")
        # Code can contain e.g. C++ lambda expressions with the sequence ](.
        # Keep checking command paths above, but only interpret links in prose.
        if in_code:
            continue
        for href in re.findall(r"\]\(([^)]+)\)", line):
            url = urlsplit(href)
            if url.scheme or url.netloc:
                continue
            target = (page.parent / unquote(url.path)).resolve() if url.path else page
            if not target.is_relative_to(root) or not target.is_file():
                raise SystemExit(f"{page.relative_to(root)}:{number} 找不到 {href}")
            check_anchor(target, unquote(url.fragment), f"{page.name}:{number}")
            if target.suffix == ".md":
                linked.add(target)
    return linked


beginner = kb / "零基础前四周学习路线.md"
lessons = {
    kb / unquote(path)
    for path in re.findall(r"\]\((topics/[^)#]+\.md)", beginner.read_text(encoding="utf-8"))
}
units = study.curriculum()
stages = study.full_route(units)
required = {f"{letter}{n}" for letter, count in (("W", 4), ("G", 3), ("B", 3), ("P", 6), ("R", 3))
            for n in range(1, count + 1)} | expected
if set(units) != required:
    raise SystemExit(f"路线能力编号不一致 {set(units) ^ required}")
overview = (kb / study.STAGES).read_text(encoding="utf-8")
stage_links = re.findall(r"^\|S[1-8] [^|\n]+\|([^|\n]+)\|", overview, re.M)
for code, target in re.findall(r"\[([WGBMPR]\d+) [^]]+\]\(([^)]+)\)", "\n".join(stage_links)):
    if target != posixpath.relpath(units[code].page, study.COURSE):
        raise SystemExit(f"阶段表 {code} 没有指向本课")
full = list(stages)
for i, marker in enumerate(headings):
    code = marker[1]
    next_code = full[full.index(code) + 1]
    target = units[next_code].page
    if next_code == "P1":
        href = "阶段学习路线与综合任务.md#第三层跨模块综合任务"
    elif target.startswith(study.MODULES):
        href = target.removeprefix(study.MODULES)
    else:
        href = posixpath.relpath(target, study.COURSE)
    section = route_text[marker.start():headings[i+1].start() if i+1 < len(headings) else None]
    links = re.findall(r"^\*\*沿完整路线继续\*\*\s*\[.+?\]\(([^)]+)\)", section, re.M)
    if links != [href]:
        raise SystemExit(f"核对 {code} 之后的推荐入口 {href}")
pages = {root / "README.md", kb / "README.md", *lessons,
         route.parent / "路线学习记录模板.md", route.parent / "验收与复测.md"}
for code, unit in units.items():
    path, _, anchor = unit.page.partition("#")
    page = kb / path
    pages.add(page)
    check_anchor(page, anchor, code)
for name in ("study_minutes", "week2", "week3", "week4", "G1", "G2", "G3", "math", "research"):
    pages.add(kb / "answers" / f"{name}.md")
review = route.parent / "模块完成度复核.md"
pages.add(review)
try:
    readings = reading_sources.module_readings(route_text)
except ValueError as error:
    raise SystemExit(str(error)) from None
for name, footer in reading_sources.reading_footers(readings, study.MODULES).items():
    lecture = kb / name
    if not lecture.is_file() or not lecture.read_text(encoding="utf-8").endswith(footer):
        raise SystemExit(f"{name} 需核对页面或用 knowledge-base/tools/update_reading_links.py 同步导航")
    pages.add(lecture)
review_text = review.read_text(encoding="utf-8")
all_readings = re.findall(r"^\d+\. \[.+?\]\(\.\./(topics/[^#)]+\.md)", route_text, re.M)
counts = f"{len(all_readings)} 个核心阅读入口通向 {len(set(map(unquote, all_readings)))} 篇不同讲义"
if counts not in review_text:
    raise SystemExit(f"更新模块复核统计，当前 {counts}")
review_rows = re.findall(r"^\|\[(M\d\d) ([^\n]+)$", review_text, re.M)
if sorted(code for code, _ in review_rows) != sorted(expected):
    raise SystemExit("模块复核表缺少或重复编号")
try:
    quizzes = quiz_bank.read_bank(units)
    drill_bank.index(modules)
except (OSError, ValueError) as error:
    raise SystemExit(f"请核对随堂自测与分步精练，{error}") from None
finals = route.parent / "结业演练.md"
index = finals.read_text(encoding="utf-8")
case_rows = re.findall(r"^\|\[(M\d\d) (.+)$", index, re.M)
if [code for code, _ in case_rows] != [code for code, _ in review_rows]:
    raise SystemExit("结业演练索引与复核表的阶段顺序不同")
guide_page = kb / drill_bank.GUIDE
check_anchor(guide_page, "", "精练索引")
guide_text = guide_page.read_text(encoding="utf-8")
for name, document in ((review.name, review_text), (finals.name, index), (guide_page.name, guide_text)):
    actual = {}
    stage = ""
    for line in document.splitlines():
        if line.startswith("## S"):
            stage = line[3:]
        if row_match := re.match(r"^\|\[(M\d\d) ", line):
            actual[row_match[1]] = stage
    wanted = {code: title for code, title in stages.items() if code.startswith("M")}
    if list(actual.items()) != list(wanted.items()):
        raise SystemExit(f"{name} 与完整学习路线的阶段或顺序不一致")
case_index = dict(case_rows)
for code, row in review_rows:
    task = route.parent / f"{code}.md"
    key = kb / "answers" / task.name
    if not task.is_file() or not key.is_file():
        raise SystemExit(f"{code} 缺少结业演练或参考解")
    question = task.read_text(encoding="utf-8")
    answer = key.read_text(encoding="utf-8")
    section = route_text.split(f"## {code} ", 1)[1].split("\n## ", 1)[0]
    if (not question.startswith(f"# {code} · ") or not answer.startswith(f"# {code} 参考解 · ")
            or f"](../answers/{task.name})" not in question
            or f"](30模块核心路线.md#{code.lower()})" not in question
            or f"](../知识体系补全/{task.name})" not in answer):
        raise SystemExit(f"{code} 演练、答案或返回链接不一致")
    for content, label, dest in (
        (question, "第 7 天复测 · ", f"../answers/{task.name}#day7"),
        (answer, "第 7 天复测详解 · ", f"../知识体系补全/{task.name}#day7"),
    ):
        prefix = '<a id="day7"></a>\n<details>\n<summary>' + label
        if (content.count(prefix) != 1 or f"]({dest})" not in content.split(prefix)[1]
                or not content.rstrip().endswith("</details>")):
            raise SystemExit(f"{code} 缺少折叠复测、详解或相互引用")
    rubric = answer.partition("## 自评\n")[2].partition('<a id="day7">')[0]
    if re.findall(r"^- \*\*(契约|实现|验证|迁移)\*\*.+$", rubric, re.M) != ["契约", "实现", "验证", "迁移"]:
        raise SystemExit(f"{code} 需按顺序写出四项可核对的自评标准")
    try:
        workbook = drill_bank.load(code)
    except (OSError, ValueError) as error:
        raise SystemExit(f"请核对分步精练，{error}") from None
    for group, item in workbook.groups.items():
        if group != "day30" and (not item.short or len(item.short) > 40
                                 or f"[{item.title}](精练/{code}.md#{group})" not in guide_text):
            raise SystemExit(f"{code} {group} 精练索引或短答格式不匹配")
    if f"](精练/{code}.md#day30)" not in question:
        raise SystemExit(f"{code} 结业案例缺少第 30 天复测")
    for source in (section, row, case_index[code], question):
        if f"](精练/{code}.md)" not in source:
            raise SystemExit(f"{code} 缺少精练入口")
    for source in (section, row, case_index[code]):
        if f"]({task.name})" not in source or f"](随堂自测.md#{code.lower()})" not in source:
            raise SystemExit(f"{code} 缺少本模块三题自测或结业演练入口")
    title = question.splitlines()[0].removeprefix(f"# {code} · ")
    if f"[{title}]({task.name})" not in case_index[code] or f" · {title}]({task.name})" not in section:
        raise SystemExit(f"{code} 结业演练索引与题面标题不同")
pages.update([finals, kb / quiz_bank.PAGE, guide_page])
for code in required:
    path, part = study.month_page(code).split("#")
    check_anchor(kb / path, part, code)
    if code.startswith("M"):
        if path != drill_bank.page(code) or part != "day30":
            raise SystemExit(f"{code} 复测位置不符")
        continue
    sheet = "foundation-month" if code[0] in "WGB" else "project-month"
    solutions = kb / "answers" / (sheet + ".md")
    check_anchor(solutions, part, code)
    question = (kb / path).read_text(encoding="utf-8").partition(f'<a id="{part}"></a>')[2].split("<a id=", 1)[0]
    answer = solutions.read_text(encoding="utf-8").partition(f'<a id="{part}"></a>')[2].split("<a id=", 1)[0]
    if (f"## {code} · " not in question or f"](../answers/{sheet}.md#{part})" not in question
            or not answer.strip().startswith(f"<details>\n<summary>{code} · ")
            or not answer.strip().endswith("</details>") or f"](../{path}#{part})" not in answer):
        raise SystemExit(f"核对 {code} 第 30 天的题目与解答")
    pages.update([kb / path, solutions])

coverage = {"同题": [], "分项": []}
for code, row in review_rows:
    grading = row.partition("**待核**　")[2].rstrip("|")
    section = route_text.split(f"## {code} ", 1)[1].split("\n## ", 1)[0]
    if f"**材料待补/待核**　{grading}\n" not in section:
        raise SystemExit(f"{code} 路线和复核表的材料边界不同")
    label = re.search(r"<br>\*\*(同题|分项)\*\*\|", row)
    if not label or "**待核**" not in row:
        raise SystemExit(f"复核表 {code} 缺少项目范围或待核说明")
    coverage[label[1]].append(code)
    group = "M01-M15" if code <= "M15" else "M16-M30"
    for project, labs in study.PROJECT_LABS.items():
        if code in labs and f"({study.lab_page(project, labs[code])}#{code.lower()})" not in row:
            raise SystemExit(f"复核表 {code} 缺少 {project} 入口")
    if (not row.startswith(f"{units[code].title}](30模块核心路线.md#{code.lower()})")
            or f"]({group}.md#{code.lower()})" not in row):
        raise SystemExit(f"复核表 {code} 的模块或补练入口不符")
for label, codes in coverage.items():
    if f"**{label} {len(codes)} 个**" not in review_text:
        raise SystemExit(f"请核对复核表中的{label}模块数量")
if "、".join(sorted(coverage["同题"])) not in review_text:
    raise SystemExit("请核对复核表开头的同题模块清单")
for group, first in (("M01-M15", 1), ("M16-M30", 16)):
    codes = [f"M{n:02}" for n in range(first, first + 15)]
    for folder in (route.parent, kb / "answers"):
        page = folder / f"{group}.md"
        pages.add(page)
        if re.findall(r"^## (M[0-9]{2})$", page.read_text(encoding="utf-8"), re.M) != codes:
            raise SystemExit(f"{page.relative_to(root)} 的补练编号缺失、重复或乱序")
    exercises = (route.parent / f"{group}.md").read_text(encoding="utf-8")
    solutions = (kb / "answers" / f"{group}.md").read_text(encoding="utf-8")
    for code in codes:
        fragment = f"{group}.md#{code.lower()}"
        route_part = route_text.split(f"## {code} ", 1)[1].split("\n## ", 1)[0]
        drill = exercises.split(f"## {code}\n", 1)[1].split("\n## ", 1)[0]
        answer = solutions.split(f"## {code}\n", 1)[1].split("\n## ", 1)[0]
        if f"({fragment})" not in route_part or f"(../answers/{fragment})" not in drill:
            raise SystemExit(f"{code} 缺少本模块补练或答案入口")
        if f"(../知识体系补全/{fragment})" not in answer:
            raise SystemExit(f"{code} 缺少答案返回题面的入口")
        _, marker, tasks = drill.partition("**独立验收**")
        if not marker or re.findall(r"^(\d+)\. ", tasks, re.M) != ["1", "2", "3"]:
            raise SystemExit(f"{code} 补练验收步骤缺失或顺序错误")
try:
    reading_sources.enrich(rows, kb, route_text)
except (OSError, ValueError) as exc:
    raise SystemExit(f"书目使用指南校验失败，{exc}") from None
guide = (kb / reading_sources.GUIDE).read_text(encoding="utf-8")
listed = {}
for section, content in re.findall(r"^## (M\d\d) (.*?)(?=^## |\Z)", guide, re.M | re.S):
    for key, title, path in re.findall(r"^- \[#(\d+)　(.+?)\]\(\.\./([^)]+)\)$", content, re.M):
        if key in listed:
            raise SystemExit(f"小课目录中编号 #{key} 重复")
        listed[key] = (section, title, unquote(path))
wanted = {r["id"]: (r["module"], r["lesson"], r["path"]) for r in rows}
if listed != wanted:
    raise SystemExit("小课目录编号、模块、标题或路径不一致 " +
                     str([k for k in set(listed) | set(wanted) if listed.get(k) != wanted.get(k)]))
if len({row["question"] for row in rows}) != len(rows):
    raise SystemExit("小课独立练习重复，请检查题目")
if len(set(row["lesson"] for row in rows)) != len(rows):
    raise SystemExit("小课标题重复，请区分每节的任务")
for row in rows:
    page = kb / row["path"]
    pages.add(page)
    body = page.read_text(encoding="utf-8")
    example, _, exercise = body.partition("**自己试**")
    question, marker, solution = exercise.partition("<details>\n<summary>核对思路</summary>\n\n")
    answer, end, rest = solution.partition("</details>")
    fragment = row["module"].lower()
    if (not marker or not end or not question.strip() or not answer.strip() or
            not example.split("\n\n", 2)[-1].strip() or not re.search(r"M(?:01-M15|16-M30)\.md#" + fragment + r"\)", rest)
            or f"30模块核心路线.md#{fragment})" not in example or f"书目使用指南.md#{fragment})" not in example):
        raise SystemExit(f"小课 #{row['id']} 缺少讲解、独立练习、参考解或模块导航")
book_topics = {path for row in rows for path in row["own_topics"]}
for path in book_topics:
    if not (kb / path).is_file() or not (kb / path).resolve().is_relative_to(kb / "topics"):
        raise SystemExit(f"书目主题链接无效 {path}")
if len(book_topics) != 60 or sum(bool(row["own_topics"]) for row in rows) != 238:
    raise SystemExit("书目直达主题统计已改变，请核对使用指南")
books = {row["id"]: row for row in rows}
pairs = {(int(row["id"]), int(peer)) for row in rows for peer, label in row["related"].items()
         if label == "同名" and int(row["id"]) < int(peer)}
if pairs != {(67,78), (140,291), (218,249), (225,255), (226,257), (228,234), (237,254), (246,258)}:
    raise SystemExit(f"核对同名书目 {pairs}")
for row in rows:
    sources = [row["id"], *(key for key, label in row["related"].items() if label == "同名")]
    linked = {path for key in sources for path in books[key]["own_topics"]}
    if linked != {t["path"] for t in row["topics"]} or any(
        t["path"] not in books[t["source"]]["own_topics"] or t["source"] not in sources
        for t in row["topics"]
    ):
        raise SystemExit(f"同名主题来源不符 #{row['id']}")
pages.update({route.parent / "交叉实验.md", kb / "answers" / "cross.md",
              kb / reading_sources.GUIDE, route.parent / "复现实验.md", kb / "answers" / "cache-study.md"})
covered = set()
for project, labs in study.PROJECT_LABS.items():
    covered.update(labs)
    if project in ("P1", "P2"):
        prerequisites = {code for code in study.order(units, project) if code.startswith("M")}
        if prerequisites != labs.keys():
            raise SystemExit(f"{project} 先修与实验编号不一致 {prerequisites ^ labs.keys()}")
    for suffix in {"", *labs.values()}:
        page = route.parent / study.lab_page(project, suffix)
        if not page.is_file():
            raise SystemExit(f"缺少 {page.relative_to(root)}")
        pages.add(page)
        tool = kb / "tools" / f"check_{page.stem.lower().replace('-', '_')}.py"
        if not tool.is_file():
            raise SystemExit(f"{project} 缺少自测工具 {tool.name}")
    if project in ("P1", "P2"):
        pages.add(kb / "answers" / f"{project}.md")
    project_text = (route.parent / f"{project}.md").read_text(encoding="utf-8")
    for code, lab in labs.items():
        filename = study.lab_page(project, lab)
        href = f"({filename}#{code.lower()})"
        section = route_text.split("## " + code + " ", 1)[1].split("\n## ", 1)[0]
        if href not in section or (lab and href not in project_text):
            raise SystemExit(f"{code} 缺少 {project} 实验入口 {href}")
        solution = {("P6", "M12"): "P6-rl.md", ("P6", "M29"): "P6-book.md"}.get((project, code), filename)
        answer = f"(../answers/{solution}#{code.lower()})"
        if answer not in (route.parent / filename).read_text(encoding="utf-8"):
            raise SystemExit(f"{code} 缺少 {project} 答案入口 {answer}")
        pages.add(kb / "answers" / solution)
        check_anchor(route.parent / filename, code.lower(), project)
        check_anchor(kb / "answers" / solution, code.lower(), project)
if covered != expected:
    raise SystemExit(f"项目专项练习编号不一致 {covered ^ expected}")
# A working link to a different edition is still a citation error.
for topic in (kb / "topics").glob("*/*.md"):
    for number, href in re.findall(r"\[#(\d+)\]\(([^)]+)\)", topic.read_text(encoding="utf-8")):
        destination = urlsplit(href)
        if (number not in books or destination.scheme or destination.netloc
                or (topic.parent / unquote(destination.path)).resolve() != (kb / books[number]["path"]).resolve()):
            raise SystemExit(f"{topic.name} 书目 #{number} 指向了其他条目")
        check_anchor(kb / books[number]["path"], unquote(destination.fragment), topic.name)

pending = set(pages)
while pending:
    page = pending.pop()
    if not page.is_file():
        raise SystemExit(f"缺少 {page.relative_to(root)}")
    new = check_links(page) - pages
    pending.update(new)
    pages.update(new)


def transfer_sections(page, prefix, numbers):
    """Check anchors separately from headings so a duplicate cannot hide in a dict."""
    if page not in pages:
        raise SystemExit(f"{page.relative_to(kb)} 无读者入口")
    text = page.read_text(encoding="utf-8")
    anchors = re.findall(r'<a\s+id="([^"]+)"', text)
    sections = re.findall(r'^<a id="' + prefix + r'(\d+)"></a>\n## (\d+) · ([^\n]+)\n\n'
                          r'(.+?)(?=^<a id=|\Z)', text, re.M | re.S)
    if (anchors != [prefix + n for n in numbers] or
            [(anchor, n) for anchor, n, _, _ in sections] != [(n, n) for n in numbers] or
            len(re.findall(r"^## ", text, re.M)) != len(numbers)):
        raise SystemExit(f"{page.relative_to(kb)} 题号、顺序或锚点与目录不符")
    return {n: (title, body) for _, n, title, body in sections}


def check_proofs(lectures):
    proofs = []
    for letter in "ABC":
        page = kb / f"复证-{letter}.md"
        check_anchor(page, "", "讲义复证")
        check_links(page)
        text = page.read_text(encoding="utf-8")
        sections = re.findall(r"^### (\d+) · [^\n]+\n\n(.*?)(?=^#{2,3} |\Z)", text, re.M | re.S)
        if not sections or len(sections) != len(re.findall(r"^【", text, re.M)):
            raise SystemExit(f"{page.name} 缺少复证编号或状态")
        for n, body in sections:
            label, _, reasoning = body.partition("\n")
            links = re.findall(r"\]\((topics/[^)]+)\)", label)
            if (not re.fullmatch(r"【(完整复证|仅核关键步骤|待核验)】[^【】]*", label)
                    or list(map(unquote, links)) != [lectures.get(n)] or not reasoning.strip()):
                raise SystemExit(f"{page.name} 第 {n} 项缺少有效状态、对应讲义或推导")
            proofs.append(n)
    if proofs != list(lectures):
        raise SystemExit("复证编号与首轮讲义不符，请检查遗漏、重复或乱序")
    return len(proofs)


def check_transfer_answer(n, answer, prompts):
    # The live prompt can be clarified later. Retain the original beside the blind response.
    visible, _, rest = answer.partition("<details>")
    folded, _, tail = rest.partition("</details>")
    fields = re.compile(r"^\*\*([^*\n]+)\*\*[ \t　]+(\S.*)$", re.M)
    notes, archive = fields.findall(visible), fields.findall(folded)
    if (answer.count("<details>") != 1 or answer.count("</details>") != 1
            or not re.match(r"\s*<summary>[^<]+</summary>", folded)
            or len(notes) != 2 or notes[0][0] != "参考思路"
            or notes[1][0] not in {"核对依据", "题意澄清", "补充条件", "订正首答"}
            or [label for label, _ in archive] != ["原题", "首次作答"]
            or "[重做本题]" not in tail or fields.search(tail)):
        raise SystemExit(f"迁移题 {n} 缺少独立参考解、核对依据、折叠原题与首答或返回入口")
    for label, value in notes + archive[1:]:
        if value in prompts:
            raise SystemExit(f"迁移题 {n} 的{label}泄露在题面中")


def check_transfer():
    """Use the original lecture register, independent of both new collections."""
    register = (root / "讲义初答-4acaf30.md").read_text(encoding="utf-8").partition("## 另行补答")[0]
    items = re.findall(r"^\|\[(\d+)\]\(knowledge-base/(topics/[^)]+\.md)\)", register, re.M)
    # 187 is a compatibility redirect, not an independent lecture.
    lectures = {n: unquote(path) for n, path in items}
    if ([n for n, _ in items] != [str(n) for n in range(1, 213) if n != 187] or
            len(set(lectures.values())) != len(items)):
        raise SystemExit("首轮初答中讲义编号或路径缺失、重复或乱序")
    proof_count = check_proofs(lectures)
    folder = kb / "迁移题"
    solutions = kb / "answers" / folder.name
    index = folder / "README.md"
    tree = reader.build_tree()
    if index not in pages or index.relative_to(kb).as_posix() not in {e["path"] for e in tree["entries"]}:
        raise SystemExit("课程或本机阅读器缺少迁移题目录入口")
    groups = re.findall(r"^\|(\d+)–(\d+)\|\[[^]]+\]\((\d\d\.md)\)\|(\d+)\|$",
                        index.read_text(encoding="utf-8"), re.M)
    for directory in (folder, solutions):
        if [name for _, _, name, _ in groups] != sorted(p.name for p in directory.glob("[0-9]*.md")):
            raise SystemExit(f"{directory.relative_to(kb)} 的题组与目录不一致")
    prompts = "\n".join(p.read_text(encoding="utf-8") for p in folder.glob("*.md"))
    if re.search(r"<details\b|\*\*(参考思路|首次作答|原题|核对依据|题意澄清|补充条件|订正首答)\*\*", prompts):
        raise SystemExit("迁移题题面混入解答或首次作答")
    entries = []
    for first, last, name, count in groups:
        numbers = [n for n in lectures if int(first) <= int(n) <= int(last)]
        if not numbers or (numbers[0], numbers[-1], len(numbers)) != (first, last, int(count)):
            raise SystemExit(f"迁移题 {name} 的目录范围或题数有误")
        questions = transfer_sections(folder / name, "q", numbers)
        answers = transfer_sections(solutions / name, "a", numbers)
        for i, n in enumerate(numbers):
            topic = lectures[n]
            title, question = questions[n]
            heading, answer = answers[n]
            next_link = [f"../../迁移题/{name}#q{numbers[i+1]}"] if i+1 < len(numbers) else []
            if (title != Path(topic).stem.removeprefix("未下载教材学习单-") or heading != title
                    or not question.partition("\n")[0].strip()
                    or re.findall(r"\[核对本题\]\(([^)]+)\)", question) != [f"../answers/迁移题/{name}#a{n}"]
                    or re.findall(r"\[重做本题\]\(([^)]+)\)", answer) != [f"../../迁移题/{name}#q{n}"]
                    or re.findall(r"\[下一题\]\(([^)]+)\)", answer) != next_link):
                raise SystemExit(f"迁移题 {n} 的标题、题面或题解导航不符")
            for body, prefix in ((question, "../"), (answer, "../../")):
                if re.findall(r"\[回看讲义\]\(([^)]+)\)", unquote(body)) != [prefix + topic]:
                    raise SystemExit(f"迁移题 {n} 回看讲义指向错误")
            check_transfer_answer(n, answer, prompts)
            entries.append((topic, {"path": f"迁移题/{name}", "fragment": f"q{n}"}))
    if ([topic for topic, _ in entries] != list(lectures.values()) or
            list(reader.transfer_questions()) != entries or tree["transfer"] != dict(entries)):
        raise SystemExit("本机阅读器迁移题与讲义未一一对应")
    print(f"已核对 {proof_count} 条讲义复证及 {len(entries)} 道迁移题的题解、首答与阅读入口")


def check_series():
    """Follow the case sequence from paper to project, including shared readings."""
    directory = route.parent / "实例课"
    chapters = reading_sources.module_readings(route_text)
    count = advanced = 0
    index = (directory / "README.md").read_text(encoding="utf-8")
    if re.findall(r"^## (S\d+ · .+)$", index, re.M) != list(dict.fromkeys(stages.values())):
        raise SystemExit("实例课阶段标题与完整路线不一致")
    intro = reader.intro_series(stages["W1"])["units"]
    links = re.findall(r"\[(\d{2}) ([^\]]+)\]\(\.\./启蒙\.md#u\1\)", index)
    if ([unit["number"] for unit in intro] != [f"{i:02}" for i in range(1, 11)] or
            sorted(links) != [(unit["number"], unit["title"]) for unit in intro]):
        raise SystemExit("实例课第 1 阶段与启蒙十单元的编号、标题或链接不一致")
    listing = re.findall(r"\]\((M\d\d)/README\.md\)", index)
    if listing != [code for code in stages if code in chapters]:
        raise SystemExit("实例课索引和八阶段顺序不一致")
    for code, module in chapters.items():
        folder = directory / code
        items = sorted(folder.glob("[0-9][0-9].md"))
        if len(items) < 6 or (folder / "README.md") not in pages:
            raise SystemExit(f"{code} 实例课缺课或没有入口")
        for i, lesson in enumerate(items, 1):
            position = f"{code} 第 {i} 讲"
            if lesson.stem != f"{i:02}" or lesson not in pages:
                raise SystemExit(position + " 缺少讲义")
            text = lesson.read_text(encoding="utf-8")
            next_file = f"{i+1:02}.md" if i < len(items) else "项目.md"
            if (f"]({next_file})" not in text or f"第 {i} 讲，共 {len(items)} 讲" not in text or
                    "## 换数据试试" not in text or "## 独立练习" not in text):
                raise SystemExit(position + " 导航或练习不全")
            for title in ("核对预测", "核对两组结果", "核对独立练习"):
                if text.count(f"<summary>{title}</summary>") != 1:
                    raise SystemExit(position + " 缺少 " + title)
            choices = re.findall(r"^- ([ABC])\. .+", text.split("**动手预测**　")[-1].split("<details>")[0], re.M)
            hints = re.findall(r"^选 ([ABC]) 时想一想　.+", text, re.M)
            answer = re.findall(r"^正确答案是 ([ABC])。.+", text, re.M)
            if choices != list("ABC") or len(answer) != 1 or sorted(hints + answer) != choices:
                raise SystemExit(position + " 预测题、正确答案与重试提示不匹配")
            count += 1
        project = folder / "项目.md"
        solution = kb / "answers" / "实例课" / f"{code}.md"
        if (project not in pages or solution not in pages or f"](../../../answers/实例课/{code}.md)"
                not in project.read_text(encoding="utf-8")):
            raise SystemExit(f"{code} 项目或独立参考实现不可达")
        if not re.search(r"^\x60{3}(?:python|c|cpp|rust|bash)$", solution.read_text(encoding="utf-8"), re.M):
            raise SystemExit(f"{code} 未找到可运行的独立参考实现")
        prompts = re.findall(r"^## 项目答辩　(.+)$", project.read_text(encoding="utf-8"), re.M)
        responses = re.findall(r"^## 答辩参考　(.+)$", solution.read_text(encoding="utf-8"), re.M)
        if len(prompts) != 1 or prompts != responses:
            raise SystemExit(f"{code} 答辩题和参考不对应")
        more = folder / "进阶.md"
        if more not in pages:
            raise SystemExit(f"{code} 缺少进阶实例")
        text = more.read_text(encoding="utf-8")
        linked = [unquote(path) for path in re.findall(r"\]\(\.\./\.\./\.\./(topics/[^)]+)\)", text)]
        if (linked != [entry["path"] for entry in module["items"]] or
                text.count("<summary>展开推演</summary>") != len(linked) or
                any(f'id="case{n}"' not in text for n in range(1, len(linked) + 1))):
            raise SystemExit(f"{code} 进阶实例与对应讲义顺序不符")
        advanced += len(linked)
    print(f"已核对 {count} 讲实例课、{count*2} 条错选提示、{len(chapters)} 个独立项目和 {advanced} 道进阶实例")


def check_workshops():
    folder = (kb / reader.WORKSHOP_INDEX).parent
    answers = kb / "answers" / "工程实战"
    entries = list(reader.workshop_lessons())
    codes = [entry["code"] for entry in entries]
    if not codes or len(codes) != len(set(codes)) or expected.intersection(codes):
        raise SystemExit("工程实战目录为空，编号重复或与原课程冲突")
    terms = (folder.parent / "实战术语速查.md").read_text(encoding="utf-8")
    glossary = re.findall(r"^\*\*\[([A-Z]\d{2}) [^\]]+\]\(工程实战/\1\.md\)\*\*　\*[^\n]+\*<br>\n\S.+", terms, re.M)
    if glossary != codes:
        raise SystemExit("中英术语应按实战目录逐讲对应，附有英文、例子和链接")
    for code, series in reader.build_tree()["series"].items():
        recommended = series["recommended"]
        related = {row["code"] for row in entries if code in row["modules"]}
        if not recommended or len(recommended) != len(set(recommended)) or not set(recommended) <= related:
            raise SystemExit(f"{code} 推荐实战缺失、重复或与所属课程不符")
    for base in (folder, answers):
        actual = {path.stem for path in base.glob("*.md") if path.name != "README.md"}
        if set(codes) != actual:
            raise SystemExit(f"{base} 题目或答案与目录不一致 {sorted(actual ^ set(codes))}")
    for entry in entries:
        code = entry["code"]
        if not entry["group"].startswith(code[0] + " · ") or not set(entry["modules"]) <= expected:
            raise SystemExit(f"实战 {code} 所属主题或关联课程有误")
        lesson, key = kb / entry["path"], answers / f"{code}.md"
        source = lesson.read_text(encoding="utf-8")
        if source.splitlines()[0] != "# " + entry["title"] or lesson not in pages or key not in pages:
            raise SystemExit(f"实战 {code} 标题有误或题答不可达")
        if "独立练习" not in source or "通过标准" not in source:
            raise SystemExit(f"实战 {code} 缺少独立练习或通过标准")
        starters = re.findall(rf"<summary>练习文件 · {code}\.py</summary>(.*?)</details>", source, re.S)
        if len(starters) != 1 or "def _self_test():" not in starters[0]:
            raise SystemExit(f"实战 {code} 缺少可下载的练习文件或自测")
        traces = re.findall(r"<summary>分步推演 · [^\n]+</summary>(.*?)</details>", source, re.S)
        if len(traces) != 1:
            raise SystemExit(f"实战 {code} 应有一段分步推演")
        steps = [line for line in traces[0].splitlines() if line.startswith("|")]
        if (len(steps) < 4 or steps[0] != "|操作|先判断|核对结果|为什么|" or
                any(line.count("|") != 5 for line in steps)):
            raise SystemExit(f"实战 {code} 推演表应为四列，含操作、判断、结果及解释")
        if (f"](../../answers/工程实战/{code}.md)" not in source or
                f"](../../知识体系补全/工程实战/{code}.md)" not in key.read_text(encoding="utf-8")):
            raise SystemExit(f"实战 {code} 题答需要相互链接")
    print(f"已核对 {len(entries)} 讲工程实战、所属课程和独立答案")


check_series()
check_workshops()
check_transfer()
print(f"已核对 {len(rows)} 节小课及原始编号、{len(modules)} 个模块及补练、"
      f"{len(quizzes)} 组结业演练与复测、{sum(map(len, quizzes.values()))} 道自测、"
      f"{len(modules) * 4} 组精练（{len(modules) * 8} 道题）、"
      f"{len(units)} 项路线依赖及第 30 天复测和 {len(pages)} 页链接")
