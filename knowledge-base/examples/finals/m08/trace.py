"""M08 加权预算题。用分数保留每一次投影和停止判断的精确值。"""

from fractions import Fraction as F


def objective(x, y):
    return F(1, 2) * (x - 4)**2 + (y - 1)**2


def certificate(budget):
    """固定题面目标下的乘子和下界。不用于迭代更新。"""
    budget = F(budget)
    if budget <= 2:
        price = 4 - budget
    elif budget < 5:
        price = 2 * (5 - budget) / 3
    else:
        price = F(0)
    x = max(F(0), 4 - price)
    y = max(F(0), 1 - price / 2)
    return price, objective(x, y) + price * (x + y - budget)


def next_point(x, y, budget):
    # 步长 1/2。本题的试探点两坐标非负，故只需检查斜边。
    u = x - (x - 4) * F(1, 2)
    v = y - (y - 1)
    if u + v <= budget:
        return u, v
    # 先投到直线，再把横坐标限制在边段内。
    x_new = min(budget, max(F(0), (u - v + budget) / 2))
    return x_new, budget - x_new


def solve(budget, cap):
    """接受整数或 Fraction 型预算，cap 是允许接受的更新次数。"""
    if type(budget) not in (int, F) or budget < 0:
        raise ValueError("budget 必须是非负整数或非负 Fraction")
    if type(cap) is not int or cap < 0:
        raise ValueError("cap 必须是非负整数")
    budget = F(budget)
    price, lower = certificate(budget)
    x = y = F(0)
    rows = []
    for k in range(cap + 1):
        u, v = next_point(x, y, budget)
        violation = max(F(0), -x, -y, x + y - budget)
        norm = 2 * max(abs(x - u), abs(y - v))
        value = objective(x, y)
        gap = value - lower
        rows.append((k, x, y, violation, norm, value, price, lower, gap))
        if violation == 0 and 0 <= gap <= F(1, 100) and norm <= F(1, 20):
            return "converged", rows
        if k == cap:
            return "max_iterations", rows
        x, y = u, v


def check():
    # 事先独立手算的 (预算, 最优点, 下界)，包括两个分段交界处。
    for b, x, y, best in [
        (0, 0, 0, 9),
        (1, 1, 0, F(11, 2)),
        (2, 2, 0, 3),
        (F(7, 2), 3, F(1, 2), F(3, 4)),
        (5, 4, 1, 0),
        (6, 4, 1, 0),
    ]:
        assert next_point(F(x), F(y), F(b)) == (x, y)
        status, rows = solve(b, 20)
        assert status == "converged"
        assert all(row[3] == 0 and row[7] == best and row[8] >= 0 for row in rows)
        assert all(a[5] >= z[5] for a, z in zip(rows, rows[1:]))
    status, rows = solve(F(7, 2), 3)
    assert status == "max_iterations"
    assert rows[-1] == (3, F(47, 16), F(9, 16), 0, F(3, 32),
                        F(387, 512), 1, F(3, 4), F(3, 512))
    status, rows = solve(F(7, 2), 4)
    assert status == "converged"
    assert rows[-1] == (4, F(191, 64), F(33, 64), 0, F(3, 128),
                        F(6147, 8192), 1, F(3, 4), F(3, 8192))
    assert solve(0, 0)[0] == "converged"
    assert solve(1, 0)[0] == "max_iterations"
    for bad in [(-1, 10), (1, -1), (True, 2), (1, False)]:
        try:
            solve(*bad)
        except ValueError:
            continue
        raise AssertionError(bad)


if __name__ == "__main__":
    check()
    for B, cap in [(1, 20), (F(7, 2), 20), (6, 20), (F(7, 2), 3), (0, 0)]:
        status, history = solve(B, cap)
        print(f"\nB={B} cap={cap} {status}")
        print("k x y violation G_inf f lambda lower gap")
        for row in history:
            print(*row)
    try:
        solve(-1, 20)
    except ValueError as exc:
        print(f"\nB=-1 cap=20 {exc}")
