"""Read the same self-checks in Markdown, the local reader and the terminal."""

from html import unescape
from pathlib import Path, PurePosixPath
from urllib.parse import unquote
import re

PAGE = "知识体系补全/随堂自测.md"
LETTERS = "ABC"


def parse_question(block, index):
    """One visible prompt and one collapsed key with feedback in matching order."""
    heading, prompt, choices, summary, key, reasons, review, close = block.strip().split("\n\n")
    prefix = f"### {index} · "
    if (not heading.startswith(prefix) or summary != f"<details>\n<summary>核对第 {index} 题</summary>"
            or not re.fullmatch(r"\*\*答案 [ABC]\*\*", key) or close != "</details>"):
        raise ValueError("检查题号、折叠答案与正确选项")

    def line(raw):
        if not raw.strip() or "\n" in raw or "<" in raw or "`" in raw:
            raise ValueError("题干、选项和讲解应为一行纯文本，特殊符号可用 HTML 实体")
        return unescape(raw.strip())

    def items(text):
        rows = text.splitlines()
        if len(rows) != 3 or not all(row.startswith(f"- {letter}. ") for row, letter in zip(rows, LETTERS)):
            raise ValueError("需要依次列出 A、B、C 三项")
        values = [line(row[5:]) for row in rows]
        if len(set(values)) != 3:
            raise ValueError("选项或讲解重复")
        return values

    link = re.fullmatch(r"\[复习 · ([^\]]+)\]\(\.\./([^)]+\.md(?:#[^)]*)?)\)", review)
    if not link:
        raise ValueError("缺少库内复习入口")
    target = unquote(link[2])
    page = PurePosixPath(target.partition("#")[0])
    if page.is_absolute() or ".." in page.parts or page.parts[0] not in {"books", "topics", "知识体系补全"}:
        raise ValueError("复习入口应指向库内课程")

    return dict(review=line(link[1]), target=target,
                concept=line(heading[len(prefix):]), prompt=line(prompt), options=items(choices),
                answer=LETTERS.index(key[-3]), feedback=items(reasons))


def read_bank(units, path=Path(__file__).resolve().parent / "knowledge-base" / PAGE):
    """Keep question numbers stable for printed references and local review."""
    text = path.read_text(encoding="utf-8")
    bank = {}
    prompts = set()
    for section in re.split(r"(?=^<a id=\"m\d\d\"></a>$)", text, flags=re.M)[1:]:
        anchor, title, body = section.split("\n", 2)
        code = anchor.split('"')[1].upper()
        if code not in units or title != f"## {code} {units[code].title}" or code in bank:
            raise ValueError(f"请核对自测标题和模块编号 {code}")
        body, link, _ = body.partition(f"\n[回到 {code}]")
        blocks = re.split(r"(?=^### )", body.strip(), flags=re.M)[1:]
        if not link or len(blocks) != 3:
            raise ValueError(f"{code} 需要三道题和返回入口")
        bank[code] = []
        for index, block in enumerate(blocks, 1):
            try:
                question = parse_question(block, index)
            except ValueError as exc:
                raise ValueError(f"{code} 自测第 {index} 题格式错误，{exc}") from None
            if question["prompt"] in prompts:
                raise ValueError(f"{code} 自测第 {index} 题与其他题目重复")
            prompts.add(question["prompt"])
            bank[code].append(question)
    missing = sorted(code for code in units if code.startswith("M") and code not in bank)
    if missing:
        raise ValueError("缺少模块自测 " + "、".join(missing))
    return bank


def practice(code, questions):
    print(f"{code} 随堂自测 · 输入 A、B 或 C，输入 q 退出。自测不写入学习记录。")
    missed = []
    for i, item in enumerate(questions, 1):
        print(f"\n第 {i} 题 · {item['concept']}\n{item['prompt']}")
        for letter, choice in zip(LETTERS, item["options"]):
            print(f"  {letter}. {choice}")
        while True:
            try:
                choice = input("你的选择 > ").strip().upper()
            except (EOFError, KeyboardInterrupt):
                choice = "Q"
            if choice == "Q":
                print("\n本轮结束。")
                return
            if len(choice) == 1 and choice in LETTERS:
                break
            print("请输入 A、B、C 或 q。")
        picked = LETTERS.index(choice)
        right = item["answer"]
        if picked != right:
            missed.append(item["concept"])
            print("再想一步  " + item["feedback"][picked])
            print(f"复习 · {item['review']}  knowledge-base/{item['target']}")
        print(f"答案 {LETTERS[right]}  " + item['feedback'][right])
    print(f"\n答对 {len(questions) - len(missed)}/{len(questions)}")
    if missed:
        print("回看 " + "、".join(missed) + f"  knowledge-base/知识体系补全/30模块核心路线.md#{code.lower()}")
    print(f"换一道完整案例  knowledge-base/知识体系补全/{code}.md")
