"""Sample-only Q-learning, then independent on-policy evaluation in a tiny MDP."""

import json
import math
import random
import statistics


ACTIONS = {"A": ("safe", "explore"), "B": ("cash", "stay")}
GAMMA = .9


def transition(state, action, rng, a_success=.8):
    # The environment uses this probability; Q updates below use only sampled transitions.
    if not 0 <= a_success <= 1:
        raise ValueError("A explore success probability must be in [0,1]")
    if (state, action) == ("A", "safe"):
        return "T", 2.0
    if (state, action) == ("A", "explore"):
        return ("B", 0.0) if rng.random() < a_success else ("T", -1.0)
    if (state, action) == ("B", "cash"):
        return "T", 4.0
    if (state, action) == ("B", "stay"):
        return ("B", 1.0) if rng.random() < .8 else ("T", -2.0)
    raise ValueError((state, action))


def greedy(q, state):
    return max(ACTIONS[state], key=lambda action: q[state, action])


def train(seed, episodes=4000, epsilon=.2, alpha=.1, a_success=.8):
    rng = random.Random(seed)
    q = {(state, action): 0.0 for state, actions in ACTIONS.items() for action in actions}
    visits = {key: 0 for key in q}
    truncated = 0
    for _ in range(episodes):
        state = "A"
        for step in range(200):
            action = rng.choice(ACTIONS[state]) if rng.random() < epsilon else greedy(q, state)
            visits[state, action] += 1
            next_state, reward = transition(state, action, rng, a_success)
            target = reward if next_state == "T" else reward + GAMMA * max(q[next_state, a] for a in ACTIONS[next_state])
            q[state, action] += alpha * (target - q[state, action])
            if next_state == "T":
                break
            state = next_state
        else:
            truncated += 1  # Limit is a data-collection cutoff, not a terminal transition.
    return q, visits, truncated


def evaluate(q, seed, episodes=2000, a_success=.8):
    rng = random.Random(seed)
    returns = []
    truncated = 0
    for _ in range(episodes):
        state = "A"
        gain = 0.0
        for step in range(200):
            action = greedy(q, state)  # No exploratory actions during this evaluation.
            state, reward = transition(state, action, rng, a_success)
            gain += (GAMMA ** step) * reward
            if state == "T":
                break
        else:
            truncated += 1
        returns.append(gain)
    mean = statistics.fmean(returns)
    se = statistics.stdev(returns) / math.sqrt(episodes)
    return {"mean": round(mean, 4), "se": round(se, 4),
            "approx_95_interval": [round(mean - 1.96 * se, 4), round(mean + 1.96 * se, 4)],
            "truncated": truncated}


def exact_benchmark(a_success=.8):
    # Analysis only. This known-model calculation is never used by train().
    b_cash = 4.0
    b_stay_if_cash_next = .8 * (1 + GAMMA * b_cash) + .2 * -2
    a_safe = 2.0
    a_explore_if_cash_next = a_success * GAMMA * b_cash + (1 - a_success) * -1
    return {"B_cash": b_cash, "B_stay_using_4": round(b_stay_if_cash_next, 4),
            "A_safe": a_safe, "A_explore_using_4": round(a_explore_if_cash_next, 4)}


def report():
    runs = []
    for seed in range(11, 16):
        q, visits, train_truncated = train(seed)
        runs.append({"train_seed": seed, "policy": {s: greedy(q, s) for s in ACTIONS},
                     "visits": {f"{s}:{a}": visits[s, a] for s, actions in ACTIONS.items() for a in actions},
                     "train_truncated": train_truncated,
                     "held_out": evaluate(q, seed + 10000)})
    return {"known_model_benchmark_for_analysis_only": exact_benchmark(),
            "safe_policy_value": 2.0, "runs": runs}


if __name__ == "__main__":
    print(json.dumps(report(), ensure_ascii=False, indent=2))
