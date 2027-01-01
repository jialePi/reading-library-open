"""Build a standalone reader from the public checkout, never a local web root."""
import argparse
import hashlib
import json
from pathlib import Path
import posixpath
import re
import sys
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import reader
import reader_assets
import reader_offline
import study
import quiz_bank


def encode(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()


def samples(docs):
    """Keep the local reader's per-lesson preview allowlist."""
    links, files = {}, {}
    for source, text in sorted(docs.items()):
        for href in re.findall(r"\]\(([^)\n]+)\)", text):
            target = urlsplit(href)
            if target.scheme or target.netloc or target.path.startswith("/"):
                continue
            key = posixpath.normpath(posixpath.join(posixpath.dirname(source), unquote(target.path)))
            if Path(key).suffix not in reader.SAMPLE_TYPES:
                continue
            body = reader.read_sample(source, key)
            if body is not None:
                files[key] = body
                links.setdefault(source, []).append(key)
    return {"links": links, "files": files}


def home():
    html = (reader.WEB / "index.html").read_text(encoding="utf-8")
    # The local tutor is optional and must not be exposed to a hosted page.
    html = re.sub(r'<dialog id="tutor".*?</dialog>', "", html, flags=re.S)
    html = html.replace('<script src="/tutor.js"></script>', "")
    html = html.replace(reader_assets.CDN, "/vendor/")
    html = re.sub(r'((?:href|src)=")/', r"\1./", html)
    html = html.replace('<meta charset="utf-8">', """<meta charset="utf-8">
<meta name="referrer" content="same-origin">
<meta http-equiv="Content-Security-Policy" content="default-src 'self'; connect-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; object-src 'none'; base-uri 'none'; form-action 'none'">
<script src="./course-data.js"></script>
<script src="./published.js"></script>""")
    html = html.replace('<html lang="zh-CN"', '<html data-published lang="zh-CN"')
    html = html.replace("安装与运行指南", "本机版指南")
    html = html.replace("终端成绩、外部资料和变式生成需要联网。",
                        "终端成绩、按题号生成变式、隔离沙箱和本机助教仅在本机版提供。")
    html = html.replace('<button type="button" id="app-install"',
                        '<p>进度仅存于此浏览器。换设备时请在「进度与备份」下载加密副本。'
                        '在 iPhone 或 iPad 上，用 Safari 分享菜单添加到主屏幕。</p>'
                        '<p><a href="./notices.txt">开源许可与第三方声明</a></p>'
                        '<button type="button" id="app-install"')
    if reader_assets.CDN in html or 'src="./tutor.js"' in html or 'id="tutor"' in html:
        raise ValueError("Unexpected online dependencies")
    return html.encode()


def build(output):
    # Never merge a new artifact into a directory containing arbitrary files.
    output.mkdir(parents=True, exist_ok=False)
    vendor = reader_assets.load(ROOT / ".reader-cache")
    if not vendor:
        raise ValueError("Run python reader.py --prepare-offline before building")
    files = {"index.html": home()}
    for key in reader.STATIC:
        if key not in ("/app.webmanifest", "/tutor.js"):
            files[key[1:]] = (reader.WEB / key[1:]).read_bytes()
    files["published.js"] = (reader.WEB / "published.js").read_bytes()
    files["notices.txt"] = b"\n\n".join((ROOT / file).read_bytes() for file in ("LICENSE", "THIRD_PARTY_NOTICES.md"))
    for path, (content, _) in vendor.items():
        if not path.endswith((".ttf", ".woff")):
            files[path[1:]] = content
    for path, file in reader.EXAMPLE_PAGES.items():
        files[path[1:] + ".html"] = (reader.KB / "examples" / file).read_bytes()
    manifest = json.loads((reader.WEB / "app.webmanifest").read_bytes())
    # The manifest id is resolved against the origin, unlike scope and start_url.
    manifest.update(id="/reading-library-open/", scope="./", start_url="./")
    for icon in manifest["icons"]:
        icon["src"] = "." + icon["src"]
        files[icon["src"][2:]] = reader_offline.app_icon(int(icon["sizes"].split("x")[0]))
    files["app.webmanifest"] = encode(manifest)

    tree = reader.build_tree()
    tree["book_search"] = False
    pack = reader_offline.course_pack(tree, reader.course_file)
    docs = pack.pop("docs")
    folders = reader.project_folders()
    projects = sorted(key for key in docs if key == reader.PROJECT_INDEX or
                      (key.count("/") == 2 and key.split("/")[1] in folders))
    files["data/library.json"] = encode({"docs": docs, "sections": pack.pop("sections"), "projects": projects})
    files["data/routes.json"] = encode(pack)
    files["data/samples.json"] = encode(samples(docs))
    files["data/tree.json"] = encode(tree)
    files["data/catalog.json"] = encode(study.lesson_catalog())
    files["data/quiz.json"] = encode(quiz_bank.read_bank(study.curriculum()))

    # Include the worker itself, but keep the live version outside its cache.
    core = ["./" if key == "index.html" else "./" + key for key in sorted(files)]
    assets = {url: hashlib.sha256(files[key]).hexdigest() for url, key in zip(core, sorted(files))}
    manifest = b"const ASSETS = " + encode(assets) + b";\n"
    release = hashlib.sha256(manifest + reader_offline.worker_source(ROOT, "", core, hosted=True)).hexdigest()[:24]
    files["sw.js"] = manifest + reader_offline.worker_source(ROOT, release, core, hosted=True)
    files["release.json"] = encode({"reader": "reading-library", "release": release, "assets": assets})
    for key, content in files.items():
        if not re.fullmatch(r"[\w@./-]+", key) or ".." in key.split("/") or key.startswith("/"):
            raise ValueError("Invalid public path")
        target = output / key
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content)
    print(f"Reader {release[:12]} | {len(docs)} lessons | {len(files)} files | {sum(map(len, files.values()))} bytes")
    return release


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="new, empty destination")
    build(parser.parse_args().output)
