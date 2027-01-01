"""按冻结的尺度、中心与分层独立复算。只使用讲义中的自拟输入。"""

from fractions import Fraction as F
from itertools import combinations, product
from statistics import mean


def check_scale():
    def distance(point, center, scale):
        return sum(F(p - q, s) ** 2 for p, q, s in zip(point, center, scale, strict=True))

    winners = [k for k in range(1, 12)
               if k * (1 - 0)**2 + (1 - 8)**2 < k * (1 - 4)**2 + (1 - 0)**2]
    assert min(winners) == 7
    centers = [(0, 0), (10, 10)]

    def predict(batch, scale):
        return [min(centers, key=lambda c: distance(x, c, scale)) for x in batch]

    alone = [(9, 2)]
    together = [*alone, (100, 5)]
    assert predict(alone, (10, 10))[0] == predict(together, (10, 10))[0] == (10, 10)
    assert predict(together, (100, 10))[0] == (0, 0)
    print("最小整数权重", min(winners), "改动尺度后的反例通过")


def fit_1d(points, centers):
    """两组更新至稳定。拒绝空组，本例不需要补中心。"""
    points = list(map(F, points))
    for _ in range(30):
        split = [min(centers, key=lambda c: ((x-c)**2, c)) for x in points]
        groups = [[x for x, key in zip(points, split) if key == c] for c in centers]
        assert all(groups)
        updated = tuple(mean(g) for g in groups)
        if centers == updated:
            return centers, sum((x-c)**2 for x, c in zip(points, split))
        centers = updated
    raise AssertionError("迭代次数异常")


def best_partition(points):
    """枚举所有非空二分，不假定最优分组在数轴上连续。"""
    costs = []
    for mask in product((0, 1), repeat=len(points)):
        if len(set(mask)) < 2:
            continue
        cost = 0
        for label in (0, 1):
            group = [F(x) for x, m in zip(points, mask) if m == label]
            center = mean(group)
            cost += sum((x-center)**2 for x in group)
        costs.append(cost)
    return min(costs)


def check_optimization():
    assert fit_1d([0, 1, 5, 6, 10], (0, 10)) == ((2, 8), 22)
    points = [0, 4, 5, 10]
    left = fit_1d(points, (0, 5))
    right = fit_1d(points, (5, 10))
    assert left == ((0, F(19, 3)), F(62, 3))
    assert right == ((3, 10), 14)
    assert right[1] == best_partition(points) < left[1]
    print("两个停机结果的 SSE", left[1], right[1])


def pairs(labels):
    return {(i, j) for i, j in combinations(range(len(labels)), 2)
            if labels[i] == labels[j]}


def check_stability():
    old, new = pairs("AAABBC"), pairs("XYYXXZ")
    assert (len(old & new), len(old | new)) == (2, 6)
    old, new = pairs("AABCDEFGHI"), pairs("ABACDEFGHI")
    assert not old & new
    assert 45 - len(old ^ new) == 43
    print("六台的交集、并集", len(pairs("AAABBC") & pairs("XYYXXZ")),
          len(pairs("AAABBC") | pairs("XYYXXZ")))


def check_weighting():
    assert mean([F(1, 8), *[F(4, 8)] * 3]) == F(13, 32)
    ranges = []
    for rate in (F("0.2"), F("0.5")):
        cases = [F(3, 5)*rate + F(2, 5)*unknown for unknown in (0, 1)]
        ranges.append(cases)
    assert ranges == [[F("0.12"), F("0.52")], [F("0.30"), F("0.70")]]
    assert ranges[0][0] < ranges[1][1] and ranges[1][0] < ranges[0][1]
    print("换班错误率范围", [[str(x) for x in r] for r in ranges])


def quantize(points, dictionary):
    labels = [min(dictionary, key=lambda c: (abs(x - c), c)) for x in points]
    return labels, sum((x - y)**2 for x, y in zip(points, labels))


def check_review():
    east, west = [0, 1], [2, 5, 9, 11]
    a, b = (0, 8), (2, 10)
    assert quantize([4], a)[0] == [0] and quantize([6], b)[0] == [2]
    ix, sx = quantize(east + west, a)
    iy, sy = quantize(east + west, b)
    assert (sx, sy) == (24, 16)
    assert F(len(pairs(ix) & pairs(iy)), len(pairs(ix) | pairs(iy))) == F(4, 9)
    # 显式组成 12 条东区、4 条西区的目标总体，独立核对加权公式。
    for district, expected in ((east * 6, (29, 41)), ([2] * 12, (71, 11))):
        data = district + west
        totals = tuple(quantize(data, d)[1] for d in (a, b))
        assert totals == expected
        print("换区后每条损失", *(F(t, len(data)) for t in totals))


if __name__ == "__main__":
    check_scale()
    check_optimization()
    check_stability()
    check_weighting()
    check_review()
