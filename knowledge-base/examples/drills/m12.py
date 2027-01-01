"""在纸上画笔的离散规则里穷举动作。没有接入设备，也没有训练估计器。"""

from fractions import Fraction
from itertools import product

ACTIONS = (-1, 0, 1)
GAMMA = Fraction(1, 2)


def move(state, action):
    """立即执行。"""
    x, v = state
    v += action
    return x + v, v


def delayed(state, action):
    """等待区里的动作先执行。"""
    x, v, pending = state
    return *move((x, v), pending), action


def replay(step, start, commands):
    states = [start]
    for cmd in commands:
        states.append(step(states[-1], cmd))
    return states


def successes(step, start, horizon):
    """枚举每种长度，排除越界和已在更早帧停稳的序列。"""
    goal = (0,) * len(start)
    for n in range(1, horizon + 1):
        for actions in product(ACTIONS, repeat=n):
            states = replay(step, start, actions)
            if states[-1] != goal or goal in states[:-1]:
                continue
            if all(s[0] <= 0 for s in states):
                yield actions


def target(reward, successor_value, *, terminated, truncated):
    # 这里的 successor_value 总是重置前下一状态的值。
    # truncated 单独记录。只因采集器写满而截断时，不清除后续项。
    return reward if terminated else reward + GAMMA * successor_value


def discounted(rewards):
    return sum(r * GAMMA**i for i, r in enumerate(rewards))


def check_immediate():
    states = replay(move, (-3, 2), (-1, 0, 1, -1))
    print("1A 逐帧状态", states)
    assert states == [(-3, 2), (-2, 1), (-1, 1), (1, 2), (2, 1)]
    for previous in (-1, 1):
        s = (0, 0 - previous)
        assert list(successes(move, s, 1)) == [(previous,)]

    # 头 6 帧内，所有轨迹都不可能在第 6 帧之前停下。
    # 即使第 6 帧仍未停，第 5 帧也已经至少到达位置 3。
    for actions in product(ACTIONS, repeat=6):
        states = replay(move, (-12, 6), actions)
        assert all(v > 0 for x, v in states[:6])
        assert states[5][0] >= 3
    assert replay(move, (-12, 6), (-1,) * 6)[-1] == (3, 0)

    wins = list(successes(move, (-5, 2), 4))
    assert (0, 0, -1, -1) in wins and min(map(len, wins)) == 4
    print("2B 最短过关动作", wins)


def check_delayed():
    states = replay(delayed, (-3, 1, 1), (-1, 0, -1))
    assert states == [(-3, 1, 1), (-1, 2, -1), (0, 1, 0), (1, 1, -1)]
    print("3A 带等待区的状态", states)
    assert list(successes(delayed, (-1, 1, 0), 2)) == [(-1, 0)]
    assert not list(successes(delayed, (-1, 1, -1), 2))


def check_updates():
    rows = [(4, 100, True, False), (-1, 6, False, False), (-1, 8, False, True)]
    targets = [
        target(r, value, terminated=done, truncated=cut)
        for r, value, done, cut in rows
    ]
    assert targets == [4, 2, 3]
    assert target(4, 100, terminated=True, truncated=True) == 4
    print("4A 一步目标", *targets)

    old = 4
    estimates = [
        target(-1, 10, terminated=False, truncated=True),
        target(-1, 10, terminated=True, truncated=True),
        target(-1, 18, terminated=False, truncated=True),
    ]
    updates = [old + Fraction(y - old, 2) for y in estimates]
    assert updates == [4, Fraction(3, 2), 6]
    print("4B 正确、误判终止、误接下一局", *updates)


def check_retest():
    start = (-3, 2, 0)
    wins = list(successes(delayed, start, 3))
    assert wins == [(-1, -1, 0)]
    states = replay(delayed, start, wins[0])
    assert states == [start, (-1, 2, -1), (0, 1, -1), (0, 0, 0)]
    # 只查位置的错误裁判在第 2 帧就发奖。
    assert next(i for i, state in enumerate(states) if state[0] == 0) == 2
    rewards = [4 if s == (0, 0, 0) else -1 for s in states[1:]]
    expected = target(rewards[1], rewards[2], terminated=False, truncated=True)
    mistaken = target(rewards[1], rewards[2], terminated=True, truncated=True)
    assert (expected, mistaken) == (1, -1)
    assert discounted(rewards) == rewards[0] + GAMMA * expected == Fraction(-1, 2)
    assert discounted(rewards[:2]) == rewards[0] + GAMMA * mistaken == Fraction(-3, 2)
    print("复测 成功轨迹", states)
    print("完整、误判截断的回报", discounted(rewards), discounted(rewards[:2]))

    other = (-3, 2, -1)
    assert not list(successes(delayed, other, 3))
    assert (0, 0, -1, 0) in list(successes(delayed, other, 4))
    print("改变初始等待动作后的四帧方案", replay(delayed, other, (0, 0, -1, 0)))


if __name__ == "__main__":
    check_immediate()
    check_delayed()
    check_updates()
    check_retest()
