"""Backward planning, offline learning and paired evaluation of a two-step sorter."""
from dataclasses import dataclass
from fractions import Fraction
from random import Random
from statistics import mean


@dataclass(frozen=True)
class Policy:
    desk: str
    room: str


# A log row is (state, action, reward, next state). Only "room" is nonterminal.
LOG = ([("desk", "direct", 3, "done")] * 8
       + [("desk", "send", 0, "room")] * 20
       + [("room", "manual", 2, "done")] * 10
       + [("room", "auto", 6, "done")] * 6
       + [("room", "auto", -2, "stuck")] * 4)
OLD, NEW = Fraction(3, 4), Fraction(3, 8)


def choose(values):
    room = "auto" if values["auto"] > values["manual"] else "manual"
    desk = "send" if values["send"] > values["direct"] else "direct"
    return Policy(desk, room)


def plan(p):
    auto = 6 * p - 2 * (1 - p)
    values = {"auto": auto, "manual": 2, "send": max(2, auto), "direct": 3}
    return choose(values), values


def learn(rows):
    """One backward pass using only the observed transitions."""
    values = {}
    continuation = {"done": 0, "stuck": 0}
    for state, actions in (("room", ("manual", "auto")), ("desk", ("direct", "send"))):
        for action in actions:
            targets = [reward + continuation[nxt]
                       for s, a, reward, nxt in rows if (s, a) == (state, action)]
            if not targets:
                raise ValueError(f"Unobserved state and action: {state}, {action}")
            values[action] = Fraction(sum(targets), len(targets))
        continuation[state] = max(values[a] for a in actions)
    return choose(values), values


def rollout(policy, p, u):
    if policy.desk == "direct":
        return [("desk", "direct", 3, "done")]
    first = ("desk", "send", 0, "room")
    if policy.room == "manual":
        last = ("room", "manual", 2, "done")
    elif u < p:
        last = ("room", "auto", 6, "done")
    else:
        last = ("room", "auto", -2, "stuck")
    return [first, last]


def evaluate(policy, p, draws):
    episodes = [rollout(policy, p, u) for u in draws]
    rewards = [sum(step[2] for step in path) for path in episodes]
    failures = sum(path[-1][-1] == "stuck" for path in episodes)
    return mean(rewards), failures


def main():
    planned, plan_values = plan(OLD)
    learned, learned_values = learn(LOG)
    assert planned == Policy("send", "auto")
    assert learned == Policy("direct", "auto")
    print(planned, plan_values)
    print(learned, learned_values)
    assert plan(Fraction(1, 2))[0].room == "manual"
    assert plan(Fraction(5, 8))[0].desk == "direct"
    assert rollout(planned, OLD, 0.75)[-1][-1] == "stuck"
    for seed in (21, 22, 23):
        rng = Random(seed)
        draws = [rng.random() for _ in range(100)]
        for p in (OLD, NEW):
            score, failures = evaluate(planned, p, draws)
            assert abs(score - (6 - 8 * failures / 100)) < 1e-12
            baseline = evaluate(learned, p, draws)
            assert baseline == (3, 0)
            print(seed, p, "规划", score, failures, "样本学习", *baseline)
        if seed == 21:
            print("第 2 回合", draws[1])
            for p in (OLD, NEW):
                print(p, rollout(planned, p, draws[1]))

    # Separate training intervention, after both evaluations.
    revised = LOG[:-1] + [("room", "auto", 6, "done")]
    changed, values = learn(revised)
    assert changed == planned and values["auto"] == Fraction(18, 5)
    print("单独改训练样本", changed, values)


if __name__ == "__main__":
    main()
