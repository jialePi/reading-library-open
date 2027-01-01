"""Small, exhaustive, independently computed checks for M02."""
import argparse
from itertools import permutations, product
from pathlib import Path
import runpy


def compare(function, args, expected):
    result = function(*args)
    if result != expected:
        raise SystemExit(f"{function.__name__}{args!r}: expected {expected!r}, got {result!r}")


def enumerate_routes(n, edges, blocked, start, end):
    if start in blocked or end in blocked:
        return None
    if start == end:
        return 0
    cost = {(u, v): w for u, v, w in edges}
    other = set(range(n)) - blocked - {start, end}
    best = None
    for length in range(len(other) + 1):
        for order in permutations(other, length):
            path = (start,) + order + (end,)
            pairs = list(zip(path, path[1:]))
            if all(edge in cost for edge in pairs):
                total = sum(cost[edge] for edge in pairs)
                if best is None or total < best:
                    best = total
    return best


def check_routes(function):
    n = 3
    arcs = list(permutations(range(n), 2))
    cases = 0
    for weights in product([None, 0, 2], repeat=len(arcs)):
        edges = [(u, v, w) for (u, v), w in zip(arcs, weights) if w is not None]
        for mask, s, t in product(range(1 << n), range(n), range(n)):
            blocked = {u for u in range(n) if mask & (1 << u)}
            args = (n, edges, blocked, s, t)
            compare(function, args, enumerate_routes(*args))
            cases += 1
    print(f"route: {cases} exhaustive cases passed")


def enumerate_coins(stock):
    possible = {}
    for quantities in product(*(range(limit + 1) for _, limit in stock)):
        amount = sum(q * v for q, (v, _) in zip(quantities, stock))
        if amount not in possible or sum(quantities) < possible[amount]:
            possible[amount] = sum(quantities)
    return possible


def check_coins(function):
    cases = 0
    for limits in product([None, 0, 1, 2], repeat=4):
        stock = [(v, q) for v, q in enumerate(limits, 1) if q is not None]
        possible = enumerate_coins(stock)
        for amount in range(22):
            compare(function, (stock, amount), possible.get(amount))
            cases += 1
    print(f"coins: {cases} exhaustive cases passed")


def rebuild(events, k, recent):
    snapshots = []
    for length in range(1, len(events) + 1):
        latest = {}
        for i in reversed(range(length)):
            name, score = events[i]
            if name not in latest:
                latest[name] = (score, i)
        if recent:
            order = sorted(latest, key=lambda x: latest[x], reverse=True)
        else:
            order = sorted(latest, key=lambda x: (-latest[x][0], x))
        snapshots.append(order[:k])
    return snapshots


def check_rankings(function, recent):
    alphabet = list(product("abc", [0, 5]))
    cases = 0
    for length in range(5):
        for sequence in product(alphabet, repeat=length):
            for k in range(5):
                events = list(sequence)
                args = (events, k, True) if recent else (events, k)
                compare(function, args, rebuild(events, k, recent))
                cases += 1
    print(f"rankings (recent={recent}): {cases} exhaustive cases passed")


def examples(src, only, recent):
    if only in (None, "route"):
        edges = [(0, 1, 1), (0, 2, 7), (1, 2, 0), (1, 3, 4),
                 (2, 3, 1), (2, 4, 9), (3, 4, 2), (0, 4, 20)]
        for blocked, s, t in [(set(), 0, 4), ({1}, 0, 4), ({3}, 0, 4),
                              ({1, 2, 3}, 0, 4), ({4}, 0, 4), ({0}, 0, 0),
                              (set(), 4, 0), (set(), 2, 2)]:
            args = (5, edges, blocked, s, t)
            expected = enumerate_routes(*args)
            compare(src["route"], args, expected)
            print(f"{s} -> {t} blocked={blocked}: {expected}")
        check_routes(src["route"])
    if only in (None, "coins"):
        stock = [(1, 1), (3, 2), (4, 1)]
        for amount in (0, 2, 6, 8, 9, 12):
            expected = enumerate_coins(stock).get(amount)
            compare(src["coins"], (stock, amount), expected)
            print(f"amount={amount}: {expected}")
        check_coins(src["coins"])
    if only in (None, "rankings"):
        events = [("a", 7), ("b", 9), ("c", 9), ("a", 10), ("b", 4),
                  ("a", 7), ("c", 0), ("b", 7), ("a", 7)]
        args = (events, 2, True) if recent else (events, 2)
        expected = rebuild(events, 2, recent)
        compare(src["rankings"], args, expected)
        print(f"rankings: {expected}")
        check_rankings(src["rankings"], recent)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("file", type=Path, nargs="?", default=Path(__file__).with_name("reference.py"))
    parser.add_argument("--only", choices=["route", "coins", "rankings"])
    parser.add_argument("--recent", action="store_true")
    args = parser.parse_args()
    examples(runpy.run_path(str(args.file)), args.only, args.recent)
