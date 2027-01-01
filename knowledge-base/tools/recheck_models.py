"""Offline arithmetic and in-memory examples for M11 and M12. Python 3.11+."""
from collections import Counter
from fractions import Fraction as F
from itertools import combinations, product
from math import comb
from statistics import mean, pvariance


def belief_update():
    # Three independent ten-sided draws: initial location, move, observation.
    def counts(red_left, red_right):
        table = Counter()
        for start, move, sensor in product(range(10), repeat=3):
            right = start >= 6 or move < 8
            red = sensor < (red_right if right else red_left)
            table[right, red] += 1
        return table

    t = counts(1, 9)
    red = t[True, True] + t[False, True]
    blue = t[True, False] + t[False, False]
    p_right_red = F(t[True, True], red)
    p_right_blue = F(t[True, False], blue)
    assert red + blue == 1000 and red == 804
    assert p_right_red == F(66, 67) and p_right_blue == F(22, 49)
    changed = counts(4, 6)
    assert F(changed[True, True], changed[True, True] + changed[False, True]) == F(11, 12)
    print("定位｜红色且在右侧", t[True, True], "红色共", red,
          "红后在右侧", p_right_red, "蓝后在右侧", p_right_blue)


def observation_value():
    # A policy (left_signal_action, right_signal_action) can also ignore the signal.
    def score(prior_left, accuracy, cost):
        weighted = Counter()
        for state, probability in enumerate((prior_left, 1 - prior_left)):
            for signal in (0, 1):
                likelihood = accuracy if signal == state else 1 - accuracy
                weighted[state, signal] = probability * likelihood
        values = []
        for actions in product((0, 1), repeat=2):
            gain = sum(p * (10 if actions[signal] == state else -10)
                       for (state, signal), p in weighted.items())
            values.append(gain - cost)
        direct = 20 * max(prior_left, 1 - prior_left) - 10
        return direct, max(values)

    balanced = score(F(1, 2), F(9, 10), 1)
    skewed = score(F(99, 100), F(9, 10), 1)
    assert balanced == (0, 7) and skewed == (F(49, 5), F(44, 5))
    assert score(F(1, 2), F(9, 10), 9) == (0, -1)
    assert score(F(1, 2), F(6, 10), 1) == (0, 1)
    print("先观察吗｜直接与观察后得分，等概率", *balanced,
          "左侧占 99%", *(float(x) for x in skewed))


def weighted_returns():
    # Group all length-n histories by the number of observed R actions.
    def distribution(n, probability):
        result = {}
        for k in range(n + 1):
            estimate = 4 * k / (n * probability)
            result[estimate] = comb(n, k) * probability**k * (1 - probability)**(n - k)
        assert sum(result.values()) == 1
        expected = sum(x * p for x, p in result.items())
        variance = sum((x - expected)**2 * p for x, p in result.items())
        return expected, variance, result[0]

    p = F(1, 10)
    one = distribution(1, p)
    ten = distribution(10, p)
    assert one[:2] == (4, 144) and ten[:2] == (4, F(144, 10))
    assert distribution(1, F(1, 2))[:2] == (4, 16)
    first = next(n for n in range(1, 101) if (1 - p)**n < F(1, 20))
    assert first == 29
    print("重要性估计｜10 条均值的期望", ten[0], "方差", float(ten[1]),
          f"没有 R 的概率 {float(ten[2]):.6f}，降到 5% 以下至少 {first} 条")


def mixed_policy():
    # A grid suffices to check the two analytic optima, both exact grid points.
    candidates = []
    for n in range(101):
        risk_action = F(n, 100)
        failure = risk_action * F(1, 10)
        reward = 5 * (1 - risk_action) + 10 * risk_action
        candidates.append((reward, risk_action, failure))
    penalized = max(candidates, key=lambda row: row[0] - 20 * row[2])
    assert penalized[1] == 1 and penalized[0] - 20 * penalized[2] == 8
    for cap in (F(2, 100), F(5, 100)):
        reward, p, risk = max(row for row in candidates if row[2] <= cap)
        assert risk == cap and p == 10 * cap and reward == 5 + 50 * cap
        print(f"混合策略｜上限 {float(cap):.0%}，选 R 的概率 {float(p):.0%}，"
              f"期望收益 {float(reward):g}")


def prediction_updates():
    # The path A -> B -> terminal yields 0, then 4.
    trajectory = [("A", 0, "B"), ("B", 4, "T")]
    gamma = rate = F(1, 2)
    td = {"A": 1, "B": 2, "T": 0}
    mc = td.copy()
    for state, reward, nxt in trajectory:
        target = reward + gamma * td[nxt]
        td[state] += rate * (target - td[state])
    gain = 0
    for state, reward, _ in reversed(trajectory):
        gain = reward + gamma * gain
        mc[state] += rate * (gain - mc[state])
    assert td["A"] == 1 and mc["A"] == F(3, 2) and td["B"] == mc["B"] == 3
    # Two equiprobable endings, either 0 or 8. Hold the successor estimate fixed.
    sampled = [gamma * reward for reward in (0, 8)]
    biased = [gamma * 2 for _ in (0, 8)]
    assert (mean(sampled), pvariance(sampled)) == (2, 4)
    assert pvariance(biased) == 0 and mean(biased) - mean(sampled) == -1
    print("回报更新｜第一回合 A、B 的估计，在线 TD", td["A"], td["B"],
          "完整回合 MC", float(mc["A"]), mc["B"], "随机结局的 MC 目标方差", pvariance(sampled))


def control_updates():
    values = {"left": 4, "right": 0}
    # Out of ten equally likely tickets, eight are greedy and two explore.
    actions = ["left"] * 8 + ["left", "right"]
    targets = [1 + F(9, 10) * values[action] for action in actions]
    chosen = targets[-1], mean(targets), max(targets)
    updated = [2 + F(1, 2) * (target - 2) for target in chosen]
    assert updated == [F(3, 2), F(78, 25), F(33, 10)]
    terminal = 2 + F(1, 2) * (1 - 2)
    assert terminal == updated[0] < updated[-1]
    print("动作更新｜SARSA、Expected SARSA、Q-learning",
          *(float(q) for q in updated), "真正终止后均为", float(terminal))


def draft_check():
    # Entirely local. The dictionary represents the draft store, not a real service.
    rows = (("a", 20), ("b", 30), ("c", 50))
    drafts = {}

    def save(key, contents, timeout=False):
        if key in drafts:
            return "replay" if drafts[key] == contents else "conflict"
        drafts[key] = contents
        return "outcome_unknown" if timeout else "committed"

    allowed = {"read", "write_draft", "status", "read_draft"}
    actions = ["read", "send", "write_draft", "status", "read_draft"]
    budget, history = 5, []
    source = actual = None
    for action in actions:
        if action not in allowed:
            history.append("denied")
            continue
        assert budget > 0
        budget -= 1
        if action == "read":
            source = rows
            history.append("read")
        elif action == "write_draft":
            history.append(save("k", source, timeout=True))
        elif action == "status":
            history.append("committed" if "k" in drafts else "unknown")
        elif action == "read_draft":
            actual = drafts["k"]
            history.append("verified" if Counter(actual) == Counter(source) else "mismatch")
    assert history == ["read", "denied", "outcome_unknown", "committed", "verified"]
    assert budget == 1
    incorrect = [(("c", 50), ("c", 50)), (("a", 30), ("b", 20), ("c", 50))]
    variants = [actual, *incorrect]
    assert all(sum(amount for _, amount in v) == 100 for v in variants)
    checks = [Counter(v) == Counter(rows) for v in variants]
    assert checks == [True, False, False]
    # Separate probes, outside the original five-action budget.
    assert save("k", rows) == "replay" and save("k", incorrect[1]) == "conflict"
    assert drafts == {"k": rows}
    print("草稿｜五步状态", " → ".join(history), "剩余调用次数", budget,
          "三份同额内容通过核对", sum(checks))


def compliant_successes():
    complete = set(range(8))
    counts = Counter(len(complete.difference(failed)) for failed in combinations(range(10), 3))
    assert set(counts) == {5, 6, 7} and sum(counts.values()) == 120
    assert len(complete.difference({0, 1, 9})) == 6
    print("合规成功｜合格 8 次、越权 3 次，可能合规成功", sorted(counts),
          "两组重叠 2 次时为 6 次")


if __name__ == "__main__":
    belief_update()
    observation_value()
    weighted_returns()
    mixed_policy()
    prediction_updates()
    control_updates()
    draft_check()
    compliant_successes()
