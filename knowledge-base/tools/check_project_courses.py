"""Check the course register and run trusted examples from the offline pack."""
from io import StringIO
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

from project_checks import KB, fails, need
import quant_matrix

sys.path.insert(0, str(KB.parent))
import reader
import reader_offline


# Independent counts catch a course or its last lesson silently disappearing from the reader.
COUNTS = {
    "量化研究": 14, "策略建模": 5, "阅读器工程": 5, "Rust任务管理": 5, "程序设计实验": 4,
    "规则推演": 5, "EcoPaw": 5, "行情快照": 3, "语言模型基础": 3, "智能体入门": 3,
    "工具协议": 3, "上下文压缩": 3, "求职数据": 3, "界面识别": 3, "光学传输": 3,
    "系统制品": 3, "工具兼容": 3, "角色制作": 3, "书目整理": 3, "建仓实习": 2,
}


# Keep these reading assignments usable after retiring local learning forks.
UPSTREAM = {
    "智能体入门": "microsoft/ai-agents-for-beginners",
    "工具协议": "microsoft/mcp-for-beginners",
    "语言模型基础": "stanford-cs336/lectures",
    "书目整理": "dhakalnirajan/Books-Collection",
}


LABS = {"量化研究": "observations", "策略建模": "series", "程序设计实验": "workshop", "规则推演": "rules"}
LOCAL_READING = {"阅读器工程", "建仓实习"}


def check_local_source(folder, number, page, text):
    if folder in LABS:
        sample = f"examples/project_labs/{LABS[folder]}_{number}.py"
        blocks = re.findall(r"^```python\n(.*?)^```$", text, re.M | re.S)
        # Markdown is read in text mode, but preview returns the original file bytes.
        preview = reader.read_sample(page, sample)
        need(len(blocks) == 1 and preview is not None and preview.replace("\r\n", "\n") == blocks[0],
             f"{page} 的随课程序、预览或讲义内容不一致")
    else:
        links = re.findall(r"https://github\.com/jialePi/reading-library-open/blob/main/([^\s)#]+)#L(\d+)-L(\d+)", text)
        need(links, f"{page} 缺少本库源码位置")
        for filename, start, end in links:
            target = (KB.parent / filename).resolve()
            need(target.is_relative_to(KB.parent) and target.is_file(), f"{page} 引用了不存在的文件")
            need(1 <= int(start) <= int(end) <= len(target.read_text(encoding="utf-8").splitlines()),
                 f"{page} 的 {filename} 行号越界")
    check_example(page, text)


def question_ids(text, section):
    body = text.split(f"## {section}\n", 1)[1].split("\n## ", 1)[0]
    return [int(n) for n in re.findall(r"^(?:### )?(\d+)\. ", body, re.M)]


def check_example(page, text):
    # Each checked Python block must have an explicit, reproducible transcript.
    blocks = re.findall(r"^```(\w+)\n(.*?)^```$", text, re.M | re.S)
    examples = [i for i, (language, _) in enumerate(blocks) if language == "python"]
    need(examples, f"{page} 缺少 Python 示例")
    for n, i in enumerate(examples, 1):
        label = f"{page} 示例 {n}"
        need(i + 1 < len(blocks) and blocks[i + 1][0] == "text", f"{label} 缺少预期输出")
        with TemporaryDirectory() as tmp:
            try:
                run = subprocess.run(
                    [sys.executable, "-I", "-X", "utf8", "-c", blocks[i][1]], cwd=tmp,
                    stdin=subprocess.DEVNULL, capture_output=True, encoding="utf-8", timeout=10,
                )
            except subprocess.TimeoutExpired:
                raise ValueError(f"{label} 运行超时") from None
        need(run.returncode == 0, f"{label} 运行失败\n{run.stderr}")
        need(run.stdout.splitlines() == blocks[i + 1][1].splitlines(),
             f"{label} 实际输出与讲义不符\n{run.stdout}")


def check_register():
    tree = reader.build_tree()
    index = "知识体系补全/项目源码课.md"
    entries = [entry["path"] for entry in tree["entries"]]
    need(entries[0] == "README.md" and entries.count(index) == 1, "首页或源码课总目录入口异常")
    need(len(tree["modules"]) == 30 and set(tree["modules"]) == set(tree["series"]), "原有模块与实例课不对应")
    courses = tree["source_courses"]
    expected = {f"知识体系补全/{name}/README.md" for name in COUNTS}
    paths = {c["path"] for c in courses}
    need(paths == expected and len(paths) == len(courses), f"源码课目录有重复或缺项 {paths ^ expected}")
    docs = reader_offline.course_pack(tree, reader.course_file)["docs"]
    need(docs.get(index), "离线包缺少总目录")
    totals = {"独立练习": 0, "面试题": 0}
    for course in courses:
        folder = course["path"].split("/")[1]
        need(course["title"] and docs.get(course["path"]), f"课程名或离线目录缺失 {folder}")
        project = re.escape(UPSTREAM[folder]) if folder in UPSTREAM else r"jialePi/[\w.-]+"
        pinned = re.search(r"https://github\.com/(" + project + r")/tree/([a-f0-9]{40})\)", docs[course["path"]])
        if folder not in LABS and folder not in LOCAL_READING:
            need(pinned, f"未指明研读版本 {folder}")
        ids = [f"{i:02}" for i in range(1, COUNTS[folder] + 1)]
        lessons = [f"知识体系补全/{folder}/{i}.md" for i in ids]
        need([row["path"] for row in course["lessons"]] == lessons, f"目录章节或次序有误 {folder}")
        for i, row in zip(ids, course["lessons"], strict=True):
            label = f"第 {i} " + ("天" if folder == "量化研究" else "章")
            page, key = row["path"], f"answers/{folder}/{i}.md"
            for path, prefix in ((page, label), (key, label + "参考解")):
                text = docs.get(path, "")
                need(text.startswith(f"# {prefix} · "), f"离线包缺页或编号有误 {path}")
                for section in ("独立练习", "面试题"):
                    need(f"## {section}" in text.splitlines(), f"{path} 缺少{section}")
            need(docs[page].splitlines()[0] == "# " + row["title"], f"章节标题不一致 {page}")
            need("## 通过标准" in docs[page].splitlines(), f"{page} 缺少通过标准")
            for section, minimum in (("独立练习", 2), ("面试题", 3)):
                numbers = question_ids(docs[page], section)
                need(len(numbers) >= minimum and numbers == list(range(1, len(numbers) + 1)),
                     f"{page} 的{section}不足或编号不连续")
                need(numbers == question_ids(docs[key], section), f"{key} 的{section}未逐题对应")
                totals[section] += len(numbers)
            need(f"](../../answers/{folder}/{i}.md)" in docs[page] and f"](../../{page})" in docs[key],
                 f"讲义和参考解无法双向跳转 {page}")
            if folder in LABS or folder in LOCAL_READING:
                check_local_source(folder, i, page, docs[page])
            elif pinned:
                repo, sha = pinned.groups()
                need(f"github.com/{repo}/blob/{sha}/" in docs[page], f"{page} 缺少本课固定版本的来源")
                if folder in UPSTREAM:
                    links = re.findall(r"https://github\.com/[^)\s]+/blob/[^)\s]+", docs[page])
                    prefix = f"https://github.com/{repo}/blob/{sha}/"
                    need(links and all(link.startswith(prefix) and re.search(r"#L\d+(?:-L\d+)?$", link)
                                       for link in links), f"{page} 上游提交或行号不一致")
                    check_example(page, docs[page])
            need(re.search(r"^```(python|rust)\n.+?\n```\s*```text\n.+?\n```", docs[page], re.M | re.S),
                 f"{page} 缺少课堂示例或预期输出")
    for label, count in (("练习", totals["独立练习"]), ("面试题", totals["面试题"])):
        need(f"{count} 道{label}" in docs[index], f"请更新总目录中的{label}数")


def check_search():
    page, key = "知识体系补全/量化研究/01.md", "answers/量化研究/01.md"
    # A shared prefix deliberately matches both the lesson and its solution.
    for scope in ("notes", "projects", "answers"):
        hits = reader.search_notes("第 01 天", scope=scope)
        paths = {hit["path"] for hit in hits}
        if scope == "answers":
            need(key in paths and all(p.startswith("answers/") for p in paths), "答案搜索范围错误")
        else:
            need(page in paths and not any(p.startswith("answers/") for p in paths), f"{scope} 讲义与答案未分开")
        if scope == "projects":
            need(all(hit["locator"] == "项目源码课" for hit in hits), "源码课检索分类错误")
    for scope, prefix in (("cases", "知识体系补全/实例课/"), ("workshops", "知识体系补全/工程实战/"),
                          ("topics", "topics/"), ("books", "books/")):
        hits = reader.search_notes("Python", scope=scope)
        need(hits and all(hit["path"].startswith(prefix) for hit in hits), f"{scope} 混入其他课程")
    hits = reader.search_notes("Python", scope="projects")
    need(hits and all(hit["locator"] == "项目源码课" for hit in hits), "源码课混入其他笔记")


def check_matrix():
    sample = "examples/quant_matrix.py"
    preview = reader.read_sample("知识体系补全/量化研究/14.md", sample)
    need(preview == (KB / sample).read_bytes().decode("utf-8"), "第 14 天缺少矩阵脚本只读预览")
    demo = quant_matrix.DEMO
    result = quant_matrix.check(StringIO(demo))
    need(result["1100", "normal"][:2] == (3, 32), "未排除同名的 extension 账户")
    need(result["1100", "combined"][:2] == (2, -32), "情景混用或费用方向错误")
    lines = demo.splitlines()
    for broken in (demo + lines[-1], "\n".join(lines[:-1]), demo.replace("rule,scenario", "rule,rule"),
                   demo.replace("100032", "100033"), demo.replace("0.032", "3.2"),
                   demo.replace("B0,normal,0", "B0,normal,1"),
                   demo.replace("1100,normal,3", "1100,normal,0"),
                   demo.replace("100032,0.032", "100032,0.032,99"),
                   demo.replace("100032,0.032", "100032"),
                   demo.replace("100032", "NaN")):
        need(broken != demo, "请更新量化矩阵错例")
        fails(quant_matrix.check, StringIO(broken))

    command = [sys.executable, "-I", "-X", "utf8", str(KB / sample)]
    with TemporaryDirectory() as tmp:
        run = subprocess.run(command, cwd=tmp, capture_output=True, encoding="utf-8", check=True)
        need("教学样例" in run.stdout and "+0.10 个百分点" in run.stdout, "矩阵演示未区分样例或基线差值错误")
        path = Path(tmp) / "sample.csv"
        path.write_text(demo + lines[-1], encoding="utf-8-sig")
        run = subprocess.run([*command, path], cwd=tmp, capture_output=True, encoding="utf-8")
        need(run.returncode == 2 and "重复行" in run.stderr and not run.stdout, "矩阵命令行未拒绝重复记录")


if __name__ == "__main__":
    check_register()
    check_search()
    check_matrix()
    print(f"PASS 项目源码课 {len(COUNTS)} 门 {sum(COUNTS.values())} 讲、参考解、离线包、"
          f"{sum(COUNTS[n] for n in set(UPSTREAM) | set(LABS) | LOCAL_READING)} 讲示例输出、搜索与量化矩阵")
