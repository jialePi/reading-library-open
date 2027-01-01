"""Loopback smoke test. Use a temporary student record, never read personal progress."""
from http.server import ThreadingHTTPServer
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from threading import Thread
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import urlopen

from project_checks import KB, need

sys.path.insert(0, str(KB.parent))
import reader
import reader_assets
import study


def check_search_scope(folder):
    """Count filesystem work without imposing a machine-specific benchmark."""
    root = folder / "library"
    answers = root / "answers"
    answers.mkdir(parents=True)
    other = root / "unrelated.md"
    outside = answers / "redirect.md"
    for page in (other, outside, answers / "kept.md"):
        page.write_text("# 测试资料\n独立样例", encoding="utf-8")

    resolved = []
    resolve = Path.resolve

    def track(path, *args, **kwargs):
        resolved.append(path)
        # Model a link outside the library even on hosts without symlink privileges.
        return folder / "external.md" if path == outside else resolve(path, *args, **kwargs)

    with patch.object(reader, "KB", root), patch.object(reader, "project_folders", return_value={}), \
            patch.object(Path, "resolve", track):
        hits = reader.search_notes("独立样例", scope="answers")
    need([hit["path"] for hit in hits] == ["answers/kept.md"], "答案检索不得跨出知识库")
    need(other not in resolved and resolved.count(root) == 1, "只解析检索范围内的候选文件，根目录每次查询只解析一次")


def check_typesetting(url, folder):
    def read(path):
        with urlopen(url + path, timeout=10) as response:
            return response.read().decode("utf-8")

    page = read("/")
    need('id="switches"' in read("/lights"), "M05 点灯实验")
    need('id="leak"' in read("/attention"), "M11 注意力实验")
    demo = read("/four-weeks")
    need(all(f'id="w{i}"' in demo for i in range(1, 5)), "前四周交互推演")
    for name, (version, _) in reader_assets.PACKAGES.items():
        for path in reader_assets.SCRIPTS[name]:
            need(f"{reader_assets.CDN}{name}@{version}/{path}" in page, "在线与离线排版版本不同")
    need("const variants" in read("/variants.js"), "变式静态文件")
    need("const drills" in read("/drills.js") and ".drill-panel" in read("/drills.css"), "分步精练静态文件")
    need("const quiz" in read("/quiz.js") and ".quiz" in read("/quiz.css"), "随堂自测静态文件")
    need("courseFormula" in read("/reader.js") and ".prose" in read("/reader.css"), "阅读器静态文件")
    need("function renderMap" in read("/academy.js") and ".hero" in read("/academy.css")
         and "<svg" in read("/workstation.svg"), "课程地图和首页静态文件")
    need("function experiment" in read("/cases.js") and ".case-card" in read("/cases.css")
         and "const caseModels" in read("/case-models.js"), "实例课静态文件")
    cache = folder / "cache"
    need(not reader_assets.load(cache) and not cache.exists(), "普通启动不应创建缓存")
    cache.mkdir()
    for name, (version, _) in reader_assets.PACKAGES.items():
        (cache / f"{name}-{version}.tgz").write_bytes(b"partial")
    try:
        reader_assets.load(cache)
    except ValueError:
        pass
    else:
        raise ValueError("未拒绝不完整的排版组件")
    original = reader.Handler.vendor
    try:
        reader.Handler.vendor = {"/vendor/test": (b"test", "text/plain")}
        offline = read("/")
        need(reader_assets.CDN not in offline and "/vendor/" in offline, "断网时不应再引用 CDN")
        need(read("/vendor/test") == "test", "未加载本地排版资源")
    finally:
        reader.Handler.vendor = original


def check(url):
    def get(endpoint, **params):
        with urlopen(url + "/api/" + endpoint + "?" + urlencode(params), timeout=10) as response:
            return json.load(response)

    home = get("doc", path="README.md")["markdown"]
    for i in range(1, 7):
        need(f"知识体系补全/P{i}.md" in home, f"首页缺少 P{i}")
    tree = get("tree")
    exercise_map = tree["transfer"]
    need(len(exercise_map) == 211 and
         {item["fragment"] for item in exercise_map.values()} ==
         {f"q{n}" for n in range(1, 213) if n != 187}, "独立迁移题与讲义未一一对应")
    need(tree["entries"][0]["path"] == "README.md", "首页顺序")
    beginners, labs = tree["beginners"], tree["labs"]
    need([lesson["path"] for lesson in beginners] ==
         [f"知识体系补全/编程第一步/{i:02}.md" for i in range(1, 7)], "入门六讲顺序")
    need(list(tree["modules"]) == [c for c in study.order(study.curriculum(), "all") if c.startswith("M")],
         "模块下拉菜单按先修排序")
    need(set(labs) == set(tree["modules"]) and
         all(lab["path"] == f"知识体系补全/起步实验/{code}.md" for code, lab in labs.items()),
         "每个模块须有独立的起步实验")
    for item in [*beginners, *labs.values()]:
        source = get("doc", path=item["path"])["markdown"]
        need(item["title"] and source.splitlines()[0] == "# " + item["title"] and item["goal"].strip(),
             f"课程标题或目标缺失 {item['path']}")
    need(list(tree["series"]) == list(tree["modules"]), "实例课与核心课程不对应")
    for code, series in tree["series"].items():
        need(len(series["lessons"]) >= 6 and series["project"]["path"].endswith("/项目.md")
             and series["solution"] == f"answers/实例课/{code}.md" and series["advanced"], code + " 实例课入口")
    filtered = get("search", q="M07", scope="cases")["hits"]
    need(len(filtered) >= 8 and all(hit["path"].startswith("知识体系补全/实例课/M07/")
                                  and "正确答案是" not in hit["snippet"] for hit in filtered), "实例检索隔离")
    first = get("search", q=beginners[0]["title"])["hits"][0]
    need(first["path"] == beginners[0]["path"] and "正确答案是" not in first["snippet"],
         "搜索入门第一讲或预测题答案隔离")
    need(set(tree["drills"]) == set(tree["modules"]) and
         all(list(items) == ["k1", "k2", "k3", "k4"] for items in tree["drills"].values()),
         "精练知识点不完整")
    need(tree["drills"]["M05"]["k2"]["short"] == "011111", "短答丢失前导零")
    variant = get("variant", module="M05", seed=17)
    need(set(variant) == {"group", "prompt", "hint", "answer", "explanation"}
         and variant == get("variant", module="M05", seed=17), "变式字段或复现")
    for module, seed in [("M05", ""), ("M05", "0"), ("M05", "10000"), ("M05", "1e3"), ("../M01", 1)]:
        need("error" in get("variant", module=module, seed=seed), "拒绝无效变式参数")
    bank = get("quiz")
    need(set(bank) == set(tree["modules"]) and all(len(items) == 3 for items in bank.values()),
         "按模块读取随堂自测")
    need({"知识体系补全/结业演练.md", "知识体系补全/随堂自测.md"} <=
         {entry["path"] for entry in tree["entries"]}, "演练与自测入口")
    results = get("search", q="M09")["hits"]
    need({h["locator"] for h in results[:3]} == {"模块", "结业演练", "随堂自测"}
         and results[3]["locator"] == "分步精练" and not any("核对第" in h["snippet"] or h["path"].startswith("answers/") for h in results),
         "模块、案例、自测的搜索顺序或答案隔离")
    need(get("search", scope="answers", q="M09")["hits"][0]["path"] == "answers/M09.md", "单独查询演练答案")
    query = "从输入到可验证的小程序"
    hits = get("search", scope="notes", q=query)["hits"]
    need(any(h["path"].endswith("/"+query+".md") for h in hits), "第一课搜索")
    catalog = get("catalog")
    need(len(catalog) == 330 and len({row["lesson"] for row in catalog}) == 330
         and all(row["question"] for row in catalog), "小课题目或独立练习")
    paths_by_module = [item["path"] for module in tree["modules"].values() for item in module["items"]]
    need(len(tree["modules"]) == 30 and len(paths_by_module) == 179
         and len(set(paths_by_module)) == 175, "阅读顺序或共享讲义")
    for query, suffix, anchor in (("m07", "30模块核心路线.md", "m07"), ("P2", "P2.md", ""),
                                  ("R1", "研究训练.md", "r1"), ("B2", "数学桥接.md", "b2")):
        hit = get("search", q=query)["hits"][0]
        need(hit["path"].endswith(suffix) and hit.get("fragment") == anchor, "搜索定位 " + query)
    lesson = get("search", q="#8")["hits"]
    need(len(lesson) == 1 and lesson[0]["path"] == next(r["path"] for r in catalog if r["id"] == "8")
         and "昨天的 59" not in lesson[0]["snippet"], "按课号直达练习")
    need(not any(h["path"].startswith("answers/") for h in hits), "默认搜索应避开答案")
    workshops = {entry["code"]: entry["path"] for entry in tree["workshops"]}
    related = get("search", scope="workshops", q="M16")["hits"]
    need([item["path"] for item in related] ==
         [row["path"] for row in tree["workshops"] if "M16" in row["modules"]][:30], "按课程号检索实战")
    for code in ("A01", "D01", "E01", "Z01"):
        result = get("search", scope="workshops", q=code.lower())["hits"]
        need(result[0]["path"] == workshops[code] and
             all(h["path"].startswith("知识体系补全/工程实战/") for h in result), "实战检索 " + code)
        need(get("search", scope="answers", q=code)["hits"][0]["path"] ==
             f"answers/工程实战/{code}.md", "实战答案检索 " + code)
    need(get("search", scope="answers", q="十二次借阅")["hits"][0]["path"].startswith("answers/"),
         "答案搜索")
    source = "topics/Python 与数据科学/从输入到可验证的小程序.md"
    example = "examples/study_minutes.py"
    sample = get("example", source=source, path=example)
    need(sample["text"] == (KB / example).read_bytes().decode(), "课内示例预览")
    for src, target in [("README.md", example), (source, "../study.py"), (source, "tools/../" + example),
                        (source, "examples/p1/replay.html"), ("../README.md", example)]:
        try:
            get("example", source=src, path=target)
        except HTTPError as error:
            need(error.code == 404, "无效示例应返回 404")
        else:
            raise ValueError("预览范围应限于当前讲义链接的示例文本")
    paths = {r["path"] for r in catalog} | {t["path"] for r in catalog for t in r["topics"]}
    for path in sorted(paths):
        doc = get("doc", path=path)
        need(doc["path"] == path and doc["markdown"].strip(), f"空笔记 {path}")
    session = get("plan", target="all")
    need(len(session["rows"]) == 49 and session["rows"][0]["passed"] == 1, "路线记录")
    need(session["headings"].get("W1", "").startswith("S1") and
         session["rows"][8]["id"] == "M05", "完整路线须与阶段表一致")
    need("DEMO_PRIVATE" not in json.dumps(session) and all(
        set(row) == {"id","title","page","action","status","passed","due","review"} for row in session["rows"]
    ), "路线仅展示状态摘要")
    for target in ["P6", "R1", "R2", "R3"]:
        for choice in study.alternatives(target):
            plan = get("plan", target=target, via=choice)
            codes = [r["id"] for r in plan["rows"]]
            need(choice in codes and codes[-1] == target, "路线分支")
    need("error" in get("plan", target="P5", via="M29"), "不相关分支")
    print(f"PASS 阅读器首页、入门六讲、30 个起步实验、检索、{len(paths)} 个小课及主题入口、示例预览、路线分支与证据隔离")


def main():
    original = study.LOG
    with TemporaryDirectory() as tmp:
        check_search_scope(Path(tmp))
    with TemporaryDirectory() as tmp, ThreadingHTTPServer(("127.0.0.1", 0), reader.Handler) as server:
        path = Path(tmp) / "example.jsonl"
        record = json.dumps(dict(id="W1", score="2222", critical=False, answer=False,
                                 day="2025-01-01", evidence="DEMO_PRIVATE")) + "\n"
        path.write_text(record, encoding="utf-8")
        study.LOG = path
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            url = f"http://127.0.0.1:{server.server_port}"
            check_typesetting(url, Path(tmp))
            check(url)
            need(path.read_text(encoding="utf-8") == record, "不得更改自评")
        finally:
            server.shutdown()
            thread.join()
            study.LOG = original


if __name__ == "__main__":
    main()
