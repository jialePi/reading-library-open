"""Check semester isolation and both directions of the offline COMP9024 index."""
import re
import sys
from urllib.parse import unquote

from project_checks import KB, need

sys.path.insert(0, str(KB.parent))
import reader
import reader_offline


def parse(text):
    sections = re.split(r"^## ", text, flags=re.M)
    weeks = {}
    for section in sections[1:]:
        label, body = section.split("\n", 1)
        match = re.fullmatch(r"(\d{4}) (T[1-3]) 第 (\d{2}) 周", label)
        need(match, f"无法识别教学周 {label}")
        year, term, week = match.groups()
        key = ("COMP9024", year, term, int(week))
        need(key not in weeks, f"重复教学周 {label}")
        weeks[key] = (label, body)
    return weeks


def check():
    index = KB / "COMP9024.md"
    page = index.read_text(encoding="utf-8")
    offline = reader_offline.course_pack(reader.build_tree(), reader.course_file)["docs"]
    need(offline.get("COMP9024.md") == page and "answers/COMP9024.md" in offline, "周次表离线注册")
    weeks = parse(page)
    need("知识体系补全/课程实验/COMP9024.md" in offline, "中文题名相近的实验应与周次表并存")
    keys = parse((KB / "answers/COMP9024.md").read_text(encoding="utf-8"))
    expected = {("COMP9024", str(y), "T2", w) for y in (2025, 2026) for w in range(1, 11)}
    need(weeks.keys() == keys.keys() == expected, "核对题面与答案的课程、学期和周次")
    for key, (label, body) in weeks.items():
        other = ("COMP9024", "2025" if key[1] == "2026" else "2026", *key[2:])
        need(body != weeks[other][1], f"{label} 意外复用了另一学期的整段内容")
        for field in ("公开安排", "建议先修", "独立练习", "缺口"):
            need(re.search(rf"\*\*{field}\*\*　\S", body), f"{label} 缺少{field}")
        anchor = "#" + label.lower().replace(" ", "-")
        need(f"]({anchor})" in page, f"{label} 缺少周号索引")
        need(f"](answers/COMP9024.md{anchor})" in body and
             f"](../COMP9024.md{anchor})" in keys[key][1], f"{label} 核对答案往返")
        links = re.findall(r"\]\((topics/[^)]+\.md)\)", body)
        need(len(links) == 1, f"{label} 核对讲义入口")
        note = (KB / unquote(links[0])).resolve()
        need(unquote(links[0]) in offline, f"{label} 离线讲义缺失")
        need(note.is_relative_to(KB / "topics") and note.is_file(), f"{label} 讲义路径无效")
        need(f"[{label}](../../COMP9024.md{anchor})" in note.read_text(encoding="utf-8"),
             f"{label} 缺少讲义返回链接")
    need("待补" in weeks[("COMP9024", "2026", "T2", 6)][1], "未公布的讲次须单独标记")
    need("期中" in weeks[("COMP9024", "2025", "T2", 6)][1], "核对 25T2 灵活周")
    print(f"PASS COMP9024 两个学期、{len(weeks)} 周、讲义和参考解双向定位")


if __name__ == "__main__":
    check()
