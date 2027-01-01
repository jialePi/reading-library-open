"""用有理数检查坐标下降、成本下界和筛列。

所有向量均以元组给出，cols 按列存储。下面的小网格只能发现反例，
不能排除网格以外更好的解。程序以可行的对偶向量和零间隙证明最优。
"""

from fractions import Fraction as Q
from itertools import product


def dot(a, b):
    return sum(x * y for x, y in zip(a, b, strict=True))


def residual(cols, y, x):
    rows = zip(*cols, strict=True)
    return tuple(y_i - dot(row, x) for y_i, row in zip(y, rows, strict=True))


def cost(cols, y, rate, x):
    r = residual(cols, y, x)
    return Q(dot(r, r), 2) + rate * sum(map(abs, x))


def single(a, y, rate):
    """一列的精确最小化。先处理折角，也涵盖全零列。"""
    assert rate > 0
    d = dot(a, y)
    if abs(d) <= rate:
        return Q(0)
    return Q(d - rate if d > 0 else d + rate, dot(a, a))


def update(cols, y, rate, x, j):
    """j 从 0 数。在残差里还原旧贡献后，更新一列。"""
    r = residual(cols, y, x)
    v = tuple(r_i + x[j] * a_i for r_i, a_i in zip(r, cols[j], strict=True))
    z = single(cols[j], v, rate)
    new = (*x[:j], z, *x[j + 1:])
    assert cost(cols, y, rate, new) <= cost(cols, y, rate, x)
    return new


def feasible(cols, rate, u):
    return all(abs(dot(a, u)) <= rate for a in cols)


def scaled(cols, rate, r):
    largest = max(abs(dot(a, r)) for a in cols)
    if largest <= rate:
        return r
    return tuple(Q(rate, largest) * component for component in r)


def certificate(cols, y, rate, x, u):
    if not feasible(cols, rate, u):
        raise ValueError("某列的点积越界，不能使用这个下界")
    upper = cost(cols, y, rate, x)
    lower = dot(y, u) - Q(dot(u, u), 2)
    diff = tuple(t - z for t, z in zip(residual(cols, y, x), u, strict=True))
    terms = [rate * abs(c) - c * dot(a, u) for c, a in zip(x, cols, strict=True)]
    assert min(terms) >= 0
    assert upper - lower == Q(dot(diff, diff), 2) + sum(terms)
    return upper, lower, upper - lower


def can_drop(a, rate, u, gap):
    # 先验左边为正，再把 λ−|a·u| > ‖a‖√(2G) 平方。
    room = rate - abs(dot(a, u))
    return room > 0 and room * room > dot(a, a) * 2 * gap


def scalar_checks():
    a = (2, -1)
    answers = [single(a, y, 5) for y in ((-8, -1), (3, 1), (7, -1))]
    assert answers == [-2, 0, 2]
    assert single((1,), (2,), 2) == single((10,), (2,), 20) == 0
    assert 10 * single((10,), (2,), 2) == Q(9, 5)
    print("1  单列最优值", *answers)
    for val, target, rate in product(range(-3, 4), range(-5, 6), range(1, 4)):
        cols, y = ((val,),), (target,)
        x = (single(cols[0], y, rate),)
        r = residual(cols, y, x)
        assert certificate(cols, y, rate, x, r)[2] == 0
        for k in range(-20, 21):
            assert cost(cols, y, rate, x) <= cost(cols, y, rate, (Q(k, 4),))


def coordinate_checks():
    cols, y, rate = ((1, 1), (0, 1)), (7, -5), 2
    x = (1, -2)
    values, costs = [], []
    for j in (0, 1, 0, 1):
        x = update(cols, y, rate, x, j)
        values.append(x[j])
        costs.append(cost(cols, y, rate, x))
        if len(values) == 2:
            r = residual(cols, y, x)
            assert tuple(dot(a, r) for a in cols) == (4, -2)
    assert values == [1, -4, 2, -5]
    assert costs[1:3] == [30, 29]
    print("2  新系数", *values, "各步成本", *costs)


def bound_checks():
    cols, y, rate = ((1, 0), (1, 1)), (10, 8), 4
    x = (2, 0)
    u = scaled(cols, rate, residual(cols, y, x))
    report = certificate(cols, y, rate, x, u)
    assert (*u, *report) == (2, 2, 72, 32, 40)
    assert not feasible(cols, rate, (4, 4))
    best = (0, 7)
    result = certificate(cols, y, rate, best, residual(cols, y, best))
    assert result == (33, 33, 0)
    assert report[0] - result[0] == 39
    print("3  缩放后的向量、成本、下界、间隙", *u, *report)
    print("   最优点的成本、下界、间隙", *result)


def screening_checks():
    cols = ((1, 0), (0, 1), (1, -1), (3, -2), (1, -2))
    u = (3, 4)
    # 构造一个与题给间隙相容的例子，筛列本身只使用 u 和间隙。
    gap = certificate(cols, (4, 4), 5, (0,) * len(cols), u)[2]
    assert gap == Q(1, 2)
    dropped = [j for j, a in enumerate(cols, 1) if can_drop(a, 5, u, gap)]
    assert dropped == [1, 3, 4]
    print("4  足以排除的列", *dropped)
    twins = ((1,), (1,))
    for i in range(13):
        x = (Q(i, 4), 3 - Q(i, 4))
        assert certificate(twins, (5,), 2, x, (2,)) == (8, 8, 0)
    assert not can_drop((1,), 2, (2,), 0)


def new_column():
    cols = ((1, 0), (0, 1), (3, 1))
    y = (35, 1)
    old = (32, 0)
    u = residual(cols[:2], y, old)
    assert certificate(cols[:2], y, 3, old, u) == (101, 101, 0)
    assert can_drop(cols[1], 3, u, 0)
    assert not feasible(cols, 3, u)
    first = update(cols, y, 3, (*old, 0), 2)
    assert first[2] == Q(7, 10)
    assert residual(cols, y, first) == (Q(9, 10), Q(3, 10))
    assert update(cols, y, 3, first, 0) != first

    smaller = cols[::2]
    forced = certificate(smaller, y, 3, (11, 7), (3, -6))
    full = certificate(cols, y, 3, (0, -7, 11), (2, -3))
    assert forced[2] == full[2] == 0
    assert forced[0] == Q(153, 2) and full[0] == Q(121, 2)
    assert forced[0] - full[0] == 16
    # 另从整数网格中找成本最低的组合，交叉检查列顺序和符号。
    grid = product(range(33), range(-10, 4), range(14))
    best = min((cost(cols, y, 3, x), x) for x in grid)
    assert best == (full[0], (0, -7, 11))
    print("复测  强制删列与允许重选的最优成本", forced[0], full[0])


if __name__ == "__main__":
    scalar_checks()
    coordinate_checks()
    bound_checks()
    screening_checks()
    new_column()
