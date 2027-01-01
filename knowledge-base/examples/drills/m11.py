"""M11 局部机制复算。标量小算例用中心差分独立核对；不代替整网训练。"""

from math import exp, isclose, log, sqrt
from statistics import mean


def close(x, y):
    if not isclose(x, y, rel_tol=1e-7, abs_tol=1e-8):
        raise AssertionError((x, y))


def diff(f, x, h=1e-5):
    return (f(x + h) - f(x - h)) / (2*h)


def replaced(xs, j, x):
    return [x if i == j else v for i, v in enumerate(xs)]


def softmax(scores):
    top = max(scores)
    weights = [exp(x - top) for x in scores]
    return [w/sum(weights) for w in weights]


def attend(scores, values):
    return sum(p*v for p, v in zip(softmax(scores), values, strict=True))


def check_score():
    for scores, values in (
        ([log(2), 0, 0], [2, 0, 8]),
        ([0, 0], [5, 5]),
        ([0, 0], [-1, 1]),
        ([1000, 998, 999], [3, 8, 1]),
    ):
        m = attend(scores, values)
        ds = []
        for j, p in enumerate(softmax(scores)):
            analytic = p*(values[j]-m)
            numeric = diff(lambda x: attend(replaced(scores, j, x), values), scores[j])
            close(analytic, numeric)
            ds.append(numeric)
        close(sum(ds), 0)
        if values == [2, 0, 8]:
            close(ds[2], 1.25)
        print("分数梯度", [round(g, 7) for g in ds])


def forecast(q, k, v):
    """索引从零算起，只为可见的列计算分数。"""
    return [attend([qi*key for key in k[:i+1]], v[:i+1]) for i, qi in enumerate(q)]


def loss(pred, targets):
    return sum((a-b)**2/2 for a, b in zip(pred, targets, strict=True) if b is not None)


def check_grad(q, k, v, targets, j, expected):
    m = forecast(q, k, v)
    contributions = []
    for i, y in enumerate(targets):
        if i < j or y is None:
            continue
        p = softmax([q[i]*t for t in k[:i+1]])[j]
        g = m[i] - y
        contributions.append((g*p*(v[j]-m[i])*q[i], g*p))
    dk = diff(lambda key: loss(forecast(q, replaced(k, j, key), v), targets), k[j])
    dv = diff(lambda val: loss(forecast(q, k, replaced(v, j, val)), targets), v[j])
    close(sum(x for x, _ in contributions), dk)
    close(sum(y for _, y in contributions), dv)
    close(dk, expected[0])
    close(dv, expected[1])
    print("各行对键、值的贡献", contributions, "合计", round(dk, 8), round(dv, 8))


def check_tied():
    def objective(query, key, val):
        m = attend([0, query*key-1], [2, 4*val])
        return (m-2)**2 / 2

    parts = [diff(lambda z: objective(*replaced([1, 1, 1], j, z)), 1) for j in range(3)]
    for x, y in zip(parts, [0.5, 0.5, 2]):
        close(x, y)
    close(diff(lambda z: objective(z, z, z), 1), sum(parts))
    print("共享变量的三路梯度", [round(g, 7) for g in parts])


def normalize(row, eps=0):
    mu = mean(row)
    std = sqrt(mean([(a-mu)**2 for a in row]) + eps)
    if std == 0:
        raise ValueError("常量行需要正的 epsilon")
    return [(a-mu)/std for a in row]


def check_norm():
    x = [6, -2]
    a, b = normalize(x)
    assert [x[0] + 3*b, x[1] + a+b] == [3, -2]
    assert normalize([1, 1], 1e-5) == [0, 0]
    for second in ([3, 1], [-1, 5]):
        inputs = [[1, 3], second]
        rows = [normalize(row) for row in inputs]
        columns = [normalize(col) for col in zip(*inputs)]
        wrong = [col[0] for col in columns]
        assert rows[0] == [-1, 1]
        assert wrong == ([-1, 1] if second == [3, 1] else [1, -1])
        print("第一行按特征轴与时间轴归一化", rows[0], wrong)


def check_cache():
    common = 0
    for a, b in zip("甲乙丙丁戊", "甲乙己丁戊庚"):
        if a != b:
            break
        common += 1
    assert (6-common)*2*2*(3+2) == 80

    def prefix_means(row):
        return [mean(row[:i+1]) for i in range(len(row))]

    old = prefix_means([6, 0, 3])
    new = prefix_means([0, 0, 3])
    stale = replaced(new, 1, old[1])
    close(prefix_means(new)[-1], 1/3)
    close(prefix_means(stale)[-1], 4/3)
    print("缓存位置 2 未失效时与正确的中间层", stale, new)


def check_review():
    q = [1, 1, 1]
    k, v, targets = [0, 0, 0], [2, 7, 0], [None, 4, 4]
    oldk, oldv = [0, log(2), 0], [2, 5, 0]
    new = forecast(q, k, v)
    stale = forecast(q, oldk, oldv)
    close(new[-1], stale[-1])
    close(loss(new, targets), 5/8)
    close(loss(stale, targets), 1/2)
    check_grad(q, k, v, targets, 1, (-17/24, -1/12))
    q[-1] = 0
    close(forecast(q, k, v)[-1], 3)
    close(forecast(q, oldk, oldv)[-1], 7/3)
    print("改查询之前", new, stale, "改后末位", 3, 7/3)


if __name__ == "__main__":
    check_score()
    check_grad([-1, 1, 2], [0, 0, 0], [0, 4, 2], [0, 0, -1], 0, (-6, 2))
    check_tied()
    check_norm()
    check_cache()
    check_review()
