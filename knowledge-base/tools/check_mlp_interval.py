"""Prove signs over closed input boxes for two frozen XOR models.

Float parameters and test coordinates become their exact rational values.
The inference function uses real arithmetic and radii 0, 3/20 and 3/10.
No claim is made about every floating-point implementation.
"""
from decimal import Decimal, ROUND_HALF_EVEN, localcontext
from fractions import Fraction as F
from functools import lru_cache
from itertools import product
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "examples"))
import tiny_mlp_lifecycle as net
import tiny_mlp_robustness as rb


@lru_cache(maxsize=8192)
def tanh_bound(z, upper):
    # Correctly rounded division and Decimal.exp, stepped out one neighbour
    # after each operation. Both exp and (e - 1)/(e + 1) increase with e.
    step = Decimal.next_plus if upper else Decimal.next_minus
    exponent = step(Decimal(2 * z.numerator) / Decimal(z.denominator))
    e = F(step(exponent.exp()))
    return (e - 1) / (e + 1)


def certify(model, rows, radius):
    layers = [(*map(F, pair), F(b), F(v)) for pair, b, v in
              zip(model["w1"], model["b1"], model["w2"])]

    def lower(x, y, r, sign):
        """Lower bound on signed logit over a square of half-width r."""
        total = F(model["b2"]) * sign
        for u, w, b, v in layers:
            h = r * (abs(u) + abs(w))
            c = u * x + w * y + b
            weight = sign * v
            endpoint = c + h if weight < 0 else c - h
            total += weight * tanh_bound(endpoint, weight < 0)
        return total

    def search(x, y, sign):
        # A failed interval test is inconclusive. Seek an actual failing
        # centre, or split into four closed squares covering the parent.
        todo = [(x, y, radius)]
        for _ in range(14):
            children = []
            for i, j, r in todo:
                if lower(i, j, r, sign) > 0:
                    continue
                if lower(i, j, 0, -sign) > 0:
                    return i - x, j - y
                t = r / 2
                children.extend((i + k*t, j + l*t, t)
                                for k, l in product((-1, 1), repeat=2))
            if not children:
                return None
            todo = children
        raise RuntimeError("未能判定，不能记作通过或失败")

    grid, region, extra = [], [], {}
    for n, ((x, y), label) in enumerate(rows):
        x, y, sign = F(x), F(y), 2 * label - 1
        assert all(abs(c - round(c)) + radius < F(1, 2) for c in (x, y))
        assert label == (round(x) ^ round(y))
        points = [(x + i*radius, y + j*radius) for i, j in product((-1, 0, 1), repeat=2)]
        if any(lower(i, j, 0, -sign) > 0 for i, j in points):
            grid.append(n)
            region.append(n)
            continue
        if not all(lower(i, j, 0, sign) > 0 for i, j in points):
            raise RuntimeError("网格点符号未决")
        witness = search(x, y, sign)
        if witness is not None:
            region.append(n)
            dx, dy = witness
            assert abs(dx) <= radius and abs(dy) <= radius
            assert label == 0 and lower(x+dx, y+dy, 0, 1) > F(49, 10000)
            assert -lower(x+dx, y+dy, 0, -1) < F(50, 10000)
            extra[n] = witness
    return grid, region, extra


def check():
    if not __debug__:
        raise RuntimeError("请使用默认 Python 模式，保留断言")
    cases = [(41, (5, 11, 23), 11, [(0, 0), (1, 1), (28, 29)]),
             (137, (6, 13, 21), 21, [(0, 0), (7, 7), (52, 52)])]
    for ds, seeds, chosen, expected in cases:
        tr, val, te = net.data(ds)
        plan = rb.fit_plan(tr, val, seeds)
        winner = min(plan["candidates"], key=lambda c: c["validation_loss"])
        assert winner["seed"] == chosen and len(te) == 60
        model = winner["model"]
        for radius, counts in zip((F(0), F(3, 20), F(3, 10)), expected):
            grid, region, extra = certify(model, te, radius)
            ids = rb.evaluate_model(model, te, [float(radius)])[0]["failed_row_ids"]
            assert grid == ids and (len(grid), len(region)) == counts
            only = {22: (F(-57, 320), F(93, 320))} if ds == 41 and radius == F(3, 10) else {}
            assert extra == only
            print(ds, chosen, radius, "网格失败", len(grid), "方框失败", len(region), "另见", extra)


if __name__ == "__main__":
    with localcontext() as ctx:
        ctx.prec = 35
        ctx.rounding = ROUND_HALF_EVEN
        check()
