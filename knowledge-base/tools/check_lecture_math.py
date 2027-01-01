"""讲义数值回归，运行 python3 check_lecture_math.py。仅需 Python 3.11+ 标准库。

序号沿用讲义复核表。各题独立编码给定条件，用枚举或数值差分核对手算值。
检验只覆盖列出的有限情形，无法代替一般证明、原始数据复现或真实训练实验。
"""

import unittest
from collections import Counter
from fractions import Fraction as F
from itertools import product
from math import comb, exp, fsum, inf, log, sqrt


class LectureMath(unittest.TestCase):
    def test_045_binomial(self):
        """显著性检验与多重比较。枚举原假设下全部等可能序列。"""
        counts = Counter(map(sum, product((0, 1), repeat=10)))
        total = counts.total()
        tail = {k: F(sum(counts[j] for j in range(k, 11)), total)
                for k in range(11)}
        self.assertEqual(total, 1024)
        self.assertEqual(tail[8], F(56, 1024))
        self.assertLess(F(counts[8], total), F(1, 20))  # 只看恰好八次会误拒

        def rejected(m):
            return [k for k in tail if tail[k] <= F(1, 20 * m)]

        self.assertEqual(rejected(1), [9, 10])
        self.assertEqual(rejected(4), [9, 10])
        self.assertEqual(rejected(5), [10])
        size = F(sum(counts[k] for k in rejected(1)), total)
        self.assertEqual(size, tail[9])
        self.assertEqual(size, F(11, 1024))
        power = sum(comb(10, k) * F(4, 5)**k * F(1, 5)**(10-k)
                    for k in rejected(1))
        self.assertEqual(power, F("0.3758096384"))

        # 完全重合时 100 次的并集仍是同一个事件。独立时按首次误拒时刻求和。
        # 连续校准例把均匀 p 值划成 20 个等长区间，只有第一段拒绝。
        cases = [(counts, rejected(1), size, 0.6604),
                 (Counter(range(20)), [0], F(1, 20), 0.9941)]
        for mass, region, single, expected in cases:
            union = set.union(*(set(region) for _ in range(100)))
            overlap = F(sum(mass[k] for k in union), mass.total())
            self.assertEqual(overlap, single)
            independent = sum((1 - single)**j * single for j in range(100))
            self.assertEqual(independent, 1 - (1 - single)**100)
            self.assertGreater(independent, single)
            self.assertAlmostEqual(float(independent), expected, places=4)
            print(f"045 单项及完全重合 {single}，独立 100 次 {float(independent):.6%}")

    def test_058_key_grid(self):
        """统一代价搜索与 A 星。同步松弛所有可达边，独立核对路线与变式。"""
        original = ("S.D.G", ".###.", ".K..#", ".....", ".....")
        moved = ("S.D.G", ".###.", "....#", "..2..", "....K")
        start, goal = (0, 0, False), (0, 4, True)

        def shortest(grid, consume=False):
            # 此变式假设每次进门都耗钥，仍要求持钥交付，门的另一侧无法补钥。
            costs = {start: 0}
            for _ in range(2 * 5 * 5):  # 坐标和持钥位共至多 50 种状态
                prev = costs.copy()
                for (r, c, key), cost in prev.items():
                    for i, j in ((r+1, c), (r-1, c), (r, c-1), (r, c+1)):
                        if not (0 <= i < 5 and 0 <= j < 5):
                            continue
                        tile = grid[i][j]
                        if tile == "#" or (tile == "D" and not key):
                            continue
                        held = (key or tile == "K") and not (consume and tile == "D")
                        nxt = i, j, held
                        candidate = cost + (2 if tile == "2" else 1)
                        costs[nxt] = min(costs.get(nxt, inf), candidate)
                if prev == costs:
                    return costs
            self.fail("有限状态的非负边松弛未稳定")

        self.assertEqual(shortest(original)[goal], 10)
        best = shortest(moved)
        self.assertEqual(best[goal], 20)
        self.assertEqual(best[3, 2, False], 6)  # 进入该格多花 1
        self.assertNotIn(goal, shortest(moved, consume=True))
        # 从持钥 (0,3) 只需一步，双倍曼哈顿距离已超过真实代价。
        self.assertGreater(2 * (4 - 3), best[goal] - best[0, 3, True])
        print("058 原图 10，移钥图 20，耗钥且须持钥交付时无解")

    def test_063_label_bounds(self):
        """分类实验。采用讲义舍入概率，枚举 258、270 两行的标签。"""
        tp, tn, fp, fn = 52, 49, 9, 7
        known = tp + tn + fp + fn
        probs = (0.215166, 0.719381)
        self.assertEqual(known, 117)
        cases = []
        for labels in product((0, 1), repeat=2):
            pairs = list(zip(probs, labels))
            fp_total = fp + sum(q >= .5 and not y for q, y in pairs)
            fn_total = fn + sum(q < .5 and y for q, y in pairs)
            loss = known * .097298756 + fsum((q-y)**2 for q, y in pairs)
            # 273 无概率，只有教学约定的拒绝费，不能加入 Brier 分母。
            cases.append((fp_total + fn_total, round(loss / (known + 2), 6),
                          2 * fp_total + fn_total + .5))
        self.assertEqual(cases, [(17, .100401, 27.5), (16, .096714, 25.5),
                                 (18, .105188, 28.5), (17, .101501, 26.5)])
        costs = [cost / (known + 3) for _, _, cost in cases]
        self.assertEqual((min(costs), max(costs)), (.2125, .2375))
        print("063 四种标签下 119 行错 16–18 次，120 行平均成本 0.2125–0.2375")

    def test_074_attention(self):
        """QKV 注意力。验证因果前缀、填充分母与单步头部梯度。"""
        embeddings = {"BOS": 0, "A": 1, "B": -1, "EOS": .5}
        vocab = ("A", "B", "EOS")
        bias = (.5, 0, -1.5)

        def softmax(scores):
            raw = [exp(x - max(scores)) for x in scores]
            return [x / fsum(raw) for x in raw]

        def forward(tokens, b=bias, causal=True):
            xs = [None if t == "PAD" else embeddings[t] + i/4
                  for i, t in enumerate(tokens)]
            for i, x in enumerate(xs):
                if x is None:
                    yield None
                    continue
                visible = xs[:i+1] if causal else xs
                keys = [k for k in visible if k is not None]
                weights = softmax([x*k for k in keys])
                h = fsum(p*k for p, k in zip(weights, keys))
                yield softmax([b[0], b[1]-h, b[2]+2*h])

        def loss(token, b=bias, pad=0):
            inputs = ["BOS", token] + ["PAD"] * pad
            targets = [token, "EOS"] + ["PAD"] * pad
            losses = [-log(row[vocab.index(y)]) for row, y in
                      zip(forward(inputs, b), targets, strict=True) if y != "PAD"]
            self.assertEqual(len(losses), 2)
            return fsum(losses) / len(losses)

        self.assertAlmostEqual(loss("A"), .657242, places=6)
        self.assertAlmostEqual(loss("B"), 2.359286, places=6)
        self.assertEqual(loss("B", pad=1), loss("B"))
        prefix = ["BOS", "B"]
        for causal in (True, False):
            a, e = [list(forward(prefix + [t], causal=causal))[:2] for t in ("A", "EOS")]
            self.assertEqual(a == e, causal)  # 去掉遮罩才能读到不同的第三个值
        for _ in range(4):
            p = list(forward(prefix))[-1]
            prefix.append(vocab[p.index(max(p))])
            if prefix[-1] == "EOS":
                break
        self.assertEqual(prefix[2:], ["A", "EOS"])
        self.assertAlmostEqual(p[2], .606721, places=6)
        h = 1e-5
        for i, expected in enumerate((.005880, .221328, -.227208)):
            plus, minus = list(bias), list(bias)
            plus[i] += h
            minus[i] -= h
            grad = (loss("A", plus) - loss("A", minus)) / (2*h)
            self.assertAlmostEqual(grad, expected, places=6)
        print(f"074 B 样本损失 {loss('B'):.6f}，追加 A、EOS，三维梯度通过中心差分")

    def test_078_transition(self):
        """采样回报与时序差分。穷举四种确定性平稳策略，用精确分数算价值。"""
        gamma = F(9, 10)
        stay = F(4, 5)
        # B 一直等候时的自循环期望，不等于仅等一次就兑现的期望。
        wait_value = (stay - 2*(1-stay)) / (1 - gamma*stay)
        self.assertEqual(wait_value, F(10, 7))
        self.assertEqual(stay*(1 + gamma*4) - 2*(1-stay), F("3.28"))
        threshold = F(3) / (1 + gamma*4)
        for p, explore in [(F(4, 5), "2.68"), (F(3, 5), "1.76"),
                           (F(13, 20), "1.99"), (threshold, "2")]:
            values = {}
            for a, b in product(("safe", "explore"), ("cash", "stay")):
                at_b = 4 if b == "cash" else wait_value
                values[a, b] = 2 if a == "safe" else p*gamma*at_b - (1-p)
            self.assertEqual(values["explore", "cash"], F(explore))
            optimal = {a for (a, b), v in values.items() if v == max(values.values())}
            expected = {"explore"} if p > threshold else {"safe"}
            self.assertEqual(optimal, {"safe", "explore"} if p == threshold else expected)
        print(f"078 分界 {threshold}，p=0.65 时 explore 比 safe 少 0.01")

    def test_081_observation(self):
        """信念状态。按真实状态和信号枚举四种观察后规则，成本为 1。"""
        for left, accuracy, direct, observed in [
            (F(1, 2), F(9, 10), 0, 7), (F(1, 2), F(3, 5), 0, 1),
            (F(99, 100), F(9, 10), F("9.8"), F("8.8")),
        ]:
            joint = {(s, o): prior * (accuracy if s == o else 1-accuracy)
                     for s, prior in enumerate((left, 1-left)) for o in (0, 1)}
            self.assertEqual(sum(joint.values()), 1)
            scores = {policy: sum(prob * (10 if s == policy[o] else -10)
                                  for (s, o), prob in joint.items())
                      for policy in product((0, 1), repeat=2)}
            self.assertEqual(max(scores[0, 0], scores[1, 1]), direct)
            self.assertEqual(max(scores.values()) - 1, observed)
            if left == F(99, 100):
                self.assertEqual(joint[0, 1] / (joint[0, 1] + joint[1, 1]), F(11, 12))
                self.assertEqual(max(scores, key=scores.get), (0, 0))
        print("081 等先验观察净值 7 或 1，左侧先验 99% 时观察使 9.8 降到 8.8")

    def test_202_paths_and_trees(self):
        """序列标签与句法树。直接枚举合法路径和五棵树，不复用动态规划表。"""
        weights = {"OO": 8, "OB": 7, "BO": 1, "BB": 1, "BI": 10}
        total = sum(weights.values())
        self.assertEqual(F(max(weights.values()), total), F(10, 27))
        self.assertEqual(max(weights, key=weights.get), "BI")

        def matches(prediction):
            return sum(w * sum(a == b for a, b in zip(path, prediction))
                       for path, w in weights.items())

        self.assertEqual([matches(path) for path in weights], [24, 23, 21, 20, 22])
        self.assertEqual(max(weights, key=matches), "OO")
        self.assertNotIn("OI", weights)
        self.assertGreater(matches("OI"), matches("OO"))

        def trees(i, j):
            if j == i + 1:
                yield "abcd"[i], []
            for k in range(i + 1, j):
                for a, left in trees(i, k):
                    for b, right in trees(k, j):
                        yield f"({a}{b})", left + right + [(i, j)]

        all_trees = dict(trees(0, 4))
        self.assertEqual(len(all_trees), 5)
        usual, rival = "((ab)(cd))", "((a(bc))d)"
        for middle, winners in [(7, {usual}), (8, {usual, rival}), (9, {rival})]:
            rewards = {(0, 2): 5, (1, 3): middle, (2, 4): 4,
                       (0, 3): 1, (1, 4): 0, (0, 4): 2}
            scores = {t: sum(rewards[s] for s in spans) for t, spans in all_trees.items()}
            self.assertEqual(scores[usual], 11)
            self.assertEqual({t for t, s in scores.items() if s == max(scores.values())},
                             winners)
        print("202 整条选 BI，逐位置合法最优 OO，跨度分 8 并列、9 反超")

    def test_203_generative(self):
        """生成目标。区分两个 KL、判别器的局部梯度和最小去噪误差。"""
        prior = (.5, .5)
        likelihood = (.25, .75)
        joint = [p*x for p, x in zip(prior, likelihood)]
        evidence = sum(joint)
        posterior = [x/evidence for x in joint]

        def kl(q, p):
            return fsum(x * log(x/y) for x, y in zip(q, p))

        for q in (prior, posterior):
            reconstruction = fsum(x * log(y) for x, y in zip(q, likelihood))
            lower = reconstruction - kl(q, prior)
            self.assertAlmostEqual(lower + kl(q, posterior), log(evidence))
            self.assertAlmostEqual(lower, log(sqrt(3)/4) if q == prior else -log(2))

        def losses(theta):
            d = 1/(1 + exp(-(theta**2 - 1)*log(9)))
            return log(1-d), -log(d)

        # 零点的梯度碰巧为零，另测非零点才能揭示把断图梯度填零的问题。
        for theta, expected in [(0, 0), (1, -log(9))]:
            h = 1e-5
            for a, b in zip(losses(theta+h), losses(theta-h)):
                self.assertAlmostEqual((a-b)/(2*h), expected, delta=1e-8)

        # 观察为零，两种条件密度相等，故噪声权重沿用对应的先验。
        noise = {-1: F(3, 4), 1: F(1, 4)}
        errors = {x: sum(p*(x-e)**2 for e, p in noise.items())
                  for x in (F(i, 4) for i in range(-4, 5))}
        best = min(errors, key=errors.get)
        # 平方损失的全局最优点另由条件均值确定，有限网格只作交叉检查。
        self.assertEqual(best, sum(p*e for e, p in noise.items()))
        self.assertEqual((best, errors[best], errors[0]), (F(-1, 2), F(3, 4), 1))
        self.assertNotIn(-best, (-1, 1))
        print("203 下界恒等式与两点梯度核合，去噪猜 −1/2 时误差 3/4，猜零时为 1")


if __name__ == "__main__":
    unittest.main()
