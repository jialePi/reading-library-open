from . import Variant

from fractions import Fraction
from itertools import combinations, product
import random


def _csv(*numbers):
    return ",".join(map(str, numbers))


def _listing(items):
    return "、".join(map(str, sorted(items))) or "无"


def _photo(seed):
    rng = random.Random(seed)
    small_hits = rng.randint(55, 75)
    large_hits = rng.randint(7, 14)
    size = rng.randint(3, 7)
    sacrifice = rng.randint(2, 5)
    # 在原样和调满五档的带宽附近选一个限额，保证至少有一档可行。
    high = (80 - small_hits) * 4 + (20 - large_hits) * size * 8
    low = high - 5 * (8 * size - 4 * sacrifice)
    limit = rng.randrange(low, high + 8, 4)
    return small_hits, large_hits, size, sacrifice, limit


def m04(seed):
    small, large, size, cost, limit = _photo(seed)
    initial = (80 - small) * 4 + (20 - large) * size * 8
    saving = size * 8 - cost * 4
    steps = max(0, (initial - limit + saving - 1) // saving)
    used = initial - steps * saving
    hits = small + large - steps * (cost - 1)
    if steps:
        boundary = f"{steps - 1} 档仍需 {used + saving} Mbps，{steps} 档降至 {used} Mbps，首次达标。"
    else:
        boundary = f"原带宽已不超过 {limit} Mbps，保持 0 档即可。"
    return Variant(
        group=2,
        prompt=(
            f"图库每秒收到 80 次小图和 20 次大图请求，0 档各命中 {small}、{large} 次。"
            f"小图每张 0.5 MB，大图每张 {size} MB。未命中就单独取完整文件，1 MB 每秒等于 8 Mbps，无额外开销。\n"
            f"可选 0 至 5 档，档位取整数。每升一档，每秒大图多命中 1 次，小图少命中 {cost} 次。"
            f"回源带宽不得超过 {limit} Mbps。\n"
            "依次填最低可用档位、该档每秒总命中次数。用半角整数和英文逗号，不加空格。"
        ),
        hint="先把两种未命中各折成 Mbps，再算每升一档的净节省。",
        answer=_csv(steps, hits),
        explanation=(
            f"原来每秒漏掉 {80 - small} 张小图和 {20 - large} 张大图，"
            f"共 {80 - small}×4 + {20 - large}×{8 * size} = {initial} Mbps。"
            f"每档少取一张大图，多取 {cost} 张小图，净省 {saving} Mbps。{boundary}\n"
            f"此时小图命中 {small - steps * cost} 次，大图命中 {large + steps} 次，共 {hits} 次。"
            f"每升一档，命中次数减少 {cost - 1}，大图节省的字节却更多。"
        ),
    )


def _replicas(seed):
    rng = random.Random(seed)

    def snapshot():
        floor = rng.randint(1, 4)
        extra = set(rng.sample(range(floor + 2, 10), rng.randint(2, 4)))
        return floor, extra

    return snapshot(), snapshot(), rng.randint(1, 9)


def m20(seed):
    (a, left), (b, right), late = _replicas(seed)
    start = floor = max(a, b)
    pending = {i for i in left | right if i > floor}
    initial = _listing(pending)
    while floor + 1 in pending:
        floor += 1
        pending.remove(floor)
    advance = f"连续推进到 {floor}" if floor > start else f"没有继续推进，仍停在 {floor}"
    stop = f"缺少 {floor + 1} 的撤销证据" if floor < 9 else "1 到 9 均已撤销"
    if late <= floor:
        reason = "在连续前缀内，拦下"
    elif late in pending:
        reason = "有单独的撤销记录，拦下"
    else:
        reason = "没有撤销证据，放行"
    return Variant(
        group=3,
        prompt=(
            "同一来源的标签编号从 1 到 9，不复用。每份清单用 f 表示 1 到 f 全已撤销，"
            "另列散落的撤销编号，除此以外没有证据。\n"
            f"甲的 f 为 {a}，另有 {_listing(left)}。乙的 f 为 {b}，另有 {_listing(right)}。\n"
            "两份撤销证据取并集，再压成最长连续前缀，前缀外每个已撤销编号各留一条。"
            f"随后收到编号 {late} 的迟到添加，已撤销才拦下。\n"
            "依次填合并后的 f、单留条数、是否拦下（拦填 1，放填 0）。用半角整数和英文逗号，不加空格。"
        ),
        hint="先用较长前缀覆盖旧记录，再逐号向后找第一个缺口。",
        answer=_csv(floor, len(pending), int(late <= floor or late in pending)),
        explanation=(
            f"两份前缀先覆盖到 {start}，范围外的撤销编号去重后为 {initial}。"
            f"从 {start + 1} 开始核对，{advance}，因为{stop}。\n"
            f"仍需单留的编号为 {_listing(pending)}，共 {len(pending)} 条。编号 {late} {reason}。"
            "跳过缺口会误删仍可能有效的添加。"
        ),
    )


def _map_jobs(seed):
    rng = random.Random(seed)
    return (rng.randint(2, 6), rng.randint(3, 8), rng.randint(4, 10),
            rng.randint(3, 9), rng.randint(6, 17), rng.randint(1, 5))


def m22(seed):
    read, project, base, key, city, merge = _map_jobs(seed)
    fixed = read + merge
    branch = project + max(base, key)
    original = fixed + max(branch, city)
    a = fixed + max(branch - 2, city)
    b = fixed + max(branch, city - 4)
    if a == b:
        winner, reason = 0, "两支原本同时完成，只加速一支，另一支仍决定合成起点。"
    elif a < b:
        winner, reason = 1, f"甲更早，整体提前 {original - a} 毫秒，城市查询耗时不变。"
    else:
        winner, reason = 2, f"乙更早，整体提前 {original - b} 毫秒，画图耗时不变。"
    return Variant(
        group=1,
        prompt=(
            f"星图耗时均以毫秒计。解析用 {read}，完成后同时启动投影和城市查询，分别用 {project} 和 {city}。"
            f"投影完就同时画底图和图例，分别用 {base} 和 {key}。两图和城市结果都齐后合成用 {merge}。"
            "资源充足，均尽早开工。\n"
            "甲只让投影少用 2 毫秒，乙只让城市查询少用 4 毫秒，必须二选一。"
            "依次填原总耗时、改后最短总耗时、选择（甲填 1，乙填 2，并列填 0）。用半角整数和英文逗号，不加空格。"
        ),
        hint="投影和城市查询同时开工。先从投影算到两张图都画完，再和城市查询比较。",
        answer=_csv(original, min(a, b), winner),
        explanation=(
            f"解析之后，画图一支用 {project} + {max(base, key)} = {branch} 毫秒。"
            f"与城市的 {city} 毫秒取较大值，再加解析和合成共 {fixed} 毫秒，原耗时 {original}。\n"
            f"甲让两支变为 {branch - 2} 和 {city}，合计 {a}。"
            f"乙让两支变为 {branch} 和 {city - 4}，合计 {b}。{reason}"
        ),
    )


def _review(seed):
    rng = random.Random(seed)
    hit = rng.randrange(60, 100, 5)
    if rng.randrange(8) == 0:
        # 在少量样本中让两类被标记数相等，考查“严格过半”。
        return 100, 100 * (hit // 5), hit, 5
    return 20 * rng.randint(2, 9), 100 * rng.randint(4, 24), hit, rng.randint(2, 10)


def m23(seed):
    missing, complete, hit, false = _review(seed)
    selected = missing * hit // 100
    mistaken = complete * false // 100
    missed = missing - selected
    if selected == mistaken:
        verdict = "恰好一半，不算过半"
    else:
        verdict = "严格过半" if selected > mistaken else "不足一半"
    return Variant(
        group=4,
        prompt=(
            f"复核试验中，每 100 条缺件题录标记 {hit} 条，每 100 条齐全题录误标 {false} 条。"
            f"新一批 {missing + complete} 条，其中 {missing} 条缺件。假设两个条件标记率在这一批精确成立。\n"
            "标记的全部进入清单。依次填误标条数、漏掉的缺件条数、清单中缺件是否严格过半（是填 1，否则填 0）。"
            "用半角整数和英文逗号，不加空格。"
        ),
        hint="把缺件和齐全分别分成标记与未标记两堆，清单只收两堆被标记的题录。",
        answer=_csv(mistaken, missed, int(selected > mistaken)),
        explanation=(
            f"缺件中 {missing}×{hit}% = {selected} 条入单，漏掉 {missing} − {selected} = {missed} 条。"
            f"齐全有 {missing + complete} − {missing} = {complete} 条，误标 {complete}×{false}% = {mistaken} 条。\n"
            f"清单共 {selected + mistaken} 条，缺件占 {selected}/{selected + mistaken}，{verdict}。"
            f"{hit}% 的分母是所有缺件，判断清单构成要换分母。"
        ),
    )


def _paper(seed):
    rng = random.Random(seed)
    origin, width, height = rng.randint(0, 5), rng.randint(4, 7), rng.randint(4, 6)
    spare = rng.randint(0, 20)
    length = origin + width * height + spare
    row, column = rng.randint(2, height - 2), rng.randrange(width)
    maximum = width + spare // (height - 1)
    mode = rng.randrange(4)
    trial = maximum + 1 if mode == 3 else rng.randint(width, maximum)
    observed = origin + row * trial + column + int(mode == 2)
    return length, origin, width, height, row, column, observed


def m24(seed):
    length, origin, width, height, row, column, observed = _paper(seed)
    maximum = (length - origin - width) // (height - 1)
    count = maximum - width + 1
    delta = observed - origin - column
    stride, remainder = divmod(delta, row)
    if remainder:
        answer = 0
        reason = f"除以 {row} 余 {remainder}，没有整数步长。"
    elif stride > maximum:
        answer = 0
        need = origin + (height - 1) * stride + width
        reason = f"推得步长 {stride}，但末行需要纸带长 {need}，超过 {length}。"
    else:
        answer = stride
        reason = f"除以 {row} 恰好得到 {stride}，落在可用范围内，且只有这个步长能命中记录。"
    return Variant(
        group=1,
        prompt=(
            f"纸带共 {length} 格，从 0 编号。点阵图起点在格 {origin}，宽 {width}，高 {height}。"
            "每个点占一格，行内连续，整张图要放得下，末行后不用留空。"
            f"相邻行起点相隔整数 S 格，S 至少为 {width}。\n"
            f"行列从 0 起。另有记录称第 {row} 行第 {column} 列在格 {observed}。"
            "依次填不看记录时可用步长的个数、看记录后唯一相容的步长（无解填 0）。用半角整数和英文逗号，不加空格。"
        ),
        hint="先用末行最后一个点限制 S，再看记录中的点往下跨了几个行间隔。",
        answer=_csv(count, answer),
        explanation=(
            f"末行从格 {origin} + {height - 1}×S 开始，整行放下还需 {width} 格。"
            f"所以 S 最大为 ({length} − {origin} − {width}) 除以 {height - 1} 后向下取整，得到 {maximum}。"
            f"从 {width} 到 {maximum} 共 {count} 种。\n"
            f"记录要求 {row}×S = {observed} − {origin} − {column} = {delta}。{reason}"
        ),
    )


def _cards(seed):
    rng = random.Random(seed)
    x1 = rng.randint(1, 4)
    x2 = rng.randint(x1 + 2, 6)
    x3 = rng.choice([x for x in range(1, 7) if x not in (x1, x2)])
    return x1, rng.randrange(7), x2, rng.randrange(7), x3


def m25(seed):
    x1, y1, x2, y2, x3 = _cards(seed)
    gap = x2 - x1
    change = (y2 - y1) % 7
    possibilities = [gap * step % 7 for step in range(7)]
    step = possibilities.index(change)
    start = (y1 - x1 * step) % 7
    third = (start + x3 * step) % 7
    observation = "两张卡值相同，步幅 0 也允许。" if step == 0 else "要考虑绕圈，普通除法不一定能还原步幅。"
    return Variant(
        group=3,
        prompt=(
            "七格钟面编号 0 至 6，起点和固定步幅都可取这七个整数。"
            "每步沿编号增大的方向走步幅指定的格数，6 后接着数 0。位置 x 的卡值是从起点走 x 步后的格号。\n"
            f"两张可靠的卡分别在位置 {x1}、{x2}，值依次为 {y1}、{y2}。"
            f"依次填起点、步幅、位置 {x3} 的卡值。用半角整数和英文逗号，不加空格。"
        ),
        hint="先消去起点，试哪种步幅走完两个位置之间的间隔，恰好得到所需变化。",
        answer=_csv(start, step, third),
        explanation=(
            f"两个位置相差 {gap} 步，卡值从 {y1} 到 {y2} 的向前变化为 {change}。"
            f"步幅从 0 到 6 逐一代入，变化依次为 {_csv(*possibilities)}。"
            f"只有步幅 {step} 匹配。{observation}\n"
            f"从第一张卡退回，({y1} − {x1}×{step}) 对 7 取余得 {start}。"
            f"再往前走 {x3} 步，({start} + {x3}×{step}) 对 7 取余得 {third}。"
        ),
    )


def _subtitles(seed):
    rng = random.Random(seed)
    publication = rng.randint(2, 7)
    end = publication + rng.randint(2, 4)
    raw = rng.randint(3, 11)
    a, b, c, d = rng.sample(range(-3, 8), 4)
    rules = [
        (0, end, 0, a),
        (0, end, publication, b),
        (0, end, publication + rng.randint(0, 1), c),
        (end, end + 4, end + rng.randint(0, 1), d),
    ]
    times = (publication - 1, publication, publication + 1, end)
    return raw, rules, times


def m26(seed):
    raw, rules, times = _subtitles(seed)
    records = "\n".join(_csv(*row) for row in rules)
    answers, steps = [], []
    for t in times:
        visible = [(p, amount) for lo, hi, p, amount in rules if lo <= t < hi and p <= t]
        if not visible:
            answers.append("N")
            steps.append(f"时刻 {t} 旧区间已结束，新条目还没发布，填 N。")
            continue
        latest = max(p for p, _ in visible)
        choices = [amount for p, amount in visible if p == latest]
        if len(choices) > 1:
            answers.append("X")
            steps.append(f"时刻 {t} 最新发布时刻 {latest} 有两条并列，填 X。")
        else:
            amount = choices[0]
            answers.append(raw - amount)
            steps.append(f"时刻 {t} 取发布于 {latest} 的规则，{raw} − ({amount}) = {raw - amount}。")
    return Variant(
        group=3,
        prompt=(
            f"同频道字幕原偏差均为 {raw} 毫秒。校时表每行依次为区间左端、右端、发布时间、修正量。\n"
            f"{records}\n"
            "回放时只用在该时刻生效且已经发布的规则。左端算，右端不算，发布当刻可用。"
            "从中取最新发布的一条，用原偏差减修正量。无候选填 N，最新并列填 X。\n"
            f"按时刻 {_listing(times)} 的顺序作答。用半角整数或大写字母，英文逗号分隔，不加空格。负数用半角减号，正数不加号。"
        ),
        hint="每个时刻重新筛选，先查区间和发布时间，再看最新时间是否只出现一次。",
        answer=_csv(*answers),
        explanation="\n".join(steps) + f"\n前 3 条的右端都是 {times[-1]}，到这一刻就全部失效，不能沿用上次的结果。",
    )


def _voters(seed):
    rng = random.Random(seed)
    n = rng.randint(4, 9)
    return n, rng.randint(1, 3), rng.randint(1, min(4, n - 1))


def m28(seed):
    n, both, absent = _voters(seed)
    minimum = (n + both) // 2 + 1
    maximum = n - absent
    count = max(0, maximum - minimum + 1)
    overlap = 2 * minimum - n
    if overlap == 2:
        smaller = "少一票时两份名单甚至可以完全错开。"
    else:
        smaller = f"少一票时仅需重合 {overlap - 2} 人，这些人可能全都签了两份。"
    if count:
        result = f"从 {minimum} 至 {maximum} 共有 {count} 种门槛。"
    else:
        result = f"下界 {minimum} 已超过上界 {maximum}，没有兼顾两项的门槛。"
    return Variant(
        group=3,
        prompt=(
            f"同一页有 {n} 位记账人，每份确认单需要至少 q 位不同的人签字，q 在 1 到 {n} 之间。"
            f"至多 {both} 人可能同时签两份冲突页，其他人最多签其中一份。\n"
            f"要求一，两份冲突页绝不可能都凑够票。要求二，另考虑 {absent} 人缺席、其余人全支持同一页时仍能确认。\n"
            "依次填仅按要求一的最小 q、仅按要求二的最大 q、同时满足两项的 q 有几种。用半角整数和英文逗号，不加空格。"
        ),
        hint="先让两份名单尽量少重合，问交集能否全由允许重复签字的人组成，再单算出席人数。",
        answer=_csv(minimum, maximum, count),
        explanation=(
            f"两张各有 q 人的名单从同一批 {n} 人中选，至少重合 2q − {n} 人，负数按 0 算。"
            f"强制交集大于 {both} 人，才能保证至少一位不会重复签字。\n"
            f"取 {minimum} 票，最少重合 {overlap} 人。{smaller}"
            f"缺席后能收 {n} − {absent} = {maximum} 票。{result}"
        ),
    )


def _account(seed):
    rng = random.Random(seed)
    start = 400 * rng.randint(1, 4)
    added = 20 * rng.randint(1, 40)
    direction = rng.choice((-1, 1))
    first = direction * rng.choice((10, 15, 20, 25))
    second = -direction * rng.choice((10, 15, 20, 25))
    before = start * (100 + first) // 100
    end = (before + added) * (100 + second) // 100
    return start, before, added, end


def m29(seed):
    start, before, added, end = _account(seed)
    after = before + added
    left = before * 100 // start
    right = end * 100 // after
    basis_points = left * right - 10000
    net = end - start - added
    return Variant(
        group=2,
        prompt=(
            f"账上期初有 {start} 元。第一段结束有 {before} 元，当即另存入 {added} 元，"
            f"第二段结束时余额为 {end} 元，没有其他存取。\n"
            "时间加权收益率为两段的期末金额与期初金额之比相乘，再减 1。存款后才开始第二段。"
            "1 基点等于 0.01%。合计损益要扣除全部外部投入。\n"
            "依次填时间加权收益率的基点数、合计损益的元数。用半角整数和英文逗号，不写单位和空格。负数用半角减号，正数不写加号。"
        ),
        hint="把追加前后两个金额分别放在第一段的分子和第二段的分母，再单独核算两段各赚赔多少元。",
        answer=_csv(basis_points, net),
        explanation=(
            f"第一段系数为 {before}/{start} = {left}%。第二段从 {before} + {added} = {after} 元开始，"
            f"系数为 {end}/{after} = {right}%。连乘再减 1，折成基点是 {left}×{right} − 10000 = {basis_points}。\n"
            f"合计损益为 {end} − {start} − {added} = {net} 元。分段核算为 {before - start} 元和 {end - after} 元，"
            "合计相同。新增资金只经历第二段。"
        ),
    )


def _timings(seed):
    rng = random.Random(seed)
    values = [rng.randint(1, 5), -rng.randint(1, 5), rng.randint(-5, 5), 0]
    rng.shuffle(values)
    return values


def m30(seed):
    values = _timings(seed)
    observed = sum(values)
    nonzero = [abs(x) for x in values if x]
    totals = [sum(group) for group in product(*[(x, -x) for x in nonzero])]
    factor = 2 ** values.count(0)
    one = sum(t >= observed for t in totals)
    two = sum(abs(t) >= abs(observed) for t in totals)
    return Variant(
        group=2,
        prompt=(
            "四份文档各自独立抛公平硬币决定两个版本的先后。假设版本对每个时段都无影响，也无残留或相互影响。"
            "交换一份的顺序只让该份差值变号。\n"
            f"实测旧减新依次为 {_csv(*values)} 毫秒，四项之和记作 T。"
            "不同分配得到相同数值也各算一次，打平的文档也有两种顺序。\n"
            "依次填实测 T、T 不小于实测值的分配数、T 的绝对值不小于实测绝对值的分配数。"
            "用半角整数和英文逗号，不加空格，负数用半角减号，正数不写加号。"
        ),
        hint="先列非零项所有正负组合的总和，保留并列，最后补回打平文档带来的分配倍数。",
        answer=_csv(observed, one * factor, two * factor),
        explanation=(
            f"实测总和为 {observed}。非零项逐个取正或负，总和从小到大为 {_csv(*sorted(totals))}。"
            f"其中 {one} 项至少为 {observed}，{two} 项的绝对值至少为 {abs(observed)}。\n"
            f"有 {values.count(0)} 份打平，每项对应 {factor} 种分配。两种计数分别是 {one * factor} 和 {two * factor}。"
            f"共 {len(totals)}×{factor} = 16 种，阈值上的并列也要保留。"
        ),
    )


BANK = {
    "M04": m04, "M20": m20, "M22": m22, "M23": m23, "M24": m24,
    "M25": m25, "M26": m26, "M28": m28, "M29": m29, "M30": m30,
}


def _simulate(jobs):
    """每毫秒先确定全部能开工的步骤，再一起走一拍。"""
    waits = ((), (0,), (1,), (1,), (0,), (2, 3, 4))
    remaining = list(jobs)
    elapsed = 0
    while remaining[-1]:
        ready = [i for i in range(6) if remaining[i] and all(not remaining[j] for j in waits[i])]
        for i in ready:
            remaining[i] -= 1
        elapsed += 1
    return elapsed


def _expect(make, seed, *values):
    actual = make(seed).answer
    expected = ",".join(str(v) for v in values)
    if actual != expected:
        raise AssertionError((make.__name__, seed, actual, expected))


def check():
    """用另一种计算复核题面数据，额外确认样本包含关键分支。"""
    covered = set()
    for seed in range(1, 257):
        # M04 把每个未命中的文件放进列表，逐档模拟。
        small, large, size, cost, limit = _photo(seed)
        for level in range(6):
            misses = [4] * (80 - small) + [8 * size] * (20 - large)
            if sum(misses) <= limit:
                _expect(m04, seed, level, 100 - len(misses))
                covered.add(f"档位{level}")
                break
            small -= cost
            large += 1
        else:
            raise AssertionError(("没有可用档位", seed))

        # M20 先把两个前缀完全展开，检查从 1 到每个候选终点的全部证据。
        (a, left), (b, right), late = _replicas(seed)
        removed = set(range(1, a + 1)) | left | set(range(1, b + 1)) | right
        prefix = max(k for k in range(10) if set(range(1, k + 1)) <= removed)
        _expect(m20, seed, prefix, len(removed) - prefix, int(late in removed))
        if prefix == 9:
            covered.add("全部撤销")
        if late in removed and late > prefix:
            covered.add("前缀外拦下")

        # M22 按时钟推进，不直接计算最长路径。
        original = _map_jobs(seed)
        first, second = list(original), list(original)
        first[1] -= 2
        second[4] -= 4
        t1, t2 = _simulate(first), _simulate(second)
        choice = 0 if t1 == t2 else (1 if t1 < t2 else 2)
        _expect(m22, seed, _simulate(original), min(t1, t2), choice)
        covered.add(f"方案{choice}")

        # M23 每 20 条缺件、每 100 条齐全单独分配一次标记，逐条计数。
        missing, complete, hit, false = _review(seed)
        true_points = [i % 20 < hit // 5 for i in range(missing)]
        false_points = [i % 100 < false for i in range(complete)]
        share = Fraction(sum(true_points), sum(true_points) + sum(false_points))
        _expect(m23, seed, sum(false_points), true_points.count(False), int(share > Fraction(1, 2)))
        if 2 * share == 1:
            covered.add("清单恰半")

        # M24 画出每种步长的整张图，先数放得下的，再查指定点。
        length, origin, width, height, row, column, observed = _paper(seed)
        feasible, matched = 0, []
        for stride in range(width, length + 1):
            points = [origin + r * stride + c for r in range(height) for c in range(width)]
            if all(p < length for p in points):
                feasible += 1
                if points[row * width + column] == observed:
                    matched.append(stride)
        _expect(m24, seed, feasible, matched[0] if matched else 0)
        if not matched:
            covered.add("格号不相容")

        # M25 展开全部 49 种钟面轨迹，不预先假定两卡一定能确定唯一答案。
        x1, y1, x2, y2, x3 = _cards(seed)
        matches = []
        for start, step in product(range(7), repeat=2):
            path = [start]
            for _ in range(6):
                path.append((path[-1] + step) % 7)
            if (path[x1], path[x2]) == (y1, y2):
                matches.append((start, step, path[x3]))
        (only,) = matches
        _expect(m25, seed, *only)
        if only[1] == 0:
            covered.add("零步幅")

        # M26 按规则铺开可见时段，逐时刻取排序后的前两条比较。
        raw, rules, times = _subtitles(seed)
        timeline = {t: [] for t in times}
        for lo, hi, published, amount in rules:
            for t in range(max(lo, published), hi):
                if t in timeline:
                    timeline[t].append((published, amount))
        replay = []
        for t in times:
            rows = sorted(timeline[t], reverse=True)
            if not rows:
                replay.append("N")
                covered.add("尚未发布")
            elif len(rows) >= 2 and rows[0][0] == rows[1][0]:
                replay.append("X")
                covered.add("最新并列")
            else:
                replay.append(raw - rows[0][1])
        _expect(m26, seed, *replay)

        # M28 人名互换不影响结论。固定首份名单与缺席者，枚举另一份名单。
        n, both, absent = _voters(seed)
        safe, live = set(), set()
        for q in range(1, n + 1):
            first = set(range(q))
            voters = [set(group) for group in combinations(range(n), q)]
            if all(len(first & group) > both for group in voters):
                safe.add(q)
            if any(group.isdisjoint(range(absent)) for group in voters):
                live.add(q)
        _expect(m28, seed, min(safe), max(live), len(safe & live))
        if safe.isdisjoint(live):
            covered.add("无共同门槛")

        # M29 全程用有理数连乘，损益分两段加。
        start, before, added, end = _account(seed)
        change = Fraction(before, start) * Fraction(end, before + added) - 1
        profit = (before - start) + (end - (before + added))
        _expect(m29, seed, change * 10000, profit)
        if change * profit < 0:
            covered.add("收益与损益异号")

        # M30 四枚硬币逐一翻转，含零值那一枚也明确列出。
        values = _timings(seed)
        totals = [sum(-v if mask & (1 << i) else v for i, v in enumerate(values))
                  for mask in range(16)]
        measured = totals[0]
        _expect(m30, seed, measured, sum(t >= measured for t in totals),
                sum(abs(t) >= abs(measured) for t in totals))
        if not measured:
            covered.add("实测和为零")

    required = {"档位0", "档位5", "全部撤销", "前缀外拦下", "方案0", "方案1", "方案2",
                "清单恰半", "格号不相容", "零步幅", "尚未发布", "最新并列", "无共同门槛",
                "收益与损益异号", "实测和为零"}
    if required - covered:
        raise AssertionError(("缺少变式边界", sorted(required - covered)))
