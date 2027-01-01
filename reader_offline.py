"""Public, linked course material for the local reader. Never include personal logs."""
from functools import lru_cache
import hashlib
import json
import posixpath
import re
import struct
import urllib.parse
import unicodedata
import zlib

import study


@lru_cache(maxsize=2)
def app_icon(size):
    """Draw the three-book mark as a standalone install icon using the standard library."""
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))

    data = bytearray()
    for y in range(size):
        data.append(0)
        for x in range(size):
            # Same three spines as the navigation logo, inset for maskable icons.
            u, v = 32 * (x + .5) / size - 4, 32 * (y + .5) / size - 4
            upright = 3 <= v < 21 and (2 <= u < 6 or 8 <= u < 12)
            slanted = 3 <= v < 21 and 14 <= u - (v - 3) * 5 / 18 < 18
            data.extend((248, 248, 246) if upright or slanted else (34, 34, 37))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(data, 9)) + chunk(b"IEND", b""))


def search_sections(docs):
    """Collect navigation labels only. Inputs are the current package's linked pages."""
    index = []
    for path, source in sorted(docs.items()):
        if path.startswith("answers/") or re.search(r"(参考解|答案|题解|解析)(/|\.md$)", path):
            continue
        title, sections = "", []
        seen = set()
        folded, fence, solution = 0, "", 0
        for line in source.splitlines():
            line = line.strip()
            if fence:
                if line.startswith(fence):
                    fence = ""
                continue
            marker = re.match(r"^(`{3,}|~{3,})", line)
            if marker:
                fence = marker[1]
                continue
            if "<" in line:
                folded = max(0, folded + len(re.findall(r"<details\b", line, re.I))
                             - len(re.findall(r"</details\s*>", line, re.I)))
            if folded or not line.startswith("#"):
                continue
            head = re.fullmatch(r"(#{1,6})\s+(.+)", line)
            if not head:
                continue
            level = len(head[1])
            if solution and level > solution:
                continue
            solution = 0
            label = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", head[2])
            label = re.sub(r"<[^>]*>|[`*]", "", label).strip()
            if re.search(r"参考解|答案|题解|详解|解析|核对|作答|纠错提示", label):
                solution = level
                continue
            if not title and level == 1:
                title = label
                continue
            # Match web/reader.js indexHeadings. Repeated section names share one hit.
            slug = "".join(c for c in label.lower() if c in " _-" or
                           unicodedata.category(c)[0] in "LMN").replace(" ", "-")
            if slug and slug not in seen:
                sections.append([label, slug])
                seen.add(slug)
        if title:
            index.append([path, title, sections])
    return index


def course_pack(tree, course_file):
    """Follow public Markdown links and the lesson register, never a disk-wide glob."""
    units = study.curriculum()
    paths = {entry["path"] for entry in tree["entries"]}
    paths.update(item["path"] for group in tree["domains"].values() for item in group)
    paths.update(row["path"] for row in study.lesson_catalog())
    paths.update(tree["transfer"])
    paths.update(u.page.partition("#")[0] for u in units.values())
    docs = {}
    visited = set()
    while paths:
        path = paths.pop()
        if path in visited:
            continue
        visited.add(path)
        if "/" in path and not path.startswith(("topics/", "books/", "知识体系补全/", "answers/", "迁移题/")):
            continue
        if "/" not in path and path not in {e["path"] for e in tree["entries"]}:
            continue
        target = course_file(path, {".md"})
        if not target:
            continue
        doc = target.read_text(encoding="utf-8")
        docs[path] = doc
        for href in re.findall(r"\]\(([^)\n]+)\)", doc):
            link = urllib.parse.urlsplit(href)
            if link.scheme or link.netloc or not link.path.endswith(".md"):
                continue
            dest = posixpath.join(posixpath.dirname(path), urllib.parse.unquote(link.path))
            paths.add(posixpath.normpath(dest))
    # Build a neutral route from the curriculum, without opening .study or the full-text database.
    plan = study.plan(units, "all", [], study.date.today())
    plan.update(targets={"all": "全部课程", **{k: units[k].title for k in study.order(units, "all")}},
                choices=study.alternatives("all"), offline=True)
    routes = {code: study.order(units, code) for code in units}
    choices = {code: study.alternatives(code) for code in units if study.alternatives(code)}
    for code, branches in choices.items():
        for via in branches:
            routes[f"{code}/{via}"] = study.order(units, code, via=via)
    return {"docs": docs, "plan": plan, "routes": routes, "choices": choices,
            "sections": search_sections(docs)}


def worker_manifest(root, kb, static, vendor, cdn):
    """Use the same content fingerprint for the live status and the service worker."""
    web = root / "web"
    paths = ["/", *static, "/icon-192.png", "/icon-512.png", "/api/tree", "/api/catalog",
             "/api/quiz", "/offline-pack", "/field-notes", "/four-weeks", "/lights", "/attention",
             "/step-labs", "/p1-replay"]
    if vendor:
        paths.extend(path for path in vendor if not path.endswith((".woff", ".ttf")))
    else:
        index = (web / "index.html").read_text(encoding="utf-8")
        paths.extend(re.findall(r'(?:src|href)="(' + re.escape(cdn) + r'[^"]+)"', index))
    digest = hashlib.sha256(json.dumps(sorted(paths)).encode())
    files = [web / name[1:] for name in static] + [web / "index.html", web / "sw.js", root / "catalog.csv"]
    files += list(root.glob("*.py"))
    for folder in ("topics", "books", "知识体系补全", "迁移题", "answers"):
        files.extend((kb / folder).rglob("*.md"))
    files.extend(kb.glob("*.md"))
    files.extend((kb / "examples").rglob("*.html"))
    for file in sorted(files):
        if file.resolve() != file or not file.is_file():
            continue
        digest.update(file.relative_to(root).as_posix().encode())
        digest.update(file.read_bytes())
    return digest.hexdigest()[:24], paths


def worker_source(root, release, paths, *, hosted=False):
    code = (root / "web" / "sw.js").read_text(encoding="utf-8")
    return ("const RELEASE = " + json.dumps(release) + ";\n"
            "const HOSTED = " + json.dumps(hosted) + ";\n"
            "const CORE = " + json.dumps(paths) + ";\n" + code).encode()
