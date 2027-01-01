"""《一个滑杆，三块色板》参考实现。运行本文件复算纸笔题。"""

from math import isclose


def _check_rows(rows):
    if not rows or any(len(row) != 3 for row in rows):
        raise ValueError("至少一块色板，每行须含 A、B、目标")


def measure(rows, x):
    """B1 每行使用同一个滑杆位置，残差保留方向。"""
    _check_rows(rows)
    if not 0 <= x <= 1:
        raise ValueError("滑杆位置须在 0 和 1 之间")
    levels = []
    errors = []
    for a, b, goal in rows:
        y = (1 - x) * a + x * b
        levels.append(y)
        errors.append(y - goal)
    return levels, errors


def slope(rows, x):
    """B2 均方误差的导数。"""
    _, errors = measure(rows, x)
    total = 0
    for (a, b, _), error in zip(rows, errors, strict=True):
        total += 2 * error * (b - a)
    return total / len(rows)


def fit(rows):
    """B2 配方求最小值。所有位置相同时，选最左端。"""
    _check_rows(rows)
    s = g = 0
    for a, b, goal in rows:
        e = a - goal
        d = b - a
        s += d * d
        g += e * d

    if s == 0:
        x = 0
    else:
        x = min(1, max(0, -g / s))

    # 用选定位置重新计算各行，避免拿范围外的顶点代算损失。
    _, errors = measure(rows, x)
    return x, sum(r * r for r in errors) / len(rows)


def risk(rows, x, lo, hi, tol):
    """B3 所有色板共享同一次均匀偏移。固定偏移单独处理。"""
    if lo > hi or tol < 0:
        raise ValueError("偏移区间颠倒或容差为负")
    _, errors = measure(rows, x)
    midpoint = (lo + hi) / 2
    width = hi - lo
    total = 0
    left, right = lo, hi
    for r in errors:
        total += (r + midpoint) ** 2
        left = max(left, -tol - r)
        right = min(right, tol - r)
    expected = total / len(rows) + width**2 / 12
    if width == 0:
        probability = 1 if left <= right else 0
    else:
        probability = max(0, right - left) / width
    return expected, probability


def main():
    poster = [[4, 8, 8], [7, 5, 7], [5, 5, 5]]
    print("B1 亮度与残差", measure(poster, 0.5))
    swapped = [[b, a, goal] for a, b, goal in poster]
    assert measure(poster, 0.25) == measure(swapped, 0.75) == ([5, 6.5, 5], [-3, -0.5, 0])

    print("B2 中点导数", slope(poster, 0.5), "无偏移时的最优位置与均方误差", fit(poster))
    assert fit([[4, 4, 2]]) == (0, 4)
    assert fit([[4, 6, 7]]) == (1, 1)
    assert fit([[4, 6, 2]]) == (0, 4)
    assert isclose(fit(poster)[1], 16 / 15)

    lo, hi, tol = -1, 3, 2
    midpoint = (lo + hi) / 2
    shifted = [[a, b, goal - midpoint] for a, b, goal in poster]
    x_low_loss, adjusted = fit(shifted)
    assert isclose(adjusted, 2 / 5)
    # 本例的两个下界为 2-4x 和 -2+2x。只在此海报上用它们的交点。
    x_high_pass = (2 - (-2)) / (4 + 2)
    print("B3 位置、期望均方误差、同时合格概率")
    for x in (0.5, x_low_loss, x_high_pass):
        loss, probability = risk(poster, x, lo, hi, tol)
        print(f"   {x:.6f}   {loss:.6f}   {probability:.6f}")

    assert isclose(x_low_loss, 7 / 10)
    low_loss = risk(poster, x_low_loss, lo, hi, tol)
    high_pass = risk(poster, x_high_pass, lo, hi, tol)
    assert isclose(high_pass[0] - low_loss[0], 1 / 135)
    assert isclose(high_pass[1] - low_loss[1], 1 / 60)
    point = [[2, 2, 1], [2, 2, 3]]
    assert risk(point, 0.5, -1, 1, 1)[1] == 0
    assert risk(point, 0.5, 0, 0, 1)[1] == 1


if __name__ == "__main__":
    main()
