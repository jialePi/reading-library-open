"""精练后的变式。题号只决定纸上的输入，每个模块另有一种对照算法。"""

from . import Variant

import getopt
import random
from bisect import bisect_left, bisect_right
from string import ascii_uppercase


def _csv(items):
    return ",".join(map(str, items))


def _list(items):
    return "、".join(map(str, items)) or "无"


def _inserts(seed):
    rng = random.Random(seed)
    n = rng.randint(6, 9)
    start = rng.randrange(n - 3)
    end = start + rng.randint(2, 4)
    goal = rng.randrange(start, end)
    first = (start, end, rng.randint(0, n))
    n2 = n + end - start
    left = rng.randrange(n2)
    second = (left, rng.randint(left + 1, n2), rng.randint(0, n2))
    return ascii_uppercase[:n], goal, (first, second)


def m01(seed):
    data, goal, steps = _inserts(seed)
    positions = [goal]
    size = len(data)
    operations, trace = [], []
    for number, (a, b, p) in enumerate(steps, 1):
        operations.append(f"第 {number} 次复制 [{a},{b})，插在下标 {p} 前。")
        originals = [i if i < p else i + b - a for i in positions]
        copies = [p + i - a for i in positions if a <= i < b]
        positions = sorted(originals + copies)
        move = "在末尾追加" if p == size else f"从下标 {p} 起向右移 {b - a} 格"
        size += b - a
        trace.append(
            f"第 {number} 次{move}，原有的 {data[goal]} 现在位于 {_list(originals)}。"
            + (f"副本中的 {data[goal]} 位于 {_list(copies)}。" if copies else "这次复制区间没选中它。")
        )
    return Variant(
        group=4,
        prompt=(
            f"初始字节依次为 {data}，一个字母占一格，下标从 0 起。每次先从当时的数组取副本，再插入，"
            "保留原有内容。区间含左不含右，插在下标等于当前长度的位置表示追加。\n"
            + "\n".join(operations)
            + f"\n最后 {data[goal]} 共出现几次，第一次和最后一次出现的下标各是多少？"
            "依次填三个整数，用英文逗号分隔，不加空格。"
        ),
        hint="每次分开追踪两件事，旧字节会移到哪里，副本里同一个字节距插入点多远。",
        answer=_csv([len(positions), positions[0], positions[-1]]),
        explanation=(
            f"{data[goal]} 起初在下标 {goal}。旧下标恰好等于插入点也会右移。"
            "副本内的偏移用本次移动前的下标减去区间左端。\n"
            + "\n".join(trace)
            + f"\n合起来按下标排列为 {_list(positions)}，共 {len(positions)} 处，取首尾即可。"
        ),
    )


def _accesses(seed):
    rng = random.Random(seed)
    a, b, c, d = rng.sample("123456789", 4)
    requests = [("W", a), ("R", b)]
    if rng.randrange(2):
        requests.append(("R", a))
    requests.append((rng.choice("RW"), c))
    requests.append(("R", rng.choice((a, b))))
    for _ in range(rng.randint(3, 5)):
        requests.append((rng.choice("RW"), rng.choice((a, b, c, d))))
    return requests


def _traffic(requests, clean_first):
    queue, dirty = [], set()
    reads, writes, evictions = [], [], []
    for op, block in requests:
        if block in queue:
            queue.remove(block)
        else:
            reads.append(block)
            if len(queue) == 2:
                victim = queue[0]
                if clean_first and victim in dirty and queue[1] not in dirty:
                    victim = queue[1]
                evictions.append(victim)
                queue.remove(victim)
                if victim in dirty:
                    dirty.remove(victim)
                    writes.append(victim)
        queue.append(block)
        if op == "W":
            dirty.add(block)
    flush = sorted(dirty)
    cost = 2 * len(reads) + 5 * (len(writes) + len(flush))
    detail = (
        f"依次读入 {_list(reads)}，淘汰 {_list(evictions)}，其中写回 {_list(writes)}。最后清刷 {_list(flush)}。"
        f"成本为 2×{len(reads)} + 5×({len(writes)}+{len(flush)}) = {cost}。"
    )
    return cost, detail


def m13(seed):
    requests = _accesses(seed)
    stream = " ".join(op + block for op, block in requests)
    first, trace_a = _traffic(requests, False)
    second, trace_b = _traffic(requests, True)
    if first == second:
        verdict = "总成本相同，还要分开核对读入、淘汰写回和最后清刷。"
    else:
        verdict = f"这次{'甲' if first < second else '乙'}节省 {abs(first - second)}。换访问顺序要重算。"
    return Variant(
        group=3,
        prompt=(
            f"两格空缓存，依次执行 {stream}。\n"
            "R 读、W 改一部分，数字是块号。缺块时不论读写都要调入旧块，每次访问都刷新次序。"
            "修改后为脏，读命中不会洗掉脏标记。缺块又满时甲淘汰最久没用的块，乙优先淘汰干净块，"
            "同类中淘汰最久没用的。淘汰脏块才写回，结束再清刷剩余脏块。\n"
            "每读入一块花 2，每写回一块花 5，除此不计成本。填甲、乙的总成本，两个整数用英文逗号分隔，不加空格。"
        ),
        hint="分别画两条从最旧到最新的队列，每次腾位先记被换出的块是否带脏标记。",
        answer=_csv([first, second]),
        explanation=f"甲{trace_a}\n乙{trace_b}\n{verdict}",
    )


def _arguments(seed):
    rng = random.Random(seed)
    args = []
    for _ in range(rng.randint(1, 3)):
        args.append("-" + "v" * rng.randrange(3) + "k")
        key = rng.choice(["lake", "--", "-v", "v", "oak"])
        if rng.randrange(2):
            args[-1] += key
        else:
            args.append(key)
        if rng.randrange(2):
            args.append(rng.choice(["-v", "-vv"]))
    if rng.randrange(2):
        args.append("--")
    args.append(rng.choice(["north", "river bank"]))
    args.extend(rng.sample(["west", "-v", "--", "east hall", "-k"], rng.randint(1, 3)))
    return args


def m14(seed):
    args = _arguments(seed)
    display = " ".join(f'"{s}"' if " " in s else s for s in args)
    verbose = 0
    keys, taken = [], []
    index = 0
    while index < len(args) and args[index].startswith("-"):
        token = args[index]
        index += 1
        if token == "--":
            reason = "遇到独立的终止标记，丢掉它并停止。"
            break
        flags, marker, value = token[1:].partition("k")
        verbose += len(flags)
        if marker:
            if not value:
                value = args[index]
                index += 1
                taken.append(f"{token} 取下个参数 {value}")
            else:
                taken.append(f"{token} 从自身取 {value}")
            keys.append(value)
    else:
        reason = "遇到第一个普通参数就停止，保留它和后面的全部参数。"
    return Variant(
        group=2,
        prompt=(
            "Bash 命令按 getopts 规则从左到右读短选项。计数初始为零，每个 v 加一。"
            "k 取当前参数剩余的全部字符作键，若无剩余就取下一个完整参数，后一次键覆盖前一次。"
            "选项可以合写。正在寻找下一个选项时，遇到 -- 就消耗它并停止，遇到普通参数就原地停止。"
            "双引号包住的文字算一个参数。\n"
            f"lookup {display}\n"
            "依次填 v 的次数、最终键原文和剩余参数个数。用英文逗号分隔，不加引号或空格。"
        ),
        hint="先在每个 k 后圈出它占用的值，再检查剩下的 v 和两个连字符各自扮演什么角色。",
        answer=_csv([verbose, keys[-1], len(args) - index]),
        explanation=(
            f"{_list(taken)}，最后留下 {keys[-1]}。作为值的字符和参数不再当选项读。"
            f"独立生效的 v 共 {verbose} 次。{reason}\n"
            f"剩余参数依次是 {_list(args[index:])}，共 {len(args) - index} 个。"
        ),
    )


def _timing(seed):
    rng = random.Random(seed)
    offset = rng.randint(-7, 7)
    rows = []
    for start in (10, 40):
        incoming = start + offset + rng.randint(0, 8)
        sent = incoming + rng.randint(1, 4)
        end = sent - offset + rng.randint(0, 8)
        rows.append((start, incoming, sent, end))
    return rows, 70, 70 + offset + rng.randint(0, 13), rng.randint(3, 11)


def m15(seed):
    rows, start, received, deadline = _timing(seed)
    bounds = [(c - d, b - a) for a, b, c, d in rows]
    low = max(lo for lo, _ in bounds)
    high = min(hi for _, hi in bounds)
    raw = received - start
    upper = min(raw, high)
    fastest, slowest = raw - upper, raw - low
    if slowest <= deadline:
        label, reason = "Y", "最慢也没超过时限。"
    elif fastest > deadline:
        label, reason = "N", "最快也超过时限。"
    else:
        label, reason = "U", "两端各有一个可行例子，一个按时，一个迟到。"
    cap = "这条约束收紧了上界。" if upper < high else "这条约束没有进一步收紧上界。"
    return Variant(
        group=4,
        prompt=(
            "A、B 两钟等速，偏移量 θ 为 B 减 A，数值精确。每段传递时间非负。"
            "两次校时按 A 发、B 收、B 回、A 收记时，单位均为毫秒。\n"
            f"第一次 ({_csv(rows[0])})，第二次 ({_csv(rows[1])})。\n"
            f"字幕在 A 的 {start} 生成，B 的 {received} 收齐。用时不超过 {deadline} 就算按时。"
            "填最短用时、最长用时和判断。一定按时填 Y，一定迟到填 N，两者都有可能填 U。"
            "前两项为整数，三项用英文逗号分隔，不加空格。"
        ),
        hint="把 B 的读数换成 A 钟时间，除了两次校时，还要让字幕自己的用时非负。",
        answer=_csv([fastest, slowest, label]),
        explanation=(
            "每次用 B 回减 A 收作 θ 的下界，B 收减 A 发作上界。两次分别得到 "
            f"[{_csv(bounds[0])}] 和 [{_csv(bounds[1])}]，交集为 [{low},{high}]。\n"
            f"字幕用时为 {raw} − θ，所以 θ 至多为 {raw}。{cap}"
            f"取 θ 为 {upper} 时最快，用 {fastest} 毫秒。取 {low} 时最慢，用 {slowest} 毫秒。"
            f"对照 {deadline} 毫秒，{reason}"
        ),
    )


def _history(seed):
    rng = random.Random(seed)
    work = rng.randint(8, 14)
    days = [1] + sorted(rng.sample(range(2, 14), 4))
    arrival = [1] + rng.sample(range(2, 6), 4)
    records = []
    for rev in range(1, 6):
        seen = days[arrival.index(rev)]
        if rev == 1:
            period = (1, work + 1)
        else:
            period = rng.choice([
                (2, work), (work, work + 4), (work - 2, work + 3),
                (work + 1, work + 4), None,
            ])
        records.append((rev, seen, period))
    return records, work, (rng.choice(days[1:3]), rng.choice(days[3:]))


def _period_text(period):
    return "作废" if period is None else f"[{_csv(period)})"


def m16(seed):
    records, work, cuts = _history(seed)
    table = "\n".join(
        f"第 {rev} 版，第 {seen} 天收到，{_period_text(period)}" for rev, seen, period in records
    )
    answer, trace = [], []
    for cut in cuts:
        visible = [record for record in records if record[1] <= cut]
        rev, _, period = max(visible, key=lambda record: record[0])
        ok = period is not None and period[0] <= work < period[1]
        answer.extend((rev, "Y" if ok else "N"))
        if period is None:
            why = "整张证书作废，不能退回旧版本。"
        elif work < period[0]:
            why = f"第 {work} 天还没到有效期起点 {period[0]}。"
        elif not ok:
            why = f"到第 {period[1]} 天就已失效，第 {work} 天不在有效期内。"
        else:
            why = f"第 {work} 天落在 {_period_text(period)} 内，可以上岗。"
        versions = _list(r[0] for r in visible)
        trace.append(f"截至第 {cut} 天，已知版本有 {versions}。最高为 {rev}，{why}")
    return Variant(
        group=2,
        prompt=(
            f"同一张证书有五版，日期按天编号。\n{table}\n"
            f"在第 {cuts[0]} 天和第 {cuts[1]} 天结束时各查一次，判断能否在第 {work} 天凭它上岗。"
            "只能用当时已经收到的最高版本，含当天收到的。若最高版写作废，整张证书无效，更高版本可恢复。有效期含左不含右。\n"
            "每次先填版本号，能上岗再填 Y，否则填 N。两次共四项，用英文逗号分隔，不加空格。"
        ),
        hint="两次查的是同一个班次，先各自截断收件记录，再看最高版本写了什么。",
        answer=_csv(answer),
        explanation="\n".join(trace) + "\n收到日只决定能否看到这一版，晚收到的低版本不能覆盖高版本。",
    )


def _slices(seed):
    rng = random.Random(seed)
    text = "".join(rng.sample("Aé河🌙Bk", 6))
    edges = [0]
    for ch in text:
        edges.append(edges[-1] + len(ch.encode("utf-8")))
    inside = rng.choice(sorted(set(range(edges[-1])) - set(edges)))
    a, b, c, d = sorted(rng.sample(edges, 4))
    tail = (edges[-1], edges[-1] + 1) if rng.randrange(2) else (c, a)
    queries = [(a, c), (b, d), (a, a), (inside, inside), tail]
    if rng.randrange(2):
        queries[1] = (0, inside)
    rng.shuffle(queries)
    return text, edges, queries


def m17(seed):
    text, edges, queries = _slices(seed)
    display = "、".join(f"{a}..{b}" for a, b in queries)
    answer, trace = [], []
    for a, b in queries:
        if a > b:
            reason = "起点比终点大"
        elif b > edges[-1]:
            reason = "终点超过字节总长"
        elif a not in edges or b not in edges:
            reason = "端点落在标量内部"
        else:
            count = edges.index(b) - edges.index(a)
            answer.append(count)
            trace.append(f"{a}..{b} 跨过 {count} 个标量。")
            continue
        answer.append("N")
        trace.append(f"{a}..{b} 的{reason}，填 N。")
    return Variant(
        group=1,
        prompt=(
            f"Rust 字符串为“{text}”。字母 A、B、k 各占 1 字节，é 占 2 字节，河占 3 字节，🌙 占 4 字节，"
            "每个都恰好是一个 Unicode 标量。\n"
            "依次用 s.get(a..b) 尝试下列半开字节区间，下标从 0 起。起点不能大于终点，"
            "两个端点都必须是合法边界，开头和末尾也算边界。\n"
            f"{display}\n"
            "成功时填切片中的标量个数，失败填 N。按顺序填五项，用英文逗号分隔，不加空格。"
        ),
        hint="在每个标量两侧写下累计字节数。即使两个端点相等，也要先核实它们能不能切。",
        answer=_csv(answer),
        explanation=(
            f"从左到右，字节边界是 {_list(edges)}。在这串边界中相距几步，就跨过几个标量。\n"
            + "\n".join(trace)
        ),
    )


def _scores(seed):
    rng = random.Random(seed)
    levels = sorted(rng.sample(range(68, 96), rng.randint(3, 5)))
    data = levels + rng.choices(levels, k=9 - len(levels))
    data.sort(reverse=True)
    bounds = sorted(rng.sample(levels + [levels[0]-2, levels[-1]+2, rng.randint(65, 99)], 2))
    return data, bounds[0], bounds[1]


def m18(seed):
    scores, lo, hi = _scores(seed)
    # 取负得到升序，闭区间的两个端点也随之对换。
    neg = [-s for s in scores]
    left = bisect_left(neg, -hi)
    right = bisect_right(neg, -lo)
    inside = scores[left:right]
    if inside:
        case = f"截出的分数为 {_list(inside)}，重复的分数各占一个位置。"
    else:
        case = "两条边界重合，没有符合要求的分数。空段的位置也要保留。"
    return Variant(
        group=3,
        prompt=(
            f"分数按降序存放为 {_csv(scores)}，下标从 0 起。用 C++ 的降序比较规则查闭区间 [{lo},{hi}]。\n"
            "左边界用最高允许分数的 lower_bound，找第一项不高于它的位置。"
            "右边界用最低允许分数的 upper_bound，找第一项严格低于它的位置。"
            "找不到就用数组长度。两边界之间含左不含右。\n"
            "填左边界、右边界、命中的人数，三个整数用英文逗号分隔，不加空格。"
        ),
        hint="一条线放在所有超出上限的分数之后，另一条线必须越过所有刚好压在下限的分数。",
        answer=_csv([left, right, right - left]),
        explanation=(
            f"严格高于 {hi} 的有 {left} 项，所以左边界是 {left}。"
            f"大于或等于 {lo} 的有 {right} 项，所以右边界是 {right}。\n"
            f"{case}人数为 {right} − {left} = {right - left}。"
        ),
    )


def _instructions(seed):
    rng = random.Random(seed)
    names = "abcdefg"
    reads = ["", ""]
    for i in range(2, len(names)):
        reads.append(names[i-1] + rng.choice(names[:i-1]))
    return list(zip(names, reads))


def m19(seed):
    code = _instructions(seed)
    listing = ["1  a = 输入甲", "2  b = 输入乙"]
    for i, (name, uses) in enumerate(code[2:], 3):
        listing.append(f"{i}  {name} = {uses[0]} - {uses[1]}")
    listing.append("8  返回 g")
    live = {"g"}
    after = []
    for name, uses in reversed(code):
        after.append("".join(sorted(live)))
        live.remove(name)
        live.update(uses)
    after.reverse()
    sizes = list(map(len, after))
    peak = max(sizes)
    lines = [i for i, n in enumerate(sizes, 1) if n == peak]
    return Variant(
        group=4,
        prompt=(
            "下面的程序按行执行，每个字母是一个只赋值一次的临时名。每行先读齐再写结果，输入本身不占寄存器。"
            "某一行执行完后，已经写出且以后仍会读取的临时名叫作活跃名。重复读取同一个名字只算一份，返回也算读取。\n"
            + "\n".join(listing)
            + "\n依次填各行执行后的最大活跃名个数、最早达到这个数的行号。两个整数用英文逗号分隔，不加空格。"
        ),
        hint="从返回往前走，每跨过一行就划去该行写出的名字，补入该行读取的名字。",
        answer=_csv([peak, lines[0]]),
        explanation=(
            "返回前需要 g。逆推到前面各行，再转回原顺序。"
            f"第 1 到 7 行执行后的活跃名集合依次为 {_list(after)}，第 8 行后为空。\n"
            f"个数依次为 {_list(sizes + [0])}。峰值 {peak} 出现在第 {_list(lines)} 行，最早是第 {lines[0]} 行。"
            "某个名字刚被读过，也可能还要留给后面的行。"
        ),
    )


def _ranges(seed):
    rng = random.Random(seed)
    a, b, c, d, e, f = sorted(rng.sample(range(13), 6))
    shapes = [
        [(a, c), (c, d), (e, f)],
        [(a, e), (b, c), (d, f)],
        [(a, d), (b, c), (d, f)],
        [(a, b), (c, d), (e, f)],
        [(a, d), (b, e), (c, f)],
        [(a, f), (b, c), (c, d), (d, e)],
    ]
    spans = rng.choice(shapes)
    rng.shuffle(spans)
    return spans


def _merge(spans, variant):
    out = []
    clue = ""
    ordered = spans if variant == "Z" else sorted(spans)
    for left, right in ordered:
        if out:
            old_left, old_right = out[-1]
            joined = left < old_right if variant == "X" else left <= old_right
            if not clue:
                if variant == "X" and left == old_right:
                    clue = f"在 {left} 相接时另开一段，"
                elif variant == "Y" and right < old_right:
                    clue = f"把终点 {old_right} 缩到了 {right}，"
                elif variant == "Z" and left < old_left:
                    clue = f"读到起点 {left} 时仍保留左端 {old_left}，"
            if joined:
                out[-1] = (old_left, right if variant == "Y" else max(old_right, right))
                continue
        out.append((left, right))
    return out, clue


def _format_spans(spans):
    return "、".join(f"[{a},{b})" for a, b in spans)


def m21(seed):
    spans = _ranges(seed)
    base, _ = _merge(spans, "")
    detected = []
    trace = [f"基线按起点排序后处理 {_format_spans(sorted(spans))}，得到 {_format_spans(base)}。"]
    for label in "XYZ":
        result, clue = _merge(spans, label)
        if result != base:
            detected.append(label)
        verdict = "与基线不同" if result != base else "与基线一致"
        trace.append(f"{label} {clue}得到 {_format_spans(result)}，{verdict}。")
    return Variant(
        group=3,
        prompt=(
            f"用 {_format_spans(spans)} 测试区间合并，各段含左不含右。\n"
            "基线按起点升序。依次读每一段，若已有输出且新起点不大于末段终点，就保留末段起点、用两终点较大者更新末段终点。否则追加新段。\n"
            "三个错误版本各只改一处。X 将不大于改成严格小于。Y 更新末段时直接采用新段终点。Z 跳过排序。\n"
            "比较完整有序列表。哪些版本的结果与基线不同？按 XYZ 顺序连续填写相应大写字母，都相同则填 N。"
        ),
        hint="分别标出首尾相接、整段被包含和起点逆序的地方。最后要比较实际输出，不能只看中途分支。",
        answer="".join(detected) or "N",
        explanation=(
            "\n".join(trace)
            + "\n按完整列表判定，即使覆盖的分钟数相同，分段不同也算检出。"
        ),
    )


def _branches(seed):
    rng = random.Random(seed)
    left = "BCDE"[:rng.randint(2, 4)]
    right = "FGHIJ"[:rng.randint(3, 5)]
    merged = rng.randrange(1, len(right) + 1)
    tip = rng.choice("MN")
    swapped = rng.choice((False, True))
    return left, right, merged, tip, swapped


def _ancestors(parents, start):
    seen, todo = set(), [start]
    while todo:
        node = todo.pop()
        if node not in seen:
            seen.add(node)
            todo.extend(parents[node])
    return seen


def m27(seed):
    left, right, merged, tip, swapped = _branches(seed)
    parents = {"A": ""}
    for branch in (left, right):
        parents.update(zip(branch, "A" + branch[:-1]))
    parents["M"] = left[-1] + right[merged-1]
    parents["N"] = "M"
    x, y = (right[-1], tip) if swapped else (tip, right[-1])
    one = _ancestors(parents, x)
    two = _ancestors(parents, y)
    common = one & two
    base, = [v for v in common if not any(v in parents[u] for u in common)]
    only_x, only_y = sorted(one - two), sorted(two - one)
    count = len(only_x) + len(only_y)
    into_m = _list(parents["M"])
    after = "再由 M 产生 N。" if tip == "N" else ""
    return Variant(
        group=2,
        prompt=(
            "Git 提交图以 A 为根。两条线各从 A 起，相邻字母中前者是后者的父提交。\n"
            f"第一条 A → {' → '.join(left)}\n第二条 A → {' → '.join(right)}\n"
            f"M 的两个直接父提交依次是 {into_m}。{after}没有其他父边。\n"
            "可达集合从自身沿所有父边回溯，包含自己。两点日志只数右端独有的提交，三点日志数双方各自独有的提交。"
            "最佳共同祖先是这样的共同祖先，没有别的共同祖先能沿父边走到它。\n"
            f"依次填 git log {x}..{y} 的提交数、git log {x}...{y} 的提交数、最佳共同祖先的字母。"
            "两个整数和一个大写字母用英文逗号分隔，不加空格。"
        ),
        hint="给两端各写一份可达名单，遇到 M 要沿两个父提交往回走，重复的字母只登记一次。",
        answer=_csv([len(only_y), count, base]),
        explanation=(
            f"{x} 可达 {_list(sorted(one))}。{y} 可达 {_list(sorted(two))}。\n"
            f"共同可达 {_list(sorted(common))}，其中最靠后的 {base} 能沿父边走到其余共同祖先。\n"
            f"{x} 独有项为 {_list(only_x)}，{y} 独有项为 {_list(only_y)}。"
            f"两点只数右侧的 {len(only_y)} 项，三点合计 {len(only_x)} + {len(only_y)} = {count} 项。"
        ),
    )


BANK = {
    "M01": m01,
    "M13": m13,
    "M14": m14,
    "M15": m15,
    "M16": m16,
    "M17": m17,
    "M18": m18,
    "M19": m19,
    "M21": m21,
    "M27": m27,
}


def _direct_cost(requests, clean_first):
    """用上次访问的步号选牺牲块，命中时只改时间和脏标记。"""
    cache = {}
    cost = 0
    for step, (mode, block) in enumerate(requests):
        if block not in cache:
            cost += 2
            if len(cache) == 2:
                victim = min(cache, key=lambda k: (clean_first and cache[k][1], cache[k][0]))
                _, modified = cache.pop(victim)
                cost += 5 * modified
        dirty = cache.get(block, (-1, False))[1]
        cache[block] = step, dirty or mode == "W"
    return cost + 5 * sum(state for _, state in cache.values())


def _direct_slice(data, a, b):
    """前缀不能解码，就说明端点切开了一个标量。"""
    if not 0 <= a <= b <= len(data):
        return "N"
    try:
        return len(data[:b].decode()) - len(data[:a].decode())
    except UnicodeDecodeError:
        return "N"


def _direct_merge(spans):
    occupied = {minute for a, b in spans for minute in range(a, b)}
    starts = sorted(t for t in occupied if t-1 not in occupied)
    ends = sorted(t+1 for t in occupied if t+1 not in occupied)
    correct = list(zip(starts, ends))
    detected = ""
    for variant in "XYZ":
        items = sorted(spans) if variant != "Z" else spans
        cuts = [0]
        for i in range(1, len(items)):
            # X 和 Z 只在越过所有前段的右端时分组，X 把相接也分开。
            # Y 每步留下的右端恰好是刚处理的那一段的右端。
            frontier = max(end for _, end in items[:i])
            if variant == "Y":
                frontier = items[i-1][1]
            if items[i][0] > frontier or (variant == "X" and items[i][0] == frontier):
                cuts.append(i)
        cuts.append(len(items))
        blocks = []
        for i, j in zip(cuts, cuts[1:]):
            end = items[j-1][1] if variant == "Y" else max(r for _, r in items[i:j])
            blocks.append((items[i][0], end))
        if blocks != correct:
            detected += variant
    return detected or "N"


def _references(seed):
    """逐题用不同方式从输入直接求解。"""
    data, goal, inserts = _inserts(seed)
    ch = data[goal]
    for a, b, p in inserts:
        data = data[:p] + data[a:b] + data[p:]
    yield "M01", _csv([data.count(ch), data.index(ch), data.rindex(ch)])

    stream = _accesses(seed)
    yield "M13", _csv(_direct_cost(stream, clean) for clean in (False, True))

    flags, rest = getopt.getopt(_arguments(seed), "vk:")
    keys = [val for flag, val in flags if flag == "-k"]
    yield "M14", _csv([len(flags) - len(keys), keys[-1], len(rest)])

    rows, sent, arrived, limit = _timing(seed)
    # 偏移绝对值最多 7，校时传输各至多 8。端点为整数，枚举覆盖两个极值。
    possible = [arrived - theta - sent for theta in range(-15, 16)
                if arrived - theta >= sent
                and all(a <= b-theta <= c-theta <= d for a, b, c, d in rows)]
    timely = sum(t <= limit for t in possible)
    verdict = "Y" if timely == len(possible) else "N" if not timely else "U"
    yield "M15", _csv([min(possible), max(possible), verdict])

    records, job, cuts = _history(seed)
    snapshot = []
    version, allowed = 0, set()
    for rev, day, period in sorted(records, key=lambda row: row[1]):
        if rev > version:
            version = rev
            allowed = set(range(*period)) if period else set()
        if day in cuts:
            snapshot.extend((version, "Y" if job in allowed else "N"))
    yield "M16", _csv(snapshot)

    text, _, queries = _slices(seed)
    yield "M17", _csv(_direct_slice(text.encode(), a, b) for a, b in queries)

    scores, lo, hi = _scores(seed)
    yield "M18", _csv([sum(s > hi for s in scores), sum(s >= lo for s in scores),
                      sum(lo <= s <= hi for s in scores)])

    code = _instructions(seed)
    reads = [used for _, used in code] + ["g"]
    active = [sum(any(name in names for names in reads[i:]) for name, _ in code[:i])
              for i in range(1, len(reads)+1)]
    yield "M19", _csv([max(active), active.index(max(active)) + 1])

    yield "M21", _direct_merge(_ranges(seed))

    left, right, merged, tip, swapped = _branches(seed)
    first = len(left) + (2 if tip == "N" else 1)
    second = len(right) - merged
    yield "M27", _csv([first if swapped else second, first + second, right[merged-1]])


def check():
    seen = {code: set() for code in BANK}
    for seed in range(1, 193):
        for code, expected in _references(seed):
            actual = BANK[code](seed).answer
            assert actual == expected, (code, seed, actual, expected)
            seen[code].add(actual)
    assert {s.split(",")[0] for s in seen["M01"]} == {"2", "3", "4"}
    assert any(a == b for a, b in (s.split(",") for s in seen["M13"]))
    assert any(",--," in s for s in seen["M14"])
    assert {s[-1] for s in seen["M15"]} == {"Y", "N", "U"}
    assert any(s.split(",")[1] != s[-1] for s in seen["M16"])
    assert all("N" in s and "0" in s for s in seen["M17"])
    assert any(s.endswith(",0") for s in seen["M18"])
    assert len({s.split(",")[0] for s in seen["M19"]}) >= 3
    assert {"N", "XYZ"} <= seen["M21"]
    assert any(s.startswith("0,") for s in seen["M27"])
