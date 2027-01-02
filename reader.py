#!/usr/bin/env python3
"""Lightweight local web reader for LearnAtlas."""
import argparse
import csv
from dataclasses import asdict
import html
import http.server
import json
import pathlib
import posixpath
import re
import sqlite3
import urllib.parse

import quiz_bank
import reader_assets
import reader_offline
import reading_sources
import study
import drill_bank
import variants

ROOT = pathlib.Path(__file__).resolve().parent
KB = ROOT / "knowledge-base"
DB_PATH = KB / "index" / "sources.sqlite"

WEB = ROOT / "web"
STYLES = ("reader", "quiz", "drills", "academy", "cases", "workshops", "learn", "judge", "progress", "review", "knowledge", "insights", "tutor", "practice-path", "algorithms", "systems", "recommendations", "lesson-lab", "interval-drill")
SCRIPTS = (*[name for name in STYLES if name != "learn"], "coach", "review-mistakes", "case-models", "workshop-models", "variants", "judge-worker", "course-data", "pwa", "algorithm-models", "algorithm-figures")
STATIC = {f"/{name}.css": "text/css" for name in STYLES}
STATIC.update({f"/{name}.js": "text/javascript" for name in SCRIPTS})
STATIC.update({"/hot100.js": "text/javascript", "/roadmap.js": "text/javascript", "/roadmap.css": "text/css"})
STATIC["/theme.css"] = "text/css"
STATIC["/atlas.css"] = "text/css"
STATIC["/atlas.js"] = "text/javascript"
STATIC["/places.js"] = "text/javascript"
STATIC["/road-comparison.js"] = "text/javascript"
STATIC.update({"/app.webmanifest": "application/manifest+json", "/workstation.svg": "image/svg+xml"})
STATIC.update({"/comparison.js": "text/javascript", "/comparison.css": "text/css"})


def lesson_cards(folder):
    """Use the same title and learning goal as the GitHub edition."""
    for path in sorted((KB / "知识体系补全" / folder).glob("*.md")):
        lines = path.read_text(encoding="utf-8").splitlines()
        yield path.stem, {"path": path.relative_to(KB).as_posix(),
                          "title": lines[0].removeprefix("# "), "goal": lines[2]}


def intro_series(stage):
    """Keep the W1 lessons separate from the M courses and their project totals."""
    path = "知识体系补全/启蒙.md"
    text = (KB / path).read_text(encoding="utf-8")
    headings = re.findall(r'^<a id="u(\d{2})"></a>\s+## \1 (.+)$', text, re.M)
    return {"stage": stage, "path": path,
            "units": [{"number": number, "title": title} for number, title in headings]}


def case_series(code, stage):
    """The worked lessons, the brief and the separately stored solution."""
    folder = f"实例课/{code}"
    cards = dict(lesson_cards(folder))
    lessons = [lesson for key, lesson in cards.items() if key.isdigit()]
    project = cards["项目"]
    project.pop("goal")  # The project starts with a link back to its module.
    index = (KB / cards["README"]["path"]).read_text(encoding="utf-8")
    recommended = re.findall(r"\]\(\.\./\.\./工程实战/([A-Z]\d{2})\.md\)", index)
    return {"stage": stage, "lessons": lessons, "project": project, "solution": f"answers/实例课/{code}.md",
            "advanced": cards.get("进阶", {}).get("path"), "recommended": recommended}


def transfer_questions():
    """Associate a lecture with its independent exercise, without loading answers."""
    for path in sorted((KB / "迁移题").glob("[0-9][0-9].md")):
        text = path.read_text(encoding="utf-8")
        links = r'\[核对本题\]\(\.\./answers/迁移题/\d\d\.md#a(\d+)\).*?\[回看讲义\]\(\.\./(topics/[^)]+)\)'
        for number, topic in re.findall(links, text):
            yield urllib.parse.unquote(topic), {"path": path.relative_to(KB).as_posix(),
                                                "fragment": "q" + number}


WORKSHOP_INDEX = "知识体系补全/工程实战/README.md"
PROJECT_INDEX = "知识体系补全/项目源码课.md"


def project_folders():
    """Register only courses linked by the project directory, in reading order."""
    page = course_file(PROJECT_INDEX, {".md"})
    folders = {}
    if page:
        link = r"(?<!!)\[([^\]\n]+)\]\((?:\./)?([^/()\n]+)/README\.md\)"
        for title, name in re.findall(link, page.read_text(encoding="utf-8")):
            folder = urllib.parse.unquote(name)
            if "/" not in folder and course_file(f"知识体系补全/{folder}/README.md", {".md"}):
                folders.setdefault(folder, title)
    return folders


def source_courses():
    """Index chapter headings without including answer text or changing module counts."""
    for folder, title in project_folders().items():
        directory = KB / "知识体系补全" / folder
        lessons = []
        for file in sorted(directory.glob("[0-9][0-9].md")):
            path = file.relative_to(KB).as_posix()
            if course_file(path, {".md"}):
                with file.open(encoding="utf-8") as doc:
                    lessons.append({"title": doc.readline().removeprefix("# ").strip(), "path": path})
        yield {"title": title, "path": f"知识体系补全/{folder}/README.md", "lessons": lessons}


def workshop_lessons():
    """The Markdown catalog is also the reader's offline module-to-lesson index."""
    group = description = ""
    for line in (KB / WORKSHOP_INDEX).read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            group = line[3:]
            description = ""
        elif group and not description and line.strip() and not line.startswith("|"):
            description = line
        match = re.fullmatch(r"\|\[([A-Z]\d{2}) ([^]]+)\]\(\1\.md\)\|([^|]+)\|([^|]+)\|", line)
        if match:
            number, title, focus, modules = match.groups()
            yield {"code": number, "title": title, "focus": focus, "group": group, "description": description,
                   "path": posixpath.join(posixpath.dirname(WORKSHOP_INDEX), number + ".md"),
                   "modules": modules.split("、")}


def build_tree():
    entries = []
    for name in [
        "README.md",
        "课程地图.md",
        "AI开发路线.md",
        "知识体系补全/实例课/README.md",
        WORKSHOP_INDEX,
        PROJECT_INDEX,
        "知识体系补全/实战选课指南.md",
        "知识体系补全/故障复盘.md",
        "知识体系补全/实战术语速查.md",
        "知识体系补全/实战自测入门.md",
        "知识体系补全/跨设备阅读时长.md",
        "迁移题/README.md",
        "课程实验.md",
        "方法谈.md",
        "第零课.md",
        "跨学科研读.md", "研读书目索引.md", "逐章研读.md",
        "零基础前四周学习路线.md",
        "知识体系补全/验收与复测.md",
        "知识体系补全/30模块核心路线.md",
        "COMP9024.md",
        quiz_bank.PAGE,
        drill_bank.GUIDE,
        "知识体系补全/结业演练.md",
        "知识体系补全/模块完成度复核.md",
        "知识体系补全/M01-M15.md",
        "知识体系补全/M16-M30.md",
        "知识体系补全/数学桥接.md",
        "知识体系补全/梯度与图搜索.md",
        "知识体系补全/十二次借阅.md",
        "知识体系补全/按问题补读.md",
        "知识体系补全/进度同步.md",
        "项目交付.md",
        "知识体系补全/智能体试学.md",
        "知识体系补全/项目交接.md",
        *(f"知识体系补全/P{i}.md" for i in range(1, 7)),
        "知识体系补全/研究训练.md",
        "知识体系补全/复现实验.md",
        reading_sources.GUIDE.as_posix(),
        "知识体系补全/阶段学习路线与综合任务.md",
        "知识体系补全/领域框架.md",
        "知识体系补全/覆盖缺口清单.md",
        "全库主题导航.md",
    ]:
        p = KB / name
        if p.is_file():
            title = {"书目使用指南": "330 节自学小课", "README": "今天学什么", "M01-M15": "M01–M15 · 独立补练",
                     "M16-M30": "M16–M30 · 独立补练", "30模块核心路线": "30 模块核心路线"}.get(p.stem, p.stem)
            if name == "知识体系补全/实例课/README.md":
                title = "编程启蒙与 30 门实例课"
            if name == WORKSHOP_INDEX:
                title = "工程实战"
            if name == PROJECT_INDEX:
                title = "项目源码课"
            if name == "迁移题/README.md":
                title = "211 道独立迁移题"
            if re.fullmatch("P[1-6]", title):
                title = p.read_text(encoding="utf-8").splitlines()[0].removeprefix("# ")
            entries.append({"title": title, "path": name})

    domains = {}
    topics_dir = KB / "topics"
    if topics_dir.is_dir():
        for d in sorted(topics_dir.iterdir(), key=lambda x: x.name):
            if not d.is_dir():
                continue
            files = []
            for f in sorted(d.glob("*.md"), key=lambda x: x.name):
                files.append({"title": f.stem.removeprefix("未下载教材学习单-"), "path": f.relative_to(KB).as_posix()})
            if files:
                domains[d.name] = files
    modules = reading_sources.module_readings((KB / study.MODULES).read_text(encoding="utf-8"))
    units = study.curriculum()
    order = study.full_route(units)
    modules = {code: modules[code] for code in order if code in modules}
    labs = dict(lesson_cards("起步实验"))
    try:
        drills = drill_bank.index(modules)
    except (ValueError, OSError):
        # A malformed exercise must not prevent reading the rest of a local checkout.
        drills = {}
    return {"beginners": list(dict(lesson_cards("编程第一步")).values()),
            "source_courses": list(source_courses()),
            "intro": intro_series(order["W1"]),
            "transfer": dict(transfer_questions()), "workshops": list(workshop_lessons()),
            "series": {code: case_series(code, order[code]) for code in modules
                       if (KB / "知识体系补全" / "实例课" / code / "项目.md").is_file()},
            "labs": {code: labs[code] for code in modules if code in labs},
            "requires": {code: units[code].needs for code in order},
            "drills": drills, "entries": entries, "domains": domains, "modules": modules, "route": study.MODULES,
            "guide": reading_sources.GUIDE.as_posix(), "book_search": DB_PATH.is_file()}


def search_notes(query, limit=30, scope="notes"):
    """Prefer titles and module codes. Keep solutions out of lesson excerpts."""
    q = query.strip().casefold()
    if not q:
        return []
    hits = []
    projects = project_folders()
    number = re.fullmatch(r"#(\d+)", q)
    module = re.fullmatch(r"m(\d{2})", q)
    if scope == "workshops" and module:
        return [dict(title=html.escape(item["title"]), path=item["path"],
                     locator="工程实战 · " + item["code"], source=html.escape(item["group"]),
                     snippet=html.escape(item["focus"]))
                for item in workshop_lessons() if q.upper() in item["modules"]][:limit]
    unit = study.curriculum().get(q.upper()) if scope == "notes" and re.fullmatch(r"[wbgrp]\d", q) else None
    if unit:
        route, _, fragment = unit.page.partition("#")
        if q.startswith("p"):
            route, fragment = f"知识体系补全/{q.upper()}.md", ""
        hits.append((-1, route, dict(title=html.escape(q.upper() + " · " + unit.title),
                                     path=route, fragment=fragment, locator="课程", source="学习路线",
                                     snippet="先修　" + html.escape(unit.needs or "可直接开始"))))
    root = KB.resolve()
    for path in KB.rglob("*.md"):
        rel = path.relative_to(KB).as_posix()
        if unit and route == rel:
            continue
        domain = rel.split("/")[0]
        if re.fullmatch(r"(实例复核|复证)-[ABC]\.md", rel):
            continue  # Repository audit reports link outside the reader and contain solutions.
        kind = {"topics": "讲义", "books": "小课", "answers": "答案"}.get(domain, "学习路线")
        is_case = rel.startswith("知识体系补全/实例课/")
        is_workshop = rel.startswith("知识体系补全/工程实战/")
        project = None
        if domain in ("知识体系补全", "answers") and rel.count("/") == 2:
            project = projects.get(path.parent.name)
        if scope == "projects" and not project and rel != PROJECT_INDEX:
            continue
        if scope == "workshops" and not is_workshop:
            continue
        if scope == "cases" and not is_case:
            continue
        if (scope not in ("notes", "cases", "workshops", "projects") and domain != scope) or (domain == "answers" and scope != "answers"):
            continue
        if not path.resolve().is_relative_to(root):
            continue
        text = path.read_text(encoding="utf-8")
        title = text.partition("\n")[0].removeprefix("# ").strip() or path.stem
        title = title.replace("未下载教材学习单：", "")
        own_id = re.search(r"^小课 #(\d+)　·　\[(M\d\d) ", text, re.M)
        if number and (not own_id or number[1] != own_id[1]):
            continue
        if own_id:
            kind = f"小课 #{own_id[1]} · {own_id[2]}"
        if project or rel == PROJECT_INDEX:
            kind = "源码课答案" if domain == "answers" else "项目源码课"
        elif is_case:
            kind = ("独立项目" if path.stem == "项目" else "实例课")
            if path.parent.name != "实例课":
                kind += " · " + path.parent.name
        elif is_workshop or rel.startswith("answers/工程实战/"):
            section = "实战答案" if domain == "answers" else "工程实战"
            kind = section if path.stem == "README" else f"{section} · {html.escape(path.stem)}"
        elif rel.startswith(("知识体系补全/系统推演/", "answers/系统推演/")):
            kind = "推演答案" if domain == "answers" else "系统推演"
        elif rel.startswith(("知识体系补全/算法推演/", "answers/算法推演/")):
            kind = "推演答案" if domain == "answers" else "算法推演"
        elif rel.startswith("知识体系补全/编程第一步/"):
            kind = "编程第一步"
        elif rel.startswith("知识体系补全/起步实验/"):
            kind = "起步实验 · " + path.stem
        elif rel.startswith(drill_bank.FOLDER + "/"):
            kind = "分步精练"
        elif domain == "知识体系补全" and re.fullmatch(r"M\d\d", path.stem):
            kind = "结业演练"
        if module and rel == quiz_bank.PAGE:
            prompt = re.search(rf"^## {q.upper()} (.+)\n\n### 1 · .+\n\n(.+)$", text, re.M)
            if prompt:
                hits.append((0, rel, dict(title=html.escape(q.upper() + " · " + prompt[1]), path=rel,
                                          fragment=q, locator="随堂自测", source="三道单选",
                                          snippet=html.escape(html.unescape(prompt[2])))))
            continue
        if module and rel == study.MODULES:
            heading = re.search(rf"^## ({q.upper()} .+)\n\n\*\*先想一想\*\*　(.+)", text, re.M)
            if heading:
                hits.append((-1, rel, dict(title=html.escape(heading[1]), path=rel, fragment=q,
                                            locator="模块", source="阅读顺序与验收", snippet=html.escape(heading[2]))))
                continue
        # Split the footer off before searching so neighbours do not count as matches.
        content = text.partition(reading_sources.FOOTER)[0].partition('<a id="来源与边界">')[0]
        if domain == "books":
            content = content.partition("<details>")[0]
        content = re.sub(r"\[([^\]\n]+)\]\([^)]+\)", r"\1", content)
        content = re.sub(r"<details>.*?</details>", "", content, flags=re.S)
        content = re.sub(r"<[^>\n]+>", "", content)
        simplified = " ".join(content.replace("**", "").replace("`", "").split())
        pos = simplified.casefold().find(q)
        own_case = bool(is_case and module and path.parent.name.casefold() == q)
        if pos < 0 and q not in path.stem.casefold() and not own_case:
            continue
        score = (0 if q in (title.casefold(), path.stem.casefold()) or number else
                 2 if q in title.casefold() or module and own_id and q == own_id[2].lower() else
                 3 if q in path.stem.casefold() else 4 if domain == "topics" else
                 5 if domain == "books" else 6)
        begin = max(pos - 45, 0)
        snippet = simplified[begin:begin+155]
        escaped = "".join(("<mark>" + html.escape(word) + "</mark>") if i % 2 else html.escape(word)
                          for i, word in enumerate(re.split(f"({re.escape(query)})", snippet, flags=re.I)))
        if module and rel.startswith((drill_bank.FOLDER + "/", "answers/drills/")) and path.stem.lower() == q:
            score = 1  # Keep the original exam and its key first.
        if module and kind.startswith("起步实验") and path.stem.lower() == q:
            score = 1.5  # After the module's drill, before general reading matches.
        if own_case:
            score = 1.6 if path.stem == "README" else 1.7
        if scope == "answers" and rel.startswith("answers/实例课/") and module:
            score = 1.5  # Preserve the original assessment solution as the first result.
        source = project or (path.parent.name if domain == "topics" else ("独立练习" if own_id else "课程库"))
        hits.append((score, rel, dict(title=html.escape(title), path=rel, locator=kind,
                                      source=html.escape(source), snippet=escaped)))
    return [hit for _, _, hit in sorted(hits)[:limit]]


def search_sqlite(query: str, limit: int = 20):
    if not DB_PATH.is_file():
        return []
    db = sqlite3.connect(DB_PATH)
    rows = db.execute(
        """
        SELECT a.title, c.locator, a.path, snippet(chunks, 2, '[[', ']]', '…', 32)
        FROM chunks c
        JOIN artifacts a ON a.id = c.artifact_id
        WHERE chunks MATCH ?
        ORDER BY bm25(chunks)
        LIMIT ?
        """,
        (query, limit),
    ).fetchall()
    hits = []
    for title, locator, path, snip in rows:
        safe = html.escape(snip).replace("[[", "<mark>").replace("]]", "</mark>")
        hits.append({"title": html.escape(title), "locator": html.escape(str(locator)),
                     "source": html.escape(path), "snippet": safe})
    return hits


SAMPLE_TYPES = {".py", ".json", ".tsv", ".h", ".c", ".hpp", ".cpp", ".rs", ".toml", ".sh"}


def course_file(rel, suffixes):
    """Only accept canonical paths inside the course, without symlink aliases."""
    if not rel or rel.startswith("/") or "\\" in rel or "\0" in rel or posixpath.normpath(rel) != rel:
        return None
    path = KB / rel
    if path.suffix in suffixes and path.resolve() == path and path.is_relative_to(KB) and path.is_file():
        return path
    return None


def read_sample(source, path):
    """Show only text files explicitly linked from this lesson. Never run them."""
    if not path.startswith(("examples/", "tools/")):
        return None
    doc = course_file(source, {".md"})
    target = course_file(path, SAMPLE_TYPES)
    if not doc or not target or target.stat().st_size > 256 * 1024:
        return None
    for link in re.findall(r"\]\(([^)\n]+)\)", doc.read_text(encoding="utf-8")):
        url = urllib.parse.urlsplit(link)
        if url.scheme or url.netloc or url.path.startswith("/"):
            continue
        local = posixpath.join(posixpath.dirname(source), urllib.parse.unquote(url.path))
        if posixpath.normpath(local) == path:
            return target.read_bytes().decode("utf-8")
    return None


EXAMPLE_PAGES = {
    "/four-weeks": "four_weeks.html", "/p1-replay": "p1/replay.html",
    "/field-notes": "field_notes.html", "/step-labs": "step_labs.html",
    "/lights": "lights.html", "/attention": "attention_lab.html",
}


class Handler(http.server.BaseHTTPRequestHandler):
    vendor = {}

    def worker_manifest(self):
        return reader_offline.worker_manifest(ROOT, KB, STATIC, self.vendor, reader_assets.CDN)

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        ip = re.fullmatch(r"127\.0\.0\.1(:[0-9]{1,5})?", self.headers.get("Host", ""))
        if ip and (parsed.path == "/" or parsed.path in EXAMPLE_PAGES):
            # Only change the host. Browsers inherit the fragment from the original URL.
            self.send_response(302)
            self.send_header("Location", "http://localhost" + (ip[1] or "") + self.path)
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        if ip and parsed.path == "/sw.js":
            # Retire the old IP-only cache handler without reloading active drafts.
            self.send_bytes(b'self.oninstall = e => e.waitUntil(self.skipWaiting());\n'
                            b'self.onactivate = e => e.waitUntil(self.registration.unregister());',
                            "text/javascript; charset=utf-8")
            return
        if parsed.path == "/":
            page = (WEB / "index.html").read_text(encoding="utf-8")
            if self.vendor:
                page = page.replace(reader_assets.CDN, "/vendor/")
            self.send_bytes(page.encode("utf-8"), "text/html; charset=utf-8")
        elif parsed.path == "/api/reader-status":
            release, _ = self.worker_manifest()
            self.send_json({"reader": "reading-library", "release": release})
        elif parsed.path == "/sw.js":
            self.send_bytes(reader_offline.worker_source(ROOT, *self.worker_manifest()),
                            "text/javascript; charset=utf-8")
        elif parsed.path in ("/icon-192.png", "/icon-512.png"):
            self.send_bytes(reader_offline.app_icon(int(parsed.path[6:9])), "image/png")
        elif parsed.path == "/offline-pack":
            self.send_json(reader_offline.course_pack(build_tree(), course_file))
        elif parsed.path in STATIC:
            asset = WEB / parsed.path[1:]
            if not asset.is_file():
                return self.send_error(404)
            self.send_bytes(asset.read_bytes(), STATIC[parsed.path] + "; charset=utf-8")
        elif parsed.path in self.vendor:
            self.send_bytes(*self.vendor[parsed.path])
        elif parsed.path in EXAMPLE_PAGES:
            page = KB / "examples" / EXAMPLE_PAGES[parsed.path]
            self.send_bytes(page.read_bytes(), "text/html; charset=utf-8")
        elif parsed.path == "/api/tree":
            self.send_json(build_tree())
        elif parsed.path == "/api/variant":
            qs = urllib.parse.parse_qs(parsed.query)
            code, seed = qs.get("module", [""])[0], qs.get("seed", [""])[0]
            try:
                if not re.fullmatch(r"[1-9][0-9]{0,3}", seed):
                    raise ValueError()
                task = variants.generate(code, int(seed))
                self.send_json(asdict(task))
            except ValueError:
                self.send_json({"error": "请用 M01–M30 和 1 至 9999 的整数题号。"})
        elif parsed.path == "/api/quiz":
            try:
                bank = quiz_bank.read_bank(study.curriculum())
            except (OSError, ValueError):
                return self.send_json({"error": "无法读取随堂自测。请运行 python3 verify_library.py 检查课程。"})
            self.send_json(bank)
        elif parsed.path == "/api/plan":
            qs = urllib.parse.parse_qs(parsed.query)
            target = qs.get("target", ["G1"])[0]
            via = qs.get("via", [None])[0]
            try:
                units = study.curriculum()
                if target != "all" and target not in units:
                    return self.send_json({"error": "未知学习目标"})
                # Never return personal evidence, free text, or raw attempts.
                result = study.plan(units, target, study.read_log(study.LOG, units), study.date.today(), via)
                result["choices"] = study.alternatives(target)
                result["targets"] = {"all": "全部课程", **{k: units[k].title for k in study.order(units, "all")}}
                self.send_json(result)
            except (ValueError, OSError):
                self.send_json({"error": "无法读取学习路线。请在终端运行 python3 study.py 查看原因。"})
        elif parsed.path in ("/api/doc", "/api/example"):
            qs = urllib.parse.parse_qs(parsed.query)
            rel = qs.get("path", [""])[0]
            try:
                if parsed.path == "/api/example":
                    text = read_sample(qs.get("source", [""])[0], rel)
                    if text is not None:
                        return self.send_json({"path": rel, "text": text})
                else:
                    target = course_file(rel, {".md"})
                    if target:
                        return self.send_json({"path": rel, "markdown": target.read_text(encoding="utf-8")})
            except (OSError, ValueError, RuntimeError):
                pass
            self.send_error(404)
        elif parsed.path == "/api/search":
            qs = urllib.parse.parse_qs(parsed.query)
            q = qs.get("q", [""])[0].strip()
            scope = qs.get("scope", ["notes"])[0]
            if scope in ("notes", "topics", "books_short", "answers", "cases", "workshops", "projects"):
                if scope == "books_short":
                    scope = "books"
                return self.send_json({"hits": search_notes(q, scope=scope) if q else []})
            if scope != "books":
                return self.send_json({"hits": [], "error": "未知检索范围"})
            if not DB_PATH.is_file():
                return self.send_json({"hits": [], "unavailable": True})
            try:
                hits = search_sqlite(q) if q else []
            except sqlite3.OperationalError:
                hits = search_sqlite('"' + q.replace('"', '""') + '"')
            self.send_json({"hits": hits})
        elif parsed.path == "/api/catalog":
            try:
                rows = study.lesson_catalog()
            except (OSError, ValueError, KeyError, csv.Error):
                return self.send_json({"error": "无法生成小课目录，请运行 python3 verify_library.py 检查课程。"})
            self.send_json(rows)
        else:
            self.send_error(404)

    def send_json(self, obj):
        self.send_bytes(json.dumps(obj, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")

    def send_bytes(self, data: bytes, ctype: str):
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store" if self.path.startswith("/api/") else "no-cache")
        if self.path == "/judge-worker.js":
            self.send_header("Content-Security-Policy", "default-src 'none'; script-src 'none'; connect-src 'none'")
        self.end_headers()
        try:
            self.wfile.write(data)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass

    def log_message(self, format, *args):
        pass


def main():
    parser = argparse.ArgumentParser(description="Start local LearnAtlas web reader")
    parser.add_argument("--bind", default="127.0.0.1", help="监听地址，容器内使用 0.0.0.0")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--prepare-offline", action="store_true", help="下载并校验本地排版组件后退出")
    args = parser.parse_args()
    cache = ROOT / ".reader-cache"
    try:
        Handler.vendor = reader_assets.load(cache, install=args.prepare_offline)
    except (OSError, ValueError) as error:
        parser.error(f"排版组件不可用。请检查网络或重跑 --prepare-offline。{error}")
    if args.prepare_offline:
        print("排版组件已校验。现在可以断网运行 python3 reader.py")
        return
    server = http.server.ThreadingHTTPServer((args.bind, args.port), Handler)
    print("排版组件使用本地缓存" if Handler.vendor else "排版组件通过 CDN 加载。断网前可运行 python3 reader.py --prepare-offline")
    host = "localhost" if args.bind in ("127.0.0.1", "0.0.0.0") else args.bind
    print(f"LearnAtlas reader running at http://{host}:{server.server_port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()
