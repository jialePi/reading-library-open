"""配套变式。每道题先由题号产生数据，再按该组短课的方法推导。"""

from . import Variant

import math
import random
from fractions import Fraction
from itertools import combinations, product


def _csv(items):
    return ",".join(map(str, items))


def _vec(items):
    return f"({_csv(items)})"


# M02 的节点由键、份数、左孩子、右孩子组成。后继总有多份。
def _tree(seed):
    rng = random.Random(seed)
    a, b, c, d, e, f = [
        (key, rng.randint(2, 5) if i == 4 else rng.randint(1, 4), None, None)
        for i, key in enumerate(sorted(rng.sample(range(10, 90), 6)))
    ]
    kind = rng.randrange(4)
    if kind == 0:
        left = (*b[:2], a, None)
    elif kind == 1:
        left = (*a[:2], None, b)
    else:
        left = (*b[:2], a, c)
    right = (*f[:2], e, None) if kind == 3 else e
    return d[0], 1, left, right


def _tree_text(t):
    if t is None:
        return "空"
    key, count, left, right = t
    if not left and not right:
        return f"{key}×{count}"
    return f"{key}×{count}({_tree_text(left)},{_tree_text(right)})"


def _size(t):
    return 0 if t is None else t[1] + _size(t[2]) + _size(t[3])


def m02(seed):
    tree = _tree(seed)
    root, _, left, right = tree
    if right[2]:
        successor = right[2]
        result = (*successor[:2], left, (*right[:2], None, None))
        move = "右侧还留一片叶子，左高 2、右高 1，无需旋转。"
    else:
        successor = right
        if left[2] is None:
            middle = left[3]
            result = (*middle[:2], (*left[:2], None, None), successor)
            move = (
                f"右侧变空，根左高 2 层。左孩子向右倾，先左旋它使 {middle[0]} 上提，"
                "再右旋根。"
            )
        else:
            result = (*left[:2], left[2], (*successor[:2], left[3], None))
            if left[3]:
                move = (
                    f"右侧变空，根左高 2 层。左孩子两边等高，只右旋根。"
                    f"原来的中间子树 {left[3][0]} 接到 {successor[0]} 左边。"
                )
            else:
                move = "右侧变空，根左高 2 层。左孩子也向左倾，只右旋根。"
    key, n, l_child, r_child = result
    l_size, r_size = _size(l_child), _size(r_child)
    return Variant(
        group=3,
        prompt=(
            "AVL 树中每键一个节点，写作 键×份数(左,右)，叶子省略括号。\n"
            f"{_tree_text(tree)}\n"
            f"删一份 {root}。用右子树最小键的全部份数补位并整组摘掉原节点。"
            "空树高 0，叶高 1。若根左高出 2 层，就要右旋根。仅在左孩子向右倾时，先左旋左孩子。"
            "右旋将左孩子提为根，旧根接到右边，两键之间的子树转接旧根左边。左旋对称。\n"
            "依次填最终根键、左子树总份数、右子树总份数，三个整数用英文逗号隔开。"
        ),
        hint="先画出后继整组搬走后的树，把高度与份数分别写在每个节点两侧。",
        answer=_csv((key, l_size, r_size)),
        explanation=(
            f"后继是 {successor[0]}，{successor[1]} 份都要搬走。{move}\n"
            f"结果为 {_tree_text(result)}。左侧有 {l_size} 份，右侧有 {r_size} 份。"
            f"加上根的 {n} 份，共 {_size(result)} 份，恰比原来的 {_size(tree)} 少一份。"
            "若旧位置只扣一份，同一键会在树里出现两次。"
        ),
    )


def _cards(seed):
    rng = random.Random(seed)
    a, b = rng.sample(range(2, 6), 2)
    c, d = rng.sample(range(2, 8), 2)
    cards = [(1, 1), (2, a), (2, a), (2, b), (3, c), (3, d), (4, 8), (4, c)]
    rng.shuffle(cards)
    return cards


def m03(seed):
    cards = _cards(seed)
    names = "ABCDEFGH"
    order = sorted(range(len(cards)), key=lambda i: cards[i][0])
    lengths, counts, witness = {}, {}, {}
    for i in order:
        x, y = cards[i]
        prev = [j for j in lengths if cards[j][0] < x and cards[j][1] < y]
        lengths[i] = 1 + max((lengths[j] for j in prev), default=0)
        best = [j for j in prev if lengths[j] == lengths[i] - 1]
        counts[i] = sum(counts[j] for j in best) if best else 1
        witness[i] = (witness[best[0]] + "→" if best else "") + names[i]
    longest = max(lengths.values())
    ends = [i for i in order if lengths[i] == longest]
    total = sum(counts[i] for i in ends)
    labels = [f"{tag}{_vec(pt)}" for tag, pt in zip(names, cards)]
    rows = []
    for x in range(1, 5):
        row = [f"{names[i]} {lengths[i]}/{counts[i]}" for i in order if cards[i][0] == x]
        rows.append(f"横坐标 {x}　" + "，".join(row))
    repeated = next(card for card in cards if cards.count(card) > 1)
    same = "、".join(names[i] for i in order if cards[i] == repeated)
    last = "、".join(names[i] for i in ends)
    tally = "+".join(str(counts[i]) for i in ends)
    if len(ends) > 1:
        tally += f"={total}"
    return Variant(
        group=4,
        prompt=(
            "八张卡可以任意重排。每张至多用一次，下一张的两个坐标都必须严格大于上一张。"
            "编号序列不同就算不同链，哪怕坐标相同。\n"
            + "  ".join(labels[:4]) + "\n" + "  ".join(labels[4:])
            + "\n填最长链的长度和达到它的链数，两个整数用英文逗号隔开。"
        ),
        hint="横坐标相同的卡一起结算，只从更早那几批里选纵坐标也严格较小的前驱。",
        answer=_csv((longest, total)),
        explanation=(
            "下表每张卡记为 最长长度/条数。没有前驱就记 1/1，否则取最长前驱的长度加一，"
            "只累加达到该前驱长度的条数。\n"
            + "\n".join(rows)
            + f"\n{same} 同格，不能相接，但作为不同前驱时各算一份。"
            f"最长链的终点为 {last}，共 {tally} 条。倒查前驱可找到一条长度为 {longest} 的链 "
            f"{witness[ends[0]]}。"
        ),
    )


_LAMPS = "ABCD"
_EDGES = ("AB", "AC", "AD", "BC", "BD")


def _lamp_case(seed):
    rng = random.Random(seed)
    goals = [*combinations(_LAMPS, 2), tuple(_LAMPS)]
    return "".join(rng.choice(goals)), [rng.randint(1, 8) for _ in _EDGES]


def m05(seed):
    goal, fees = _lamp_case(seed)
    plans = []
    for bc, bd in product((0, 1), repeat=2):
        # C 和 D 各只剩一条边未定，B 也只剩 AB。
        ac = int("C" in goal) ^ bc
        ad = int("D" in goal) ^ bd
        ab = int("B" in goal) ^ bc ^ bd
        mask = (ab, ac, ad, bc, bd)
        cost = sum(t * price for t, price in zip(mask, fees))
        plans.append((cost, "".join(map(str, mask))))
    least = min(cost for cost, _ in plans)
    best = sorted(bits for cost, bits in plans if cost == least)
    rows = [f"{bits} 花 {cost}" for cost, bits in plans]
    choice = "只有一组最省。" if len(best) == 1 else f"并列的是 {'、'.join(best)}，先比最左边不同的位。"
    paid = "+".join(str(fee) for fee, bit in zip(fees, best[0]) if bit == "1")
    return Variant(
        group=4,
        prompt=(
            "四盏灯最初全灭。每个按钮至多按一次，每按一次翻转两端的灯。"
            f"目标是只有 {goal} 亮。\n"
            f"按钮按 {' '.join(_EDGES)} 排列，费用依次为 {_csv(fees)}。\n"
            "按写 1，不按写 0。填最低总费用、并列最低的方案数、其中按字典序最小的五位串。"
            "从左向右比较，0 在 1 前。三项用英文逗号隔开，保留前导零。"
        ),
        hint="先列 BC 与 BD 的四种选择，用 C、D、B 的目标奇偶性补出另外三位。",
        answer=_csv((least, len(best), best[0])),
        explanation=(
            "先定末两位。若 C 的亮灭与目标不同就补 AC，D 同理补 AD。"
            "B 则看 BC、BD 合起来翻了几次，再决定 AB。每次翻两灯，"
            "目标也有偶数盏亮，所以 B、C、D 达标后 A 也一定达标。\n"
            + "，".join(rows)
            + f"。{choice}取 {best[0]}，费用为 {paid}，最低总价 {least}。"
        ),
    )


def _clock_case(seed):
    rng = random.Random(seed)
    b, c, d = rng.sample(range(-6, 10), 3)
    p, q = rng.choices((-3, -2, -1, 1, 2, 3), k=2)
    # 造一组有整数最小二乘解的观测。最后一条 AD 与第二圈反向。
    return b + p + q, c - b + p, -c + p, d - b + q, d - q


def m06(seed):
    ab, bc, ca, bd, ad = obs = _clock_case(seed)
    u, v = ab + bc + ca, ab + bd - ad
    p, q = (3 * u - v) // 8, (3 * v - u) // 8
    residual = p + q, p, p, q, -q
    b = ab - residual[0]
    c, d = b + bc - p, b + bd - q
    error = sum(x * x for x in residual)
    return Variant(
        group=3,
        prompt=(
            "四只钟的偏移以秒计，固定 A 为 0。记录 UV 预测为 V 的偏移减 U 的偏移。"
            "每条残差等于观测减预测，各条等权。\n"
            f"AB、BC、CA、BD、AD 的观测依次为 {_csv(obs)}。\n"
            "选使残差平方和最小的偏移。按 B、C、D 的偏移、AB 的残差、最小平方和的顺序，"
            "填五个整数，英文逗号隔开。"
        ),
        hint="沿 AB、BC、CA 和 AB、BD、DA 各走一圈，共用边会同时受两圈修正，最后的 AD 要反着读。",
        answer=_csv((b, c, d, p + q, error)),
        explanation=(
            f"两圈观测和分别为 {u} 和 {v}。预测必须沿两圈都加到零，故这两个和全由残差承担。"
            "给两圈分别分配 p、q。共享的 AB 取两者之和，反向的 AD 取负号，"
            "残差按记录次序写成 (p+q,p,p,q,−q)。"
            f"于是 3p+q={u}，p+3q={v}。第一式乘 3 再减第二式，"
            f"得 8p={3*u-v}，解得 p={p}，q={q}。\n"
            f"扣掉残差 {_vec(residual)}，沿 AB、BC、BD 还原出 B={b}、C={c}、D={d}。"
            f"反查 CA 和 AD 的预测为 {-c}、{d}，残差平方和为 {error}。"
            "任意其他可行残差与此向量的差，沿两圈的和都为零，因而与此向量垂直。"
            "再改动只会增加平方和。"
        ),
    )


def _measurements(seed):
    rng = random.Random(seed)
    columns = []
    for _ in range(2):
        values = [rng.randint(1, 4) for _ in range(4)]
        values[rng.randrange(4)] *= -1
        columns.append(values)
    return columns


def _qualifying_swaps(data, threshold):
    # 相对原始分配交换若干对，相应列和减少这些对的原始带符号差之和的两倍。
    winners = []
    for size in range(5):
        for indices in combinations(range(4), size):
            if sum(data) - 2 * sum(data[i] for i in indices) >= threshold:
                winners.append("".join("ABCD"[i] for i in indices) or "不换")
    return winners


def m07(seed):
    first, second = _measurements(seed)
    threshold = max(sum(first), sum(second))
    a = _qualifying_swaps(first, threshold)
    b = _qualifying_swaps(second, threshold)
    common = set(a) & set(b)
    union = set(a) | set(b)
    overlap = "、".join(sorted(common)) or "无"
    return Variant(
        group=3,
        prompt=(
            "四对人 A、B、C、D，各对独立抛公平硬币分配新旧版，每人两项都用同一版本。"
            "无人受别人影响，假设换版不改变任何人的分数。\n"
            f"按对号列出两项的新减旧。第一项 {_csv(first)}，第二项 {_csv(second)}。\n"
            "门槛取两列实测和中较大的一个。把 16 种分配都重放一次，列和至少达到门槛就算过线。"
            "按第一项过线、第二项过线、同时过线、至少一项过线的顺序填四个行数，"
            "前两项均含同时过线，英文逗号隔开。"
        ),
        hint="给每行起名，写出相对实测交换了哪几对。交换一对会把这对在两列中的差同时翻号。",
        answer=_csv((len(a), len(b), len(common), len(union))),
        explanation=(
            f"两列实测和为 {sum(first)} 和 {sum(second)}，共同门槛取 {threshold}。"
            "对每一列，用原和减去所交换各对原差之和的两倍。下列字母连写表示一起换。\n"
            f"第一项过线　{'、'.join(a) or '无'}。\n"
            f"第二项过线　{'、'.join(b) or '无'}。\n"
            f"共同过线　{overlap}。因此至少一项过线有 "
            f"{len(a)}+{len(b)}−{len(common)}={len(union)} 行。"
            "两列各自翻号会让同一对在两项任务里拿到不同版本，算入实验不允许的分配。"
        ),
    )


def _fit_case(seed):
    rng = random.Random(seed)
    rate = 2 * rng.randint(2, 5)
    extra = 2 * rng.randint(0, rate // 2 - 1)
    s = rng.choice((-1, 1))
    if rng.randrange(2):
        u = rate - extra, s * extra
    else:
        u = rate, -s * extra
    scale = rng.choice((-4, -3, -2, -1, 1, 2, 3, 4))
    x, z = rng.randint(-3, 4), rng.randint(-3, 4)
    y = scale * u[0] + x + z, scale * u[1] + s * z
    return rate, s, x, z, y


def m08(seed):
    rate, s, x, z, y = _fit_case(seed)
    fit = x + z, s * z
    r = y[0] - fit[0], y[1] - fit[1]
    dots = r[0], r[0] + s * r[1]
    m = max(map(abs, dots))
    u = tuple(t * rate // m for t in r) if m > rate else r
    penalty = rate * (abs(x) + abs(z))
    loss = (r[0] ** 2 + r[1] ** 2) // 2
    cost = loss + penalty
    lower = y[0] * u[0] + y[1] * u[1] - (u[0] ** 2 + u[1] ** 2) // 2
    scaling = f"残差乘 {rate}/{m}" if m > rate else "已可行，保留原残差"
    verdict = (
        "上下界相遇，当前系数已最优。" if cost == lower
        else "间隙给出最多还能省多少的上界，不能保证一定能省下这么多。"
    )
    return Variant(
        group=3,
        prompt=(
            f"两列 a=(1,0)，b=(1,{s})，观测 y={_vec(y)}。"
            f"当前系数 x={x}，z={z}。残差 r=y−ax−bz，成本 F 是残差分量平方和的一半"
            f"再加 {rate} 倍的系数绝对值之和。\n"
            f"令 m 为两列分别与 r 点积的绝对值中较大的一个。若 m 大于 {rate}，"
            f"取 u=r×{rate}/m，否则取 u=r。下界 D 是 y 与 u 的点积减去 u 的分量平方和的一半。\n"
            "依次填 u 的两个分量、F、D、间隙 F−D，五个整数用英文逗号隔开。"
        ),
        hint="先把两列对观测的贡献相加。给下界缩放残差时，原成本里的残差不能跟着缩小。",
        answer=_csv((*u, cost, lower, cost - lower)),
        explanation=(
            f"拟合量 {_vec(fit)}，所以 r={_vec(r)}。两列点积为 {_vec(dots)}，"
            f"取 m={m}。{scaling}，得到 u={_vec(u)}。"
            f"复核两列与 u 的点积为 {u[0]}、{u[0]+s*u[1]}，绝对值都不超过 {rate}。\n"
            f"原成本 F={loss}+{penalty}={cost}。点积 y·u={y[0]*u[0]+y[1]*u[1]}，"
            f"再扣 {(u[0]**2+u[1]**2)//2} 得 D={lower}。"
            f"间隙为 {cost-lower}。{verdict}"
        ),
    )


_CODES = {"A": "00000", "B": "00111", "C": "11001", "D": "11110"}


def _distances(word):
    return [
        sum(x != "?" and x != y for x, y in zip(word, code))
        for code in _CODES.values()
    ]


def _channel(seed):
    rng = random.Random(seed)
    code = rng.choice(list(_CODES.values()))
    pos = rng.randrange(5)
    one_flip = code[:pos] + ("1" if code[pos] == "0" else "0") + code[pos + 1:]
    # 选两码字恰差三位的一对，再遮住其中两个分歧位置。
    pair = rng.choice((("A", "B"), ("A", "C"), ("D", "B"), ("D", "C")))
    a, b = (_CODES[label] for label in pair)
    hidden = rng.sample([i for i in range(5) if a[i] != b[i]], 2)
    ambiguous = "".join("?" if i in hidden else bit for i, bit in enumerate(a))
    outside = [f"{x:05b}" for x in range(32) if min(_distances(f"{x:05b}")) > 1]
    mixed = list(f"{rng.randrange(32):05b}")
    mixed[rng.randrange(5)] = "?"
    words = [one_flip, ambiguous, rng.choice(outside), "".join(mixed)]
    rng.shuffle(words)
    return words


def m09(seed):
    words = _channel(seed)
    rows, labels = [], []
    for word in words:
        dists = _distances(word)
        candidates = [c for c, d in zip(_CODES, dists) if d <= 1]
        if not candidates:
            decision, reason = "X", "全都超限"
        elif len(candidates) > 1:
            decision, reason = "Y", "、".join(candidates) + " 都可能"
        else:
            decision, reason = candidates[0], "仅 " + candidates[0] + " 符合"
        labels.append(decision)
        rows.append(f"{word}　{_vec(dists)}，{reason}，填 {decision}。")
    return Variant(
        group=3,
        prompt=(
            "每五位一段，位置已对齐。合法码字如下。\n"
            + "  ".join(f"{label}={code}" for label, code in _CODES.items())
            + "\n问号表示该位未知，其他位置最多允许一位不同。"
            "按这个条件找出每段的全部候选，唯一候选填其字母，没有候选填 X，多个候选填 Y。\n"
            f"依次收到 {'  '.join(words)}。只填四个连续的大写字母。"
        ),
        hint="遮住问号所在列，在其余列上分别数与四个合法串的差异，保留每个没有超限的候选。",
        answer="".join(labels),
        explanation=(
            "按 A、B、C、D 排列可见位上的不同数。问号无需动用那一次纠错机会。\n"
            + "\n".join(rows)
            + "\n即使一行距离为 0，另一行距离为 1 也符合条件。只挑最近的会误报为唯一。"
        ),
    )


def _clusters(seed):
    rng = random.Random(seed)
    data = sorted(rng.sample(range(16), 5))
    start = sorted(rng.sample(data, 2))
    return data, start


def _means_and_score(data, split):
    left, right = data[:split], data[split:]
    centers = [Fraction(sum(g), len(g)) for g in (left, right)]
    # 各组长度为 1、2、3、4 之一，乘 12 后总是整数。
    score = 12 * sum(x * x for x in data) - sum(
        (12 // len(g)) * sum(g) ** 2 for g in (left, right)
    )
    return centers, score


def m10(seed):
    data, centers = _clusters(seed)
    initial = _vec(centers)
    cuts = {i: _means_and_score(data, i) for i in range(1, 5)}
    steps, previous = [], None
    while True:
        middle = Fraction(sum(centers), 2)
        split = sum(x <= middle for x in data)
        tie = "，中点样本归左" if middle in data else ""
        steps.append(f"中心 {_vec(centers)}，中点 {middle}{tie}，左组 {split} 个。")
        if split == previous:
            break
        previous = split
        centers = cuts[split][0]
    scores = [cost for _, cost in cuts.values()]
    best = min(scores)
    minimizers = [i for i in cuts if cuts[i][1] == best]
    actual = cuts[split][1]
    if actual == best:
        verdict = "这一次达到全局最低成本。"
    else:
        verdict = f"分组虽然稳定，成本仍比最低多 {actual-best}。"
    return Variant(
        group=2,
        prompt=(
            f"五个数 {_csv(data)} 分两组，初始中心 {initial}。"
            "每轮分给最近中心，等距归左，再用各组均值更新中心。分组不再变化时停止。"
            "成本定义为所有点到本组均值的平方差之和乘 12。\n"
            "另试把最小的 k 个数放在左组，其余放在右组。比较 k 为 1、2、3、4 的四个切口，"
            "最低成本并列时选最小的 k。"
            "依次填停机时左组个数、停机成本、全局最优切口、最低成本，四个整数用英文逗号隔开。"
        ),
        hint="分组看两中心的中点。复核每个切口时，单组平方差之和等于平方和减去组内总和的平方除以组大小。",
        answer=_csv((split, actual, minimizers[0], best)),
        explanation=(
            "\n".join(steps)
            + "\n固定切口后，左右各用本组均值。每组先求平方和，减去该组总和的平方除以组大小。"
            f"两组相加后乘 12，左组取 1 到 4 个数时依次为 {_csv(scores)}。"
            f"最低成本出现在切口 {'、'.join(map(str, minimizers))}，按约定选 {minimizers[0]}。"
            + verdict
            + "一维中给定中心按最近距离分组只会切一刀，因此这四个位置足以复核。"
        ),
    )


def _attention(seed):
    rng = random.Random(seed)
    query = rng.choices((-2, -1, 1, 2), k=3)
    values = rng.sample(range(-12, 19, 6), 3)
    errors = [(i + 1) * rng.choice((-2, -1, 1, 2)) for i in range(3)]
    targets = [sum(values[:i]) // i - errors[i - 1] for i in (1, 2, 3)]
    return query, values, targets, rng.choice((1, 2))


def m11(seed):
    query, values, targets, col = _attention(seed)
    rows = []
    dk, dv = 0, 0
    for i in range(1, 4):
        if i < col:
            rows.append(f"第 {i} 行看不到第 {col} 列，两项贡献都为 0。")
            continue
        mean = sum(values[:i]) // i
        error = mean - targets[i - 1]
        v_part = error // i
        delta = values[col - 1] - mean
        k_part = v_part * delta * query[i - 1]
        rows.append(
            f"第 {i} 行均值 {mean}，误差 {error}。值的贡献为 {error}/{i}={v_part}，"
            f"键的贡献再乘值与均值之差 {delta} 及查询 {query[i-1]}，得 {k_part}。"
        )
        dk += k_part
        dv += v_part
    return Variant(
        group=2,
        prompt=(
            "三个位置，行号从 1 起。第 i 行只看前 i 列。分数是该行查询乘该列的键。"
            "可见分数分别取指数再除以该行指数之和，所得权重乘各列的值再相加得到输出。"
            "总损失为各行输出与目标的平方差之和的一半。\n"
            f"查询 {_vec(query)}，三个键当前都为 0，值 {_vec(values)}，目标 {_vec(targets)}。"
            f"查询、键、值互相独立。求总损失对第 {col} 列的键、值的偏导，"
            "先键后值，填两个整数，用英文逗号隔开。"
        ),
        hint="按行计算输出减目标，乘这列权重就是给值的贡献。给键的贡献还要乘查询和该列的值减去本行输出所得的差。",
        answer=_csv((dk, dv)),
        explanation=(
            "所有可见分数当前为零，每行可见列等权，但键微变会改变权重。\n"
            + "\n".join(rows)
            + f"\n把同一列收到的贡献分别相加，键为 {dk}，值为 {dv}。"
            "损失在行间求和，无需再除以行数。"
        ),
    )


def _pen(seed):
    rng = random.Random(seed)
    a, b, c, pending = rng.choices((-1, 0, 1), k=4)
    # 逆推一个四帧内可达的起点，不向解题函数提供这组动作。
    return a + 2 * b + 3 * c, -(a + b + c) - pending, pending


def _play(start, actions):
    x, v, p = start
    states = []
    for u in actions:
        v += p
        x += v
        p = u
        states.append((x, v, p))
    return states


def m12(seed):
    x, v, p = start = _pen(seed)
    first = v + p
    total = -first
    rhs = -x - 3 * first
    rows, plans = [], []
    for a in (-1, 0, 1):
        b = rhs - 2 * a
        c = total - a - b
        if abs(b) <= 1 and abs(c) <= 1:
            plans.append((a, b, c))
            status = "可行"
        else:
            status = "动作越界"
        rows.append(f"{_vec((a, b, c))} {status}")
    best = plans[0]
    trajectory = " → ".join(_vec(s) for s in _play(start, (*best, 0)))
    return Variant(
        group=3,
        prompt=(
            f"画笔初态 (位置,速度,等待动作)={_vec(start)}。每帧先把旧等待动作加到速度，"
            "再把新速度加到位置，最后把本帧提交的动作存入等待区。每次可提交 -1、0、1。\n"
            "完整运行四帧，中途停住也照常继续。第四帧后恰为 (0,0,0) 才合格。"
            "按动作从前到后比较，-1 排在 0 前，0 排在 1 前。\n"
            "填合格序列总数，再填最靠前序列的前三个动作，共四个整数，英文逗号隔开。"
        ),
        hint="第四次提交只决定等待区。前面三次提交分别能影响几帧的位置？先用末速度消去一个动作。",
        answer=_csv((len(plans), *best)),
        explanation=(
            f"第一帧的速度 w={first}。设前三次提交为 a、b、c，末次必须交 0。"
            f"末速度为零要求 a+b+c={total}。末位置等于初始位置加 4w+3a+2b+c，"
            f"代入动作和得 2a+b={rhs}。\n"
            "按从小到大试 a，便唯一确定 b、c。"
            + "，".join(rows)
            + f"。共 {len(plans)} 组合格。最靠前的合格序列逐帧复核为 {trajectory}。"
        ),
    )


BANK = {
    "M02": m02,
    "M03": m03,
    "M05": m05,
    "M06": m06,
    "M07": m07,
    "M08": m08,
    "M09": m09,
    "M10": m10,
    "M11": m11,
    "M12": m12,
}


# 独立核查。参考实现偏向枚举、直接代入和必要充分条件，不从解析文字提取答案。
def _check_tree(seed):
    def height(node):
        return 0 if node is None else 1 + max(height(node[2]), height(node[3]))

    def pop_min(node):
        key, n, left, right = node
        if not left:
            return (key, n), right
        smallest, new_left = pop_min(left)
        return smallest, (key, n, new_left, right)

    def rotate_left(t):
        a, b = t[2:]
        return (*b[:2], (*t[:2], a, b[2]), b[3])

    def rotate_right(t):
        a, b = t[2:]
        return (*a[:2], a[2], (*t[:2], a[3], b))

    def flatten(t):
        if not t:
            return []
        assert abs(height(t[2]) - height(t[3])) <= 1
        return flatten(t[2]) + [t[0]] * t[1] + flatten(t[3])

    old = _tree(seed)
    left = old[2]
    pair, right = pop_min(old[3])
    new = (*pair, left, right)
    if height(left) - height(right) > 1:
        if height(left[3]) > height(left[2]):
            new = (*pair, rotate_left(left), right)
        new = rotate_right(new)
    assert flatten(new) == [x for x in flatten(old) if x != old[0]]
    assert m02(seed).answer == _csv((new[0], len(flatten(new[2])), len(flatten(new[3]))))


def _check_cards(seed):
    # 严格递增链只有一种合法次序。相同坐标的两张卡在枚举中仍占两个位置。
    ordered = sorted(_cards(seed))
    for length in range(4, 0, -1):
        count = 0
        for chain in combinations(ordered, length):
            if all(x < a and y < b for (x, y), (a, b) in zip(chain, chain[1:])):
                count += 1
        if count:
            assert m03(seed).answer == _csv((length, count))
            return
    raise AssertionError("非空卡组至少有一条链")


def _check_lamps(seed):
    goal, fees = _lamp_case(seed)
    legal = []
    for bits in product("01", repeat=5):
        lit, cost = set(), 0
        for bit, edge, fee in zip(bits, _EDGES, fees):
            if bit == "1":
                lit.symmetric_difference_update(edge)
                cost += fee
        if lit == set(goal):
            legal.append((cost, "".join(bits)))
    assert len(legal) == 4
    lowest, first = min(legal)
    count = sum(c == lowest for c, _ in legal)
    assert m05(seed).answer == _csv((lowest, count, first))
    return count


def _check_clocks(seed):
    # 直接验正规方程。固定 A 后，连通图的三列线性无关。
    b, c, d, shared, score = map(int, m06(seed).answer.split(","))
    prediction = b, c - b, -c, d - b, d
    r = [a - f for a, f in zip(_clock_case(seed), prediction)]
    assert (r[0] - r[1] - r[3], r[1] - r[2], r[3] + r[4]) == (0, 0, 0)
    assert shared == r[0] and score == sum(t * t for t in r)


def _check_pairs(seed):
    columns = _measurements(seed)
    limit = max(map(sum, columns))
    a = b = both = either = 0
    for signs in product((-1, 1), repeat=4):
        x, y = (sum(t * s for t, s in zip(col, signs)) for col in columns)
        a += x >= limit
        b += y >= limit
        both += min(x, y) >= limit
        either += max(x, y) >= limit
    assert m07(seed).answer == _csv((a, b, both, either))
    return both


def _check_fit(seed):
    rate, s, x, z, y = _fit_case(seed)
    t, w, F, D, G = map(int, m08(seed).answer.split(","))
    r, h = y[0] - x - z, y[1] - s * z
    # 构造保证缩放系数是 1 到 4 的倒数。逐个找首个能通过的缩放。
    factor = next(
        k for k in range(1, 5) if max(abs(r), abs(r + s * h)) <= rate * k
    )
    assert (t * factor, w * factor) == (r, h)
    assert 2 * D == y[0]**2 + y[1]**2 - (y[0] - t)**2 - (y[1] - w)**2
    assert 2 * G == (r - t)**2 + (h - w)**2 + 2 * (
        rate * abs(x) - x * t + rate * abs(z) - z * (t + s * w)
    )
    assert G == F - D >= 0
    return factor


def _check_codes(seed):
    # 枚举擦除位的所有补法，再试零次或一次翻转，并与合法码本查表。
    legal = {int(word, 2): label for label, word in _CODES.items()}
    answer = ""
    for word in _channel(seed):
        labels = set()
        for bits in product(*("01" if c == "?" else c for c in word)):
            received = int("".join(bits), 2)
            for mask in (0, 1, 2, 4, 8, 16):
                if received ^ mask in legal:
                    labels.add(legal[received ^ mask])
        answer += "X" if not labels else next(iter(labels)) if len(labels) == 1 else "Y"
    assert m09(seed).answer == answer


def _check_clusters(seed):
    def score(groups):
        # 组内平方差之和也等于所有无序点对距离平方之和除以组大小。
        return sum(
            (12 // len(g)) * sum((x - y) ** 2 for x, y in combinations(g, 2))
            for g in groups
        )

    data, centers = _clusters(seed)
    for _ in range(6):
        groups = [[], []]
        for x in data:
            right = (x - centers[0]) ** 2 > (x - centers[1]) ** 2
            groups[int(right)].append(x)
        next_centers = [Fraction(sum(g), len(g)) for g in groups]
        if next_centers == centers:
            break
        centers = next_centers
    else:
        raise AssertionError("五点两群未稳定")
    # 固定最小值属于第一组，枚举其余点的全部去向，允许不连续。
    options = []
    for flags in product((0, 1), repeat=4):
        a, b = [data[0]], []
        for flag, x in zip(flags, data[1:]):
            (a if flag == 0 else b).append(x)
        if b:
            options.append((score((a, b)), len(a)))
    best, cut = min(options)
    actual = score(groups)
    assert m10(seed).answer == _csv((len(groups[0]), actual, cut, best))
    return actual > best, sum(cost == best for cost, _ in options) > 1


def _check_attention(seed):
    query, values, targets, col = _attention(seed)

    def loss(key_change, value_change):
        k = [0.0] * 3
        v = values.copy()
        k[col - 1] += key_change
        v[col - 1] += value_change
        total = 0
        for i, q in enumerate(query, 1):
            weights = [math.exp(q * key) for key in k[:i]]
            predicted = sum(w * val for w, val in zip(weights, v)) / sum(weights)
            total += (predicted - targets[i - 1]) ** 2 / 2
        return total

    # 对原始损失分别作中心差分，避免重复使用解析梯度。
    h = 1e-5
    dk = (loss(h, 0) - loss(-h, 0)) / (2 * h)
    dv = (loss(0, h) - loss(0, -h)) / (2 * h)
    got_key, got_value = map(int, m11(seed).answer.split(","))
    assert abs(dk - got_key) < 1e-5 and abs(dv - got_value) < 1e-5


def _check_pen(seed):
    start = _pen(seed)
    plans = [
        actions for actions in product((-1, 0, 1), repeat=4)
        if _play(start, actions)[-1] == (0, 0, 0)
    ]
    assert m12(seed).answer == _csv((len(plans), *min(plans)[:3]))
    return len(plans)


def check():
    """覆盖平局、零交集、无需缩放、局部停机、多条合格路径等边界。"""
    lamp_ties, common, factors, local, opt_ties, paths = (set() for _ in range(6))
    for seed in range(1, 129):
        _check_tree(seed)
        _check_cards(seed)
        lamp_ties.add(_check_lamps(seed) > 1)
        _check_clocks(seed)
        common.add(_check_pairs(seed) > 0)
        factors.add(_check_fit(seed))
        _check_codes(seed)
        stopped, tied = _check_clusters(seed)
        local.add(stopped)
        opt_ties.add(tied)
        _check_attention(seed)
        paths.add(_check_pen(seed) > 1)
    assert factors == {1, 2, 3, 4}
    for cases in (lamp_ties, common, local, opt_ties, paths):
        assert cases == {False, True}
