"""用精确分数做小型消元，独立于题中回路计算。只处理本页的单字母编号。"""

from fractions import Fraction as F


def eliminate(rows, rhs):
    """解线性方程。无解返回 None，否则返回一个解和自由变量个数。"""
    width = len(rows[0])
    aug = [list(map(F, row)) + [F(b)] for row, b in zip(rows, rhs, strict=True)]
    pivots = []
    for col in range(width):
        p = len(pivots)
        found = next((k for k in range(p, len(aug)) if aug[k][col]), None)
        if found is None:
            continue
        aug[p], aug[found] = aug[found], aug[p]
        value = aug[p][col]
        aug[p] = [x / value for x in aug[p]]
        for i, row in enumerate(aug):
            if i != p:
                aug[i] = [x - row[col] * y for x, y in zip(row, aug[p])]
        pivots.append(col)

    if any(not any(row[:-1]) and row[-1] for row in aug):
        return None

    # 若不唯一，令所有非主元变量为零，取一组解。
    solution = [F(0)] * width
    for col, row in zip(pivots, aug):
        solution[col] = row[-1]
    return solution, width - len(pivots)


def matrix(points, names):
    """points 只列尚未知的钟，基准钟的偏移已固定为 0。"""
    return [[int(c == v) - int(c == u) for c in points] for u, v in names.split()]


def dot(u, v):
    return sum(x * y for x, y in zip(u, v, strict=True))


def fit(points, names, data):
    """在有理数上解正规方程。小例可行，浮点版本须重新考虑条件数。"""
    rows = matrix(points, names)
    cols = list(zip(*rows))
    gram = [[dot(c, v) for v in cols] for c in cols]
    rhs = [dot(c, data) for c in cols]
    xs, free = eliminate(gram, rhs)
    assert free == 0
    residual = [d - dot(row, xs) for row, d in zip(rows, data, strict=True)]
    assert all(dot(c, residual) == 0 for c in cols)
    return xs, residual, dot(residual, residual)


def one_bad(points, names, data):
    """对每条边增设一个未知加性误差。其余边必须精确满足。"""
    rows = matrix(points, names)
    result = {}
    for i, edge in enumerate(names.split()):
        extended = [row + [int(j == i)] for j, row in enumerate(rows)]
        solved = eliminate(extended, data)
        if solved is None:
            continue
        vector, free = solved
        # 对本页所有例子，原矩阵已固定零点且列满秩。
        # 添加一列后若有自由度，误差可任意取非零值，连带改变部分偏移。
        if free:
            result[edge] = "误差大小不唯一"
        elif vector[-1]:
            result[edge] = vector[:-1], vector[-1]
    return result


def display(xs):
    return ",".join(map(str, xs))


def main():
    design = matrix("ACDEFG", "AB BC CA DE FE")
    _, free = eliminate(design, [2, 1, -3, 4, -2])
    assert free == 2
    assert eliminate(matrix("BCD", "AB BC CD AD"), [4, -1, 2, 6]) is None
    print("第 1 组  自由变量个数", free)

    params, r, sse = fit("BC", "AB BC AC", [8, -1, 1])
    assert params == [6, 3] and r == [2, 2, -2] and sse == 12
    assert fit("BC", "AB BC AC", [2, -2, 0])[2] == 0
    print("第 2 组  B、C 与平方和", display([*params, sse]))

    shared = "AB BC CA BD DA"
    params, r, _ = fit("BCD", shared, [4, 3, -2, 2, -7])
    assert params == [3, 4, 6] and r == [1, 2, 2, -1, -1]
    _, residual, loss = fit("BCD", shared, [0, 2, 1, 2, 1])
    assert residual == [F(3, 2)] + 4 * [F(3, 4)] and loss == F(9, 2)
    print("第 3 组  B、C、D", display(params), "另一个输入的平方和", loss)

    choices = one_bad("BCD", shared, [4, 2, -4, 6, -10])
    assert choices == {"BC": ([4, 4, 10], 2), "CA": ([4, 6, 10], 2)}
    tail = "AB BC CA CD"
    assert one_bad("BCD", tail, [2, 3, -5, 7]) == {"CD": "误差大小不唯一"}
    assert fit("BCD", tail, [2, 3, -5, 7])[2] == 0
    print("第 4 组  可能出错的边", display(choices))

    names = "AB BC CD DA AC DE"
    for delta in [0, 5]:
        data = [2, 3, -1, -4, 9, 2 + delta]
        faults = one_bad("BCDE", names, data)
        assert faults == {"AC": ([2, 5, 4, 6 + delta], 4)}
        params, r, sse = fit("BCDE", names, data)
        assert params == [3, 7, 5, 7 + delta] and r == [-1, -1, 1, 1, 2, 0]
        assert sse == 8
        print("第 30 天  DE 改变量", delta, "一处错误", display(faults["AC"][0]),
              "最小二乘", display(params), "平方和", sse)


if __name__ == "__main__":
    main()
