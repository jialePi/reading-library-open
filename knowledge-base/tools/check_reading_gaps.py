"""离线复算四道补读题并检查原编号、目录与答案跳转。不下载教材。"""
import csv
from fractions import Fraction as F
from itertools import product
import re
from urllib.parse import unquote

from project_checks import KB, need


TOPICS = {
    "probe-cost": ("M02", 30, "散列冲突与删除标记"),
    "holm": ("M07", 74, "显著性检验与多重比较"),
    "assignment": ("M10", 88, "训练服务一致性与上线反馈"),
    "return-fields": ("M29", 307, "价格收益与交易时点的数据契约"),
}


def section(page, anchor):
    tag = f'<a id="{anchor}"></a>'
    need(page.count(tag) == 1, f"缺少或重复锚点 {anchor}")
    return page.split(tag)[1].split('<a id="')[0]


def check_index():
    index = unquote((KB / "知识体系补全/按问题补读.md").read_text(encoding="utf-8"))
    answers = (KB / "answers/按问题补读.md").read_text(encoding="utf-8")
    with (KB.parent / "catalog.csv").open(encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    books = {int(row["id"]): row for row in rows}
    need(len(rows) == 330 and set(books) == set(range(1, 331)), "请核对旧书编号和数量")
    for anchor, (module, number, title) in TOPICS.items():
        part = section(index, anchor)
        answer = section(answers, anchor)
        book = books[number]["path"]
        need(f"## {module} " in part and f"[书单 {number}](../{book}#来源与边界)" in part,
             f"{module} 原书号或小课链接不符")
        need('<a id="来源与边界">' in (KB / book).read_text(encoding="utf-8"), book)
        topic, = KB.glob(f"topics/*/{title}.md")
        target = f"(../{topic.relative_to(KB)}#{anchor})"
        need(target in part and target in answer, f"{title} 缺重做或讲义入口")
        lecture = section(topic.read_text(encoding="utf-8"), anchor).split("\n## ")[0]
        need("**独立变式**" in lecture and "**通过标准**" in lecture, title)
        need(f"(../../知识体系补全/按问题补读.md#{anchor})" in lecture, title)
        need(f"(../../answers/按问题补读.md#{anchor})" in lecture
             and f"(../answers/按问题补读.md#{anchor})" in part, title)

    def normalized(text):
        return re.sub(r"[^a-z0-9]", "", text.lower())

    # 题名筛查只用于提醒复核。作者、异名、同书异版仍需人工判断。
    catalog = [normalized(row["title_plain"]) for row in rows]
    for name in ("Open Data Structures", "Adjust P-values for Multiple Comparisons",
                 "Cochrane Handbook", "US Stock Databases"):
        need(name in index and not any(normalized(name) in item for item in catalog),
             f"需重核题名及版次 {name}")


def probe_costs(table):
    # 真空格为 None。活键与墓碑都不能让失败查找提前结束。
    n = len(table)
    return [next((j + 1 for j in range(n) if table[(i + j) % n] is None), n)
            for i in range(n)]


def by_runs(table):
    n = len(table)
    if None not in table:
        return n * n
    cut = table.index(None) + 1
    cost, run = n, 0
    for slot in table[cut:] + table[:cut]:
        if slot is None:
            cost += run * (run + 1) // 2
            run = 0
        else:
            run += 1
    return cost


def check_probes():
    for n in range(1, 8):
        for table in product((None, "×", "键"), repeat=n):
            need(sum(probe_costs(table)) == by_runs(table), str(table))
    for keys, deleted, costs in [
        ([4, 10, 5, 11], 10, [3, 2, 1, 1, 5, 4]),
        ([0, 1, 3, 4], 1, [3, 2, 1, 3, 2, 1]),
        ([6, 13, 20, 3], 13, [3, 2, 1, 2, 1, 1, 4]),
        ([3, 6, 20], None, [2, 1, 1, 2, 1, 1, 3]),
    ]:
        n = len(costs)
        table = [None] * n
        for key in keys:
            slot = key % n
            while table[slot] is not None:
                slot = (slot + 1) % n
            table[slot] = key
        if deleted is not None:
            table[table.index(deleted)] = "×"
        need(probe_costs(table) == costs and sum(costs) == by_runs(table), str(keys))


def check_holm():
    alpha = F(1, 20)
    for raw, expected, count in [
        ([7, 15, 20, 30], [28, 45, 45, 45], 4),
        ([2, 19, 21, 40], [8, 57, 57, 57], 1),
        ([2, 16, 21, 40], [8, 48, 48, 48], 4),
        ([21, 11, 18, 45, 4], [54, 44, 54, 54, 20], 2),
        ([25, 25], [50, 50], 2),
        ([800, 950], [1000, 1000], 0),
    ]:
        p = [F(item, 1000) for item in raw]
        order = sorted(range(len(p)), key=p.__getitem__)
        rejected = set()
        for rank, i in enumerate(order):
            if p[i] > alpha / (len(p) - rank):
                break
            rejected.add(i)
        adjusted = [None] * len(p)
        peak = 0
        for rank, i in enumerate(order):
            peak = max(peak, (len(p) - rank) * p[i])
            adjusted[i] = min(peak, 1)
        need([1000 * item for item in adjusted] == expected, str(raw))
        need(rejected == {i for i, item in enumerate(adjusted) if item <= alpha}
             and len(rejected) == count, str(raw))
    need([i for i, value in enumerate([21, 11, 18, 45, 4]) if 5 * value <= 50] == [4],
         "Bonferroni 变式")


def check_missing():
    def bounds(a, b):
        na, sa, ua = a
        nb, sb, ub = b
        gaps = [100 * (F(sb + j, nb) - F(sa + i, na))
                for i, j in product(range(ua + 1), range(ub + 1))]
        return min(gaps), max(gaps)

    need(bounds((100, 10, 3), (100, 12, 1)) == (-1, 3), "等人数")
    need(bounds((100, 10, 1), (100, 12, 1)) == (1, 3), "确认两条失败")
    worst = [bounds((80, 12, 5 - r), (100, 20, 3)) for r in range(6)]
    need(worst[0] == (F(-5, 4), 8) and worst[1][0] == 0 and worst[2][0] == F(5, 4),
         "严格领先的边界")


def check_returns():
    for start, ex, dividend, end, expected in [
        (100, 90, 10, 99, (-1, 9, 10)),
        (100, 90, 10, 90, (-10, 0, 0)),
        (100, 90, 10, 81, (-19, -9, -10)),
        (80, 75, 5, 72, (-10, F(-15, 4), -4)),
    ]:
        factors = (F(end, start), F(end + dividend, start),
                   F(ex + dividend, start) * F(end, ex))
        need(tuple(100 * (f - 1) for f in factors) == expected, str(expected))


if __name__ == "__main__":
    check_index()
    check_probes()
    check_holm()
    check_missing()
    check_returns()
    print("补读 4 组通过。已核对旧书号、跳转和 3280 种槽位形态、Holm 调整、缺失边界及再投资算例。")
