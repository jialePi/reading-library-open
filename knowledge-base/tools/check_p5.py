"""Independent prefix oracle and capacity checks for P5."""
from itertools import product
from math import isclose
from random import Random

from project_checks import fails, need, run


def oracle(events, ttl):
    rows, loads = [], {}
    for i, (now, key, op) in enumerate(events):
        if op == "W":
            continue
        prior = [t for t, k, e in events[:i] if k == key and e == "W"]
        fresh = sum(t <= now-5 for t in prior)
        hit = key in loads and loads[key][0] > now-ttl
        if not hit and op == "F":
            rows.append((None, 1000, False))
            continue
        if not hit:
            loads[key] = now, len(prior)
        v = loads[key][1]
        rows.append((v, 2 if hit else 30, v < fresh))
    return rows


def check(w):
    replay, capacity = w["replay"], w["capacity"]
    for ttl in (-1, 1.5, False):
        fails(replay, [], ttl)
    fails(replay, [(0,"A","X")], 1)
    rng = Random(73)
    series = [[], [(0,"A","R"), (1,"A","W"), (5,"A","W"), (6,"A","R")],
              [(0,"B","R"), (3,"B","R"), (4,"B","F"), (5,"B","F")]]
    for _ in range(35):
        series.append([(i//2, rng.choice("ABC"), rng.choice("RRFWW")) for i in range(60)])
    for seq, ttl in product(series, (0,1,4,5,6,8,90)):
        need(replay(seq.copy(), ttl) == oracle(seq, ttl), f"TTL={ttl} 核对命中、超时和遗漏的最早更新")
    for args in ((1,1,0,0,0), (1,1,2,-1,80), (1,1,2,50,101), (True,1,2,0,0)):
        fails(capacity, *args)
    count = 0
    for n, r, h, p in product((1,3,8,32), (0,1000,8000), (0,1,40,100), (0,80,90,100)):
        peak, origin, direct = capacity(r, 100, n, h, p)
        need(isclose(peak*100*n, r*(100+h*(n-1))) and isclose((direct-origin)*100,r*p)
             and direct == r+100, f"检查容量守恒 {r,n,h,p}")
        count += 1
    return f"{len(series)*7} 组时间线，{count} 组容量"


def demo(w):
    for r, h, p in [(1000,1,90),(8000,1,90),(8000,40,90),(8000,40,80)]:
        print(r, h, p, "→", w["capacity"](r,100,8,h,p))
    for ttl in (0,4,8):
        print(ttl, w["replay"]([(0,"A","R"),(1,"A","W"),(5,"A","W"),(6,"A","R")], ttl))


if __name__ == "__main__":
    run("P5", check, demo, [
        ("t - item[0] < ttl", "t - item[0] <= ttl"),
        ("t-writes[v]", "t-writes[-1]"),
        ("hot*nodes + 100-hot", "hot + 100-hot"),
    ])
