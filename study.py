"""Plan a local study session and record self-assessed attempts. Python 3.11+."""

import argparse
import csv
from dataclasses import dataclass
from datetime import date, timedelta
import json
from pathlib import Path
import random
import re
import time

import drill_bank
import quiz_bank
import reading_sources
import variants

ROOT = Path(__file__).resolve().parent
KB = ROOT / "knowledge-base"
COURSE = "知识体系补全/"
LOG = ROOT / ".study" / "attempts.jsonl"
MODULES = COURSE + "30模块核心路线.md"
STAGES = COURSE + "阶段学习路线与综合任务.md"
P1_LABS = {
    "M01": "c", "M13": "c", "M05": "state", "M16": "state",
    "M15": "wire", "M20": "wire", "M14": "ops", "M27": "ops", "M21": "release",
}
P2_LABS = {
    "M05": "keys", "M02": "keys", "M26": "data", "M16": "data",
    "M06": "fit", "M08": "fit", "M10": "select", "M07": "report", "M30": "report",
}
# Empty suffix means the exercise is part of the main project. Optional labs
# stay discoverable without making a language or both P6 tracks compulsory.
PROJECT_LABS = {
    "P1": P1_LABS, "P2": P2_LABS,
    "P3": {"M19": "", "M03": "", "M17": "native", "M18": "native"},
    "P4": {"M23": "", "M25": "", "M24": "history", "M28": "history"},
    "P5": {"M22": "", "M04": ""},
    "P6": {"M12": "", "M29": "", "M09": "model", "M11": "model"},
}
P6_PATHS = {"M12": "规划与独立评价", "M29": "多期账本回放"}
PROJECT_COMMANDS = {
    "P3": "check_p3.py compiler.py",
    "P4": "check_p4.py shelf.py",
    "P5": "check_p5.py design.py",
}

WEEKS = "零基础前四周学习路线.md"


@dataclass(frozen=True)
class Unit:
    title: str
    page: str
    needs: str = ""  # space = all, pipe = choose one path


def curriculum():
    units = {}
    for n, name in enumerate(("独立写出一个小程序", "理解数据引用与运行成本",
                              "从暴力解走到可解释的算法", "边界容器选择与测试"), 1):
        units[f"W{n}"] = Unit(name, WEEKS + f"#第-{n}-周{name}", f"W{n-1}" if n > 1 else "")
    for code, title, needs in (
        ("G1", "程序与文件", "W1"), ("G2", "终端、版本与逻辑", "G1"), ("G3", "图、动态规划与证据", "G2"),
        ("B1", "函数、对数与向量", ""), ("B2", "导数与梯度", "B1"), ("B3", "积分与概率", "B2"),
    ):
        page = f"{code}.md" if code.startswith("G") else "数学桥接.md#" + code.lower()
        units[code] = Unit(title, COURSE + page, needs)

    # These are suggested routes to the final task. Entry-level slices are in G1–G3.
    needs = {
        "M01": "G3", "M02": "G3 M05", "M03": "M02", "M04": "M22",
        "M05": "G2", "M06": "G1 B1", "M07": "M05 B3", "M08": "M06 B2",
        "M09": "M07", "M10": "M02 M08 M26", "M11": "M10", "M12": "M02 M07 M08",
        "M13": "M01", "M14": "G2", "M15": "M13", "M16": "G1 M05",
        "M17": "G3 M01", "M18": "G3 M01", "M19": "M02", "M20": "M15 M16",
        "M21": "G3 M27 M16", "M22": "M21 M20", "M23": "M15 M16 M27",
        "M24": "M23 M01 M13", "M25": "M05 M07 M15", "M26": "G1 M07",
        "M27": "M14", "M28": "M25 M20", "M29": "M08 M26", "M30": "G1 M07",
    }
    text = (KB / MODULES).read_text(encoding="utf-8")
    for code, name in re.findall(r"^## (M\d\d) (.+)$", text, re.M):
        if code in units or code not in needs:
            raise ValueError(f"重复或未知模块 {code}")
        units[code] = Unit(name, MODULES + "#" + code.lower(), needs[code])
    if set(needs) - units.keys():
        raise ValueError("模块标题与课程依赖不一致")

    projects = ["M20 M21", "M10 M16 M30", "M19 M21", "M23 M25 M21",
                "P1 M04 M02", "M08 M26 M30 M12|M29"]
    overview = (KB / STAGES).read_text(encoding="utf-8")
    for code, title in re.findall(r"^### (P[1-6]) (.+)$", overview, re.M):
        if code in units:
            raise ValueError(f"重复项目 {code}")
        units[code] = Unit(title, STAGES + "#" + code.lower(), projects[int(code[1])-1])
    for code, title, needs in (("R1", "问题与文献对照", "M30 P1|P2|P3|P4|P5|P6"),
                                ("R2", "独立复现", "R1"), ("R3", "改变假设与答辩", "R2")):
        units[code] = Unit(title, COURSE + "研究训练.md#" + code.lower(), needs)
    return units


def lab_page(project, suffix):
    return project + ("-" + suffix if suffix else "") + ".md"


def alternatives(target):
    if target == "P6":
        return list(P6_PATHS)
    if target in ("R1", "R2", "R3"):
        return list(PROJECT_LABS)
    return []


def full_route(units):
    """Use the same eight stages for the browser, offline pack and CLI."""
    overview = (KB / STAGES).read_text(encoding="utf-8")
    sections = re.findall(r"^\|(S\d+) ([^|\n]+)\|([^|\n]+)\|", overview, re.M)
    if [key for key, _, _ in sections] != [f"S{i}" for i in range(1, 9)]:
        raise ValueError("请核对完整路线的八个阶段")
    groups = [(f"{key} · {title}", re.findall(r"\[([WGBMPR]\d+) ", path))
              for key, title, path in sections]
    route = {}
    for title, codes in groups:
        for code in codes:
            if code in route or code not in units:
                raise ValueError(f"完整路线中出现重复或未知编号 {code}")
            for need in re.split(r"[ |]", units[code].needs):
                if need and need not in route:
                    raise ValueError(f"完整路线中 {code} 之前需要安排 {need}")
            route[code] = title
    if route.keys() != units.keys():
        raise ValueError(f"完整路线缺少 {sorted(units.keys() - route.keys())}")
    return route


def order(units, target, started=None, via=None):
    """Depth-first traversal. A completed or started option wins over the default."""
    if via is not None and via not in alternatives(target):
        raise ValueError("此路线不能指定这个分支")
    if target == "all":
        return list(full_route(units))
    started = started or {}
    result = []
    active = set()

    def visit(code):
        if code in active or code not in units:
            raise ValueError(f"循环或未知先修 {code}")
        if code in result:
            return
        active.add(code)
        for group in units[code].needs.split():
            options = group.split("|")
            if via in options:
                visit(via)
            else:
                visit(max(options, key=lambda key: (bool(started.get(key, Progress()).passed),
                                                    key in started)))
        active.remove(code)
        result.append(code)

    visit(target)
    return result


def read_log(path, units):
    if not path.exists():
        return []
    attempts = []
    with path.open(encoding="utf-8") as stream:
        lines = stream.readlines()
    for number, line in enumerate(lines, 1):
        try:
            row = json.loads(line)
            if (row["id"] not in units or not re.fullmatch("[012]{4}", row["score"])
                    or not row["evidence"].strip() or type(row["critical"]) is not bool
                    or type(row["answer"]) is not bool):
                raise ValueError
            row["day"] = date.fromisoformat(row["day"])
        except (ValueError, TypeError, KeyError, AttributeError) as exc:
            raise ValueError(f"请核对 {path.name} 第 {number} 行，保留原记录后修正。") from exc
        attempts.append(row)
    return sorted(attempts, key=lambda row: row["day"])


@dataclass(frozen=True)
class Progress:
    label: str = "未开始"
    due: date | None = None
    passed: int = 0
    start: date | None = None


def progress(attempts):
    states = {}
    for row in attempts:
        day, code, score = row["day"], row["id"], row["score"]
        old = states.get(code, Progress())
        if row["answer"]:
            states.setdefault(code, Progress("练习中"))
        elif row["critical"] or sum(map(int, score)) < 7 or score[1:3] != "22":
            states[code] = Progress("需复习", day + timedelta(days=1))
        elif old.due and day < old.due:
            continue  # An extra same-day attempt cannot stand in for a later check.
        elif old.passed < 4:
            start = old.start or day
            count = old.passed + 1
            due = None
            if count < 4:
                due = max(day + timedelta(days=1), start + timedelta(days=(1, 7, 30)[count-1]))
            states[code] = Progress("暂通过" if count < 3 else "已掌握", due, count, start)
    return states


def month_page(code):
    if code.startswith("M"):
        return drill_bank.page(code) + "#day30"
    title = "基础复测" if code[0] in "WGB" else "项目复测"
    return f"{COURSE}{title}.md#{code.lower()}"


def plan_row(code, unit, status, today):
    review = bool(status.due and status.due <= today)
    page = unit.page
    action = ""
    if review:
        action = ("回看错因后换题", "次日重做 · 换数据", "第 7 天复测 · 换约束", "第 30 天 · 陌生题与旧错因")[status.passed]
        if status.passed == 3:
            page = month_page(code)
        elif code.startswith("M") and status.passed in (1, 2):
            page = COURSE + code + ".md" + ("#day7" if status.passed == 2 else "")
    return dict(id=code, title=unit.title, page=page, action=action,
                status=status.label, passed=status.passed,
                due=status.due.isoformat() if status.due else "", review=review)


def plan(units, target, attempts, today, via=None):
    states = progress(attempts)
    stages = full_route(units) if target == "all" and via is None else {}
    path = stages or order(units, target, states, via)
    rows = [plan_row(code, units[code], states.get(code, Progress()), today) for code in path]
    # Make reviews visible across directions without adding unrelated prerequisites.
    other_due = [plan_row(code, units[code], status, today)
                 for code, status in states.items()
                 if code not in path and status.due and status.due <= today]
    other_due.sort(key=lambda row: (row["due"], row["id"]))
    due = sorted((r for r in rows if r["review"]), key=lambda r: r["due"])
    pending = next((r for r in rows if not r["passed"]), None)
    # A failed prerequisite has to be revisited before recommending new material.
    next_item = due[0] if due else pending
    headings = {}
    previous = None
    for code, stage in stages.items():
        if previous != stage:
            headings[code] = stage
            previous = stage
    return dict(rows=rows, next=next_item, headings=headings, other_due=other_due)


def module_exam(section):
    """Read the same numbered requirements as the module page."""
    opening = re.search(r"^\*\*先想一想\*\*\s*(.+)$", section, re.M)
    _, heading, body = section.partition("### 结业任务与通过标准")
    tasks = re.findall(r"^([0-9]+)\. (.+)$", body.strip().split("\n\n", 1)[0], re.M)
    if (not opening or not heading or len(tasks) < 2
            or any(str(i) != number for i, (number, _) in enumerate(tasks, 1))):
        raise ValueError("缺少导读问题或结业步骤不连续")
    return opening[1], [task for _, task in tasks]


def lesson_catalog():
    """Use the same lesson numbers, titles and module assignments as the reader."""
    with (ROOT / "catalog.csv").open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    return reading_sources.enrich(rows, KB, (KB / MODULES).read_text(encoding="utf-8"))


def lesson_text(row, answer=False):
    """Extract only the example, the exercise and optionally its first solution."""
    page = (KB / row["path"]).read_text(encoding="utf-8")
    # Skip the title and navigation. Never print the reading links or source notes.
    parts = page.partition("\n## 接着练\n")[0].split("\n\n", 2)
    example, task, rest = parts[-1].partition("\n\n**自己试**")
    question, heading, rest = rest.partition("\n\n<details>\n<summary>核对思路</summary>\n\n")
    solution, end, _ = rest.partition("\n\n</details>")
    if (len(parts) != 3 or not example.strip() or not task or not heading or not end
            or question.strip().replace("`", "") != row["question"]
            or not solution.strip() or "<details>" in solution):
        raise ValueError(f"小课 #{row['id']} 的讲解、练习或参考解格式不完整")
    title = f"小课 #{row['id']}　{row['lesson']}　·　{row['module']}"
    prompt = f"{title}\n\n{example}\n\n自己试　{row['question']}"
    hint = f"先写下判断和理由，再运行 python3 study.py lesson {row['id']} --answer"
    tail = f"核对思路\n{solution}" if answer else hint
    return f"{prompt}\n\n{tail}".replace("`", "")


def lesson(target, units, answer=False):
    rows = lesson_catalog()
    if target in units and target.startswith("M"):
        if answer:
            raise ValueError("请指定一道小课的编号，例如 python3 study.py lesson 8 --answer")
        items = [row for row in rows if row["module"] == target]
        if not items:
            raise ValueError(f"{target} 没有可用的小课")
        lines = [f"{target} {units[target].title}　·　{len(items)} 节自学小课"]
        lines.extend(f"  #{row['id']}　{row['lesson']}" for row in items)
        lines.append(f"\n按编号打开小课，例如 python3 study.py lesson {items[0]['id']}")
        return "\n".join(lines)
    for row in rows:
        if row["id"] == target:
            return lesson_text(row, answer)
    raise ValueError("请输入模块号或小课编号，例如 M01 或 8")


def exam(code, unit):
    print(code, unit.title, "·", "knowledge-base/" + unit.page)
    print("建议先修", unit.needs or "无")
    if code.startswith("M"):
        text = (KB / MODULES).read_text(encoding="utf-8")
        section = text.split("## " + code + " ", 1)[1].split("\n## ", 1)[0]
        question, tasks = module_exam(section)
        print("先想一想 ", question.replace("`", ""))
        print(f"分步精练  python3 study.py drill {code}")
        print(f"换数据练  python3 study.py vary {code} 1")
        print(f"三题自测  python3 study.py quiz {code}")
        print(f"结业演练  knowledge-base/{COURSE}{code}.md")
        print(f"第 7 天复测  knowledge-base/{COURSE}{code}.md#day7")
        print("独立完成以下各项，再做迁移题")
        for i, task in enumerate(tasks, 1):
            print(f"  {i}. {task.replace('`', '')}")
        page = "M01-M15" if code <= "M15" else "M16-M30"
        print(f"迁移题  knowledge-base/{COURSE}{page}.md#{code.lower()}")
        for project, labs in PROJECT_LABS.items():
            if code in labs:
                print(f"{project} 专项练习  knowledge-base/{COURSE}{lab_page(project, labs[code])}#{code.lower()}")
    elif code in PROJECT_LABS:
        print(f"项目讲义  knowledge-base/{COURSE}{code}.md")
        if code == "P1":
            check = "python3 knowledge-base/tools/check_p1.py"
            print(f"独立验收  {check} service.py")
            print("提交自己的故障预测、重试轨迹、库存与回执核对记录。")
            print(f"可选参考演练  {check} --demo --play")
            print("离线推演  knowledge-base/examples/p1/replay.html")
        elif code == "P2":
            print("独立实现 revise、choose、summarize，再运行 python3 knowledge-base/tools/check_p2.py practice p2.py")
            print("先冻结选择再评估。保留 v1 和 v2，交叉比较训练与测试标签更正的影响。")
        elif code == "P6":
            for branch, path in (("rl", "policy.py"), ("book", "ledger.py")):
                print(f"任选一条  python3 knowledge-base/tools/check_p6.py {branch} {path} freeze")
            print("固定程序后将 freeze 改为 evaluate。")
        else:
            print("独立验收  python3 knowledge-base/tools/" + PROJECT_COMMANDS[code])
    elif code.startswith("R"):
        print(f"研究复现  knowledge-base/{COURSE}复现实验.md#{code.lower()}")
        print("先写出预测，再运行 python3 knowledge-base/tools/replicate_cache.py")
    print("先独立完成页面中的任务，再换一个条件重做，保留反例、推理和复算证据。")
    print("判分与复测  knowledge-base/" + COURSE + "验收与复测.md")
    print("第 30 天复测  knowledge-base/" + month_page(code))


def trial_prompt(stage):
    """Give new inputs without displaying the solution or running learner code."""
    if stage == "1":
        return "模仿", '把两行加法中的 "2" 换成 "03"，先写出两行的输出。'
    if stage == "2":
        return "填空与修改", '填好循环后改成找第一个零。预测 "7,00,0" 和 "7,00," 的结果。'
    if stage == "30":
        return "第 30 天", '按基础复测 W1 写 reach。另测 "8,022,1" 和 "8,022,"，重做一道旧错题。'
    peak = random.randint(10, 90)
    small = random.sample(range(peak), 3)
    repeats = random.randint(1, 4) if stage == "7" else 2
    numbers = small + [peak] * repeats
    random.shuffle(numbers)
    raw = ", ".join(map(str, numbers))
    if stage == "7":
        return "第 7 天", f'换成统计最大值出现次数，另写一个能反驳错误做法的输入。试 "{raw}" 和 "{raw},"。'
    label = "次日" if stage == "next" else "独写与迁移"
    return label, f'合上示例，从空白写 summarize 和 first_peak。预测 "{raw}" 和 "{raw},"，说明并列和末项的处理。'


def trial(stage, state, today):
    path = LOG.with_name("week1-trial.jsonl")
    if stage == "history":
        if not path.exists():
            print("还没有试学记录。")
            return
        with path.open(encoding="utf-8") as stream:
            for line in stream:
                row = json.loads(line)
                print(row["day"], row["label"], row["seconds"], "秒", row["timing"],
                      "安装", row["setup"], "秒，休息", row["pause"], "秒", row["mode"], "提示", row["hints"], "次")
                print(row["task"], "预测", row["before"], "实测", row["after"], "卡点", row["issue"])
        return
    if stage == "review":
        if not state.due or state.due > today:
            print("W1 暂无到期复测。", "下次 " + str(state.due) if state.due else "可用 python3 study.py plan W1 查看进度。")
            return
        stage = ("3", "next", "7", "30")[state.passed]

    def ask(question, pattern=r".+"):
        while True:
            answer = input(question + "  ").strip()
            if re.fullmatch(pattern, answer):
                return answer
            print("请按提示填写，不能为空。")

    label, task = trial_prompt(stage)
    print(label, "· 从现在计时，每次可在 45 分钟停笔。只在本机保存，请勿填个人信息。")
    started = time.monotonic()
    print(task)
    before = ask("运行前，写下预期和理由。")
    after = ask("现在运行自己的程序。记录实际输出和证据文件，没做完写停笔位置。")
    elapsed = int(time.monotonic() - started)
    print("共用", elapsed, "秒。")
    while True:
        setup = int(ask("其中安装用了多少秒？没有填 0。", r"[0-9]{1,9}"))
        pause = int(ask("其中休息了多少秒？没有填 0。", r"[0-9]{1,9}"))
        if setup + pause <= elapsed:
            break
        print("不能超过总时长。")
    seconds = elapsed - setup - pause
    timing = "不足 30 分钟" if seconds < 1800 else "超过 45 分钟" if seconds > 2700 else "30–45 分钟"
    hints = int(ask("一共查提示或求助多少次？没有填 0。", r"[0-9]{1,6}"))
    issue = ask("写下卡点、提示来源和首个失败输入，没有填无。")
    choice = ask("独立完成填 1，借助提示填 2，看过解答填 3，未完成填 4。", "[1234]")
    if hints and choice == "1":
        choice = "2"
    mode = {"1": "自报独立", "2": "借助提示", "3": "看解后练习", "4": "未完成"}[choice]
    row = dict(day=today.isoformat(), label=label, task=task, before=before, after=after, seconds=seconds,
               timing=timing, setup=setup, pause=pause, hints=hints, issue=issue, mode=mode)
    path.parent.mkdir(exist_ok=True)
    with path.open("a", encoding="utf-8") as stream:
        print(json.dumps(row, ensure_ascii=False), file=stream)
    print(f"已保存试学记录。净用时 {seconds} 秒，{timing}，{mode}。未改变成绩和复测日期。")
    if stage not in ("1", "2"):
        print("请用第一课量表自评。用 python3 study.py log --help 查看记分方法，看了解答须加 --answer。")


def main():
    units = curriculum()
    cli = argparse.ArgumentParser(description="学习路线与本地复测。默认查看共同基础。")
    commands = cli.add_subparsers(dest="action")
    session_trial = commands.add_parser("trial", help="第一周计时试学，单独保存在本机，不代替自评")
    session_trial.add_argument("stage", choices=("1", "2", "3", "review", "history"),
                               help="第 1–3 次、到期复测或回看记录")
    show = commands.add_parser("plan", help="检查目标路线与复测日期")
    show.add_argument("target", nargs="?", choices=[*units, "all"], default="G1")
    show.add_argument("--via", help="P6 可选 M12 或 M29，研究训练可选 P1 至 P6")
    commands.add_parser("due", help="只列全部方向已到期的复测，不改记录")
    drill = commands.add_parser("drill", help="读精练、核对短答或查看单组详解", allow_abbrev=False)
    drill.add_argument("id", type=str.upper, choices=[k for k in units if k.startswith("M")])
    drill.add_argument("group", nargs="?", choices=["1", "2", "3", "4", "30"], help="组号，30 为第 30 天复测")
    mode = drill.add_mutually_exclusive_group()
    mode.add_argument("--hint", action="store_true", help="只给 A 题一个提示")
    mode.add_argument("--answer", action="store_true", help="只看本组详解")
    mode.add_argument("--check", action="store_true", help="输入 A 的短答案，按给定格式核对")
    vary = commands.add_parser("vary", help="同一知识点换数据再做一题", allow_abbrev=False)
    vary.add_argument("id", type=str.upper, choices=[k for k in units if k.startswith("M")])
    vary.add_argument("seed", type=int, help="变式题号 1–9999，相同题号可以复现")
    part = vary.add_mutually_exclusive_group()
    part.add_argument("--hint", action="store_true", help="多给一个切入点")
    part.add_argument("--check", action="store_true", help="按题面格式核对短答")
    part.add_argument("--answer", action="store_true", help="展开这组输入的完整推导")
    quiz = commands.add_parser("quiz", help="做三道随堂自测，不计入成绩")
    quiz.add_argument("id", type=str.upper, choices=[k for k in units if k.startswith("M")])
    take = commands.add_parser("exam", help="查看验收入口")
    take.add_argument("id", choices=units)
    lessons = commands.add_parser("lesson", help="列出模块小课或按编号自学", allow_abbrev=False)
    lessons.add_argument("target", type=str.upper, help="模块号或小课编号，例如 M01 或 8")
    lessons.add_argument("--answer", action="store_true", help="按编号阅读时显示核对思路")
    record = commands.add_parser("log", help="追加一次本机自评")
    record.add_argument("id", choices=units)
    record.add_argument("score", help="契约、实现、验证、迁移各 0–2，例如 2221")
    record.add_argument("--evidence", required=True, help="本地证据路径或具体结果")
    record.add_argument("--critical", action="store_true", help="关键契约错误")
    record.add_argument("--answer", action="store_true", help="看过答案，仅作练习")
    record.add_argument("--note", default="", help="错因、提示与下一步")
    history = commands.add_parser("history", help="回看某项的全部尝试")
    history.add_argument("id", choices=units)
    args = cli.parse_args()
    if args.action == "drill":
        drill_bank.practice(args.id, args.group, args.answer, args.check, args.hint)
        return
    if args.action == "vary":
        drill_bank.follow_up(args.id, args.seed, variants.generate(args.id, args.seed),
                             args.answer, args.check, args.hint)
        return
    if args.action == "quiz":
        try:
            questions = quiz_bank.read_bank(units)[args.id]
        except (OSError, ValueError) as exc:
            quiz.error(f"无法读取自测，请运行 python3 verify_library.py 核对课程。{exc}")
        quiz_bank.practice(args.id, questions)
        return
    if args.action == "lesson":
        try:
            print(lesson(args.target, units, args.answer))
        except (OSError, KeyError, csv.Error):
            lessons.error("无法读取小课，请运行 python3 verify_library.py 检查课程")
        except ValueError as exc:
            lessons.error(str(exc))
        return
    if args.action == "exam":
        exam(args.id, units[args.id])
        return
    today = date.today()
    attempts = read_log(LOG, units)
    if args.action == "trial":
        try:
            trial(args.stage, progress(attempts).get("W1", Progress()), today)
        except (EOFError, KeyboardInterrupt):
            session_trial.exit(1, "试学已中止。本次未填完的结果不会保存。\n")
        return
    if args.action == "due":
        session = plan(units, "all", attempts, today)
        items = [row for row in session["rows"] if row["review"]]
        print(f"全部路线到期 {len(items)} 项")
        for row in sorted(items, key=lambda r: r["due"]):
            print(row["due"], row["id"], row["action"], "knowledge-base/" + row["page"])
        return
    if args.action == "log":
        if not re.fullmatch("[012]{4}", args.score) or not args.evidence.strip():
            cli.error("需要四个 0–2 的分数和非空证据")
        row = dict(id=args.id, score=args.score, evidence=args.evidence, day=today.isoformat(),
                   critical=args.critical, answer=args.answer, note=args.note)
        LOG.parent.mkdir(exist_ok=True)
        with LOG.open("a+b") as file:
            separator = b""
            if file.tell():
                file.seek(-1, 2)
                if file.read(1) != b"\n":
                    separator = b"\n"
            file.write(separator + json.dumps(row, ensure_ascii=False).encode() + b"\n")
        row["day"] = today
        state = progress([*attempts, row])[args.id]
        print(args.id, "已记录", state.label, "下次复测", state.due or "按需")
    elif args.action == "history":
        for row in attempts:
            if row["id"] == args.id:
                print(row["day"], row["score"], "已看答案" if row["answer"] else "",
                      "关键错误" if row["critical"] else "", row["evidence"], row.get("note", ""))
    else:
        session = plan(units, getattr(args, "target", "G1"), attempts, today, getattr(args, "via", None))
        for row in session["rows"]:
            if row["id"] in session["headings"]:
                print(session["headings"][row["id"]])
            print(row["id"], row["title"], row["status"], row["due"], "到期" if row["review"] else "")
        if session["other_due"]:
            first = session["other_due"][0]
            print(f"其他路线到期 {len(session['other_due'])} 项。用 python3 study.py due 查看全部。")
            print(first["due"], first["id"], first["action"], "knowledge-base/" + first["page"])
        if session["next"]:
            item = session["next"]
            print("下一项", "python3 study.py exam", item["id"])
            if item["action"]:
                print(item["action"], "knowledge-base/" + item["page"])
        else:
            print("本路线当前无待办。")
        if getattr(args, "target", "G1") == "G1":
            print("W1 通过后可直接做 G1，随后学 G2。四周日历可选，查看完整顺序用 python3 study.py plan all")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError) as error:
        raise SystemExit(str(error))
