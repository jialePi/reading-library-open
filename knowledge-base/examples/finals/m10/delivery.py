"""Two decisions at dispatch. Run with Python 3.11+ and no extra files."""
from fractions import Fraction
from heapq import heappop, heappush
from itertools import count


EDGES = {
    "S": [("A", 4), ("B", 2), ("G", 10)],
    "A": [("D", 2)],
    "B": [("A", 1), ("D", 6)],
    "D": [("G", 3)],
    "G": [],
}
TRAIN = [(0, 0, 0), (0, 0, 0), (1, 1, 0), (1, 1, 1),
         (2, 0, 0), (2, 1, 1), (3, 0, 1), (3, 1, 1)]
VALID = [(1, 1, 0), (3, 0, 1), (0, 0, 0), (2, 1, 0)]
TEST_X = [(3, 0), (1, 1), (0, 0), (2, 1)]


def paths(v):
    """Independent oracle: enumerate all suffixes in this small acyclic graph."""
    if v == "G":
        yield "G", 0
    for w, cost in EDGES[v]:
        for suffix, remaining in paths(w):
            yield v + suffix, cost + remaining


def search(h):
    serial = count()
    queue = [(h["S"], next(serial), 0, "S")]
    best = {"S": 0}
    log = []
    while queue:
        priority, _, cost, route = heappop(queue)
        v = route[-1]
        if cost != best[v]:
            continue
        log.append((v, cost, priority))
        if v == "G":
            return route, cost, log
        for w, weight in EDGES[v]:
            new = cost + weight
            if w not in best or new < best[w]:
                best[w] = new
                heappush(queue, (new + h[w], next(serial), new, route + w))
    raise ValueError("No route")


def group(name, x, rain):
    if name == "Q":
        return int(x >= 2)
    if name == "R":
        return rain
    if name == "base":
        return 0
    raise ValueError("Unknown model")


def fit(name, rows):
    buckets = {}
    for x, rain, label in rows:
        buckets.setdefault(group(name, x, rain), []).append(label)
    return {k: Fraction(sum(labels), len(labels)) for k, labels in buckets.items()}


def predict(name, rates, inputs, miss_cost):
    guesses = []
    for x, rain in inputs:
        q = rates[group(name, x, rain)]
        guesses.append(int(1 - q <= miss_cost * q))
    return guesses


def loss(guesses, labels, miss_cost):
    return sum(0 if g == y else miss_cost if y else 1
               for g, y in zip(guesses, labels, strict=True))


def freeze(training, validation, inputs, miss_cost):
    # The test labels are not available to this function.
    models = ["Q", "R", "base"]
    rates = {name: fit(name, training) for name in models}
    checks = {}
    for name in models:
        guesses = predict(name, rates[name], [(x, r) for x, r, _ in validation], miss_cost)
        checks[name] = loss(guesses, [y for _, _, y in validation], miss_cost)
    winner = min(("Q", "R"), key=checks.get)
    frozen = {m: predict(m, rates[m], inputs, miss_cost) for m in (winner, "base")}
    return winner, checks, frozen


def main():
    h = {v: 0 if v == "G" else min(len(route) - 1 for route, _ in paths(v)) + 2
         for v in EDGES}
    assert all(h[v] <= min(cost for _, cost in paths(v)) for v in EDGES)
    assert all(h[v] <= cost + h[w] for v in EDGES for w, cost in EDGES[v])
    route, total, log = search(h)
    assert (route, total) == min(paths("S"), key=lambda pair: pair[1])
    print("正常", route, total, log)
    alternative = search({**h, "B": 8})
    assert alternative[:2] == ("SADG", 9)
    print("高估", *alternative)
    selected, valid, guesses = freeze(TRAIN, VALID, TEST_X, 2)
    assert valid == {"Q": 1, "R": 4, "base": 3} and selected == "Q"
    print("验证损失", valid, "冻结预测", guesses)
    labels = [0, 1, 1, 1]
    scores = {m: loss(pred, labels, 2) for m, pred in guesses.items()}
    assert scores == {"Q": 5, "base": 1}
    print("测试损失", scores)
    # New loss schedule is a validation exercise only.
    _, changed, _ = freeze(TRAIN, VALID, [], 4)
    assert changed == {"Q": 3, "R": 3, "base": 3}
    print("改题的验证损失", changed)


if __name__ == "__main__":
    main()
