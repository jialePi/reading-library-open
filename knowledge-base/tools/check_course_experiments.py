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


def check_pairs(folder, codes):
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
        if folder == "跨学科研读":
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
            blocks.extend(snippets)
        # Each answer reuses the student's initial definitions, in a fresh interpreter per pair.
        subprocess.run([sys.executable, "-I", "-c", "\n".join(blocks)],
                       check=True, timeout=10, stdout=subprocess.DEVNULL)
    print(f"PASS {folder} · {len(codes)} 组题面、推演与参考解")


if __name__ == "__main__":
    check_routes()
    check_pairs("跨学科研读", [f"R{i:02}" for i in range(1, 11)])
    check_pairs("课程实验", ["COMP" + n for n in COURSES])
    check_pairs("AI开发路线", [f"AI{i:02}" for i in range(1, 8)])
