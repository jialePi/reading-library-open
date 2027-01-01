"""Read the same worked lessons, practice tasks and delayed tests in print and online."""

from dataclasses import dataclass
from pathlib import Path
import re

KB = Path(__file__).resolve().parent / "knowledge-base"
FOLDER = "知识体系补全/精练"
GUIDE = "知识体系补全/分步精练.md"
RETRIES = "answers/drill-retries.md"


@dataclass(frozen=True)
class Exercise:
    title: str
    prompt: str
    solution: str
    short: str = ""  # A literal short response for the first part only.
    hint: str = ""


@dataclass(frozen=True)
class Workbook:
    title: str
    intro: str
    groups: dict[str, Exercise]


def page(code, answers=False):
    if not re.fullmatch(r"M(?:0[1-9]|[12]\d|30)", code):
        raise ValueError("请用 M01 至 M30 的模块号")
    folder = "answers/drills" if answers else FOLDER
    return f"{folder}/{code}.md"


def _split(text, code):
    # Keep the anchors stable even if the lesson title or problem wording changes.
    parts = re.split(r'^<a id="(k[1-4]|day30)"></a>$', text, flags=re.M)
    if parts[1::2] != ["k1", "k2", "k3", "k4", "day30"]:
        raise ValueError(f"{code} 精练需按顺序提供四组练习和第 30 天复测")
    return parts[0].strip(), dict(zip(parts[1::2], parts[2::2]))


def _fold(text, label):
    match = re.fullmatch(r"<details>\s*<summary>([^\n]+)</summary>\s*(.+?)\s*</details>", text.strip(), re.S)
    if not match or not match[1].startswith(label) or not match[1][len(label):].strip():
        raise ValueError(f"请核对折叠标题 {label}")
    return match[1][len(label):].strip(), match[2]


def _without_link(content, link):
    if not content.strip().endswith(link):
        raise ValueError(f"缺少返回链接 {link}")
    result = content.strip().removesuffix(link).strip()
    if not result:
        raise ValueError("练习或解答为空")
    return result


def _exercise(code, key, task, answer):
    solution = f"../../{page(code, True)}#{key}"
    origin = f"../../{page(code)}#{key}"
    if key == "day30":
        title, problem = _fold(task, "第 30 天复测 · ")
        heading, result = _fold(answer, "第 30 天复测详解 · ")
        if title != heading:
            raise ValueError("第 30 天复测的题面与解答标题不一致")
        return Exercise(title, _without_link(problem, f"[核对复测]({solution})"),
                        _without_link(result, f"[返回复测]({origin})"))

    number = key[1:]
    title, body = _fold(answer, f"第 {number} 组 · ")
    problem = _without_link(task, f"[核对第 {number} 组]({solution})")
    result = _without_link(body, f"[返回第 {number} 组]({origin})")
    if not problem.startswith(f"## {number} · {title}\n"):
        raise ValueError("知识点标题与答案页不一致")
    sections = re.split(r"^### ([AB]) · [^\n]+\n", problem, flags=re.M)
    if sections[1::2] != ["A", "B"] or any(not s.strip() for s in sections[::2]) or "\n" not in sections[0].strip():
        raise ValueError("需要知识点讲解、一题短答和一题迁移")
    literal = re.match(r"^\*\*A 的答案\*\*[ \t　]*`([^`\n]+)`[ \t　]*\n", result)
    if not literal or literal[1] != literal[1].strip():
        raise ValueError("请用一对反引号标明 A 题的短答案")
    steps = result[literal.end():].split("**B 的解法**")
    if len(steps) != 2 or any(not s.strip() for s in steps):
        raise ValueError("两题都需给出解题过程")
    hint = re.search(r"<details>\n<summary>先想一步</summary>\n\n([^\n]+)\n\n</details>\n\n(?=### B · )", problem)
    if not hint or not hint[1].strip():
        raise ValueError("A 题与 B 题之间缺少可单独打开的提示")
    return Exercise(title, problem[:hint.start()] + problem[hint.end():], result, literal[1], hint[1])


def parse(code, question_text, answer_text):
    intro, tasks = _split(question_text, code)
    key_intro, solutions = _split(answer_text, code)
    first, _, overview = intro.partition("\n")
    title = first.removeprefix(f"# {code} 精练 · ")
    if (not title or title == first or not key_intro.startswith(f"# {code} 精练详解 · {title}\n")
            or f"(../30模块核心路线.md#{code.lower()})" not in intro
            or f"(../{code}.md)" not in intro or "(#day30)" not in intro
            or f"(../../{page(code)})" not in key_intro
            or f"(../../examples/drills/{code.lower()}.py)" not in key_intro):
        raise ValueError(f"{code} 精练、详解的标题或导航不完整")
    groups = {}
    for key, task in tasks.items():
        try:
            groups[key] = _exercise(code, key, task, solutions[key])
        except ValueError as exc:
            raise ValueError(f"{code} {key} {exc}") from None
    return Workbook(title, overview.strip(), groups)


def load(code):
    return parse(code, (KB / page(code)).read_text(encoding="utf-8"),
                 (KB / page(code, True)).read_text(encoding="utf-8"))


def retries():
    """One concrete wrong value and follow-up question per short answer."""
    rows = {}
    for line in (KB / RETRIES).read_text(encoding="utf-8").splitlines():
        if not line.startswith("|[M"):
            continue
        row = re.fullmatch(r"\|\[(M\d\d) · ([1-4])\]\(\.\./([^)]+)\)\|`([^`|]+)`\|([^|]+)\|", line)
        if not row:
            raise ValueError("请核对短答错因表的组号、错答和提示")
        code, number, link, wrong, hint = row.groups()
        key = "k" + number
        if link != page(code) + "#" + key or (code, key) in rows or not hint.strip() or wrong.strip() != wrong:
            raise ValueError(f"{code} {key} 错因自查表有重复、链接错误或空提示")
        rows[code, key] = (wrong, hint)
    if len(rows) != 120:
        raise ValueError("请为 120 组短答各保留一条纠错提示")
    return rows


def index(modules):
    """Small public answer keys for the local reader. Never read a progress file."""
    result = {}
    troubleshooting = retries()
    for code in modules:
        result[code] = {}
        for key, task in load(code).groups.items():
            if task.short:
                wrong, nudge = troubleshooting[code, key]
                if wrong == task.short or task.hint == nudge:
                    raise ValueError(f"{code} {key} 请复查错答及针对性提示")
                result[code][key] = {"title": task.title, "short": task.short, "wrong": wrong, "nudge": nudge}
    return result


def practice(code, group=None, answer=False, check=False, hint=False):
    book = load(code)
    prefix = f"python3 study.py drill {code}"
    if not group:
        if answer or check or hint:
            raise ValueError("请指定组号 1–4，或用 30 查看第 30 天复测")
        print(f"{code} · {book.title}")
        for key, item in book.groups.items():
            value = key[1:] if key.startswith("k") else "30"
            label = f"第 {value} 组" if value != "30" else "第 30 天复测"
            print(f"{label}　{item.title}　{prefix} {value}")
        print("先自己作答。加 --hint 看 A 的提示，--check 核对 A，--answer 看本组详解。")
        return
    key = "day30" if group == "30" else f"k{group}"
    item = book.groups[key]
    print(f"{code} · {book.title}　{item.title}")
    if answer:
        print(item.solution)
        print(f"\n返回练习　knowledge-base/{page(code)}#{key}")
        return
    if (hint or check) and not item.short:
        raise ValueError("第 30 天是综合题。请保留完整过程，再用 --answer 核对。")
    print(item.prompt)
    if hint:
        print(f"\n先想一步　{item.hint}")
    if check:
        try:
            response = input("\n核对 A，按题面格式输入，直接回车退出 > ").strip()
        except EOFError:
            return
        if not response:
            return
        if response == item.short:
            print("与参考值一致。再独立做 B，说明改变条件后原方法是否成立。")
        else:
            wrong, nudge = retries()[code, key]
            if response == wrong:
                print("与参考写法不同。试着这样复查。")
                print(nudge)
            else:
                print("与参考写法不同。先核对单位、顺序和格式，再检查中间步骤。")
            print(f"需要提示可运行　{prefix} {group} --hint")
    print(f"\n独立作答后查看详解　{prefix} {group} --answer")


def follow_up(code, seed, task, answer=False, check=False, hint=False):
    original = load(code).groups[f"k{task.group}"]
    prefix = f"python3 study.py vary {code} {seed}"
    print(f"{code} · 第 {task.group} 组 · {original.title} · 变式 {seed}")
    print(task.prompt)
    if hint:
        print(f"\n先想一步　{task.hint}")
    if answer:
        print(f"\n参考值　{task.answer}\n{task.explanation}")
    elif check:
        try:
            response = input("\n按题面格式输入，直接回车退出 > ").strip()
        except EOFError:
            return
        if not response:
            return
        if response == task.answer:
            print("与参考值一致。再解释一处最容易算错的中间步骤。")
        else:
            print(f"与参考写法不同。需要提示可运行　{prefix} --hint")
    if not answer:
        print(f"\n独立作答后看推导　{prefix} --answer")
    print(f"复习原理　python3 study.py drill {code} {task.group}")
    print(f"换一组输入　python3 study.py vary {code} {seed % 9999 + 1}")
