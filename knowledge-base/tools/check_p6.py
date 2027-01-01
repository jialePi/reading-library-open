"""Freeze a P6 submission and replay a fixed synthetic evaluation."""
import argparse
from fractions import Fraction as F
from hashlib import sha256
from itertools import product
from pathlib import Path
from random import Random
import runpy
from tempfile import TemporaryDirectory

from check_p2 import publish, serialize
from project_checks import KB, block, need, fails


def best(t, b, p, cost):
    # Enumerate survival paths; failure always ends an episode.
    candidates = []
    for seq in product("SR", repeat=t):
        if seq.count("R") > b:
            continue
        total, alive = 0, F(1)
        for action in seq:
            if action == "S":
                total += alive
            else:
                total += alive*(4*p - cost*(1-p))
                alive *= p
        candidates.append((total, seq[0] if seq else ""))
    return max(candidates)


def preflight(branch, w):
    if branch == "rl":
        moves = {}
        for t, b, p, cost in product(range(5), range(3), (F(0),F(1),F(3,4),F(1,2),F(4,7)), (3,6)):
            got = w["plan"](t, b, p, cost)
            need(got == best(t,b,p,cost), f"枚举对照失败 {t,b,p,cost}")
            if p == F(3,4) and cost == 3 and t:
                moves[t,b] = got[1]
        roll = w["rollout"]
        fails(roll, {(1,0):"R"}, [True], 0, 3)
        fails(roll, {(1,1):"X"}, [False], 1, 3)
        need(roll({(2,1):"S",(1,1):"R"}, [False,True], 1, 3) == (5,1,False), "普通步也消耗时刻")
        return {"moves": [[t,b,m] for (t,b),m in sorted(moves.items())],
                "train": "15/20", "budget": 2, "horizon": 4, "seeds": [11,29,47],
                "cases": [["3/4",3],["2/5",3],["3/4",6]]}
    book = w["backtest"]
    for v in (True, -1, 0.25):
        fails(book, [], v)
    for v in (True, 0, -1, 1.25):
        fails(book, [(1,v)], 1)
        fails(book, [(v,1)], 1)
    for fee, prices in product((0,1,2,120), ([], [(10,10),(11,12),(99,5),(1,1)],
                                                [(1,2),(1,3),(98,1),(1,8),(3,6)])):
        verify_book(book, prices, fee)
    return {"fees": [1,2], "cash":100, "signal":"previous two closes rising",
            "max_units":1, "baseline":"cash"}


def verify_book(book, prices, fee):
    rows = book(prices.copy(), fee)
    need(len(rows) == len(prices), "缺少账本行")
    cash, pos, peak, loss = 100, 0, 100, 0
    for i, ((opening, close), row) in enumerate(zip(prices, rows)):
        need(book(prices[:i+1], fee) == rows[:i+1], f"第 {i+1} 期出现未来信息")
        target = int(i > 1 and prices[i-2][1] < prices[i-1][1])
        candidate = cash + pos*opening - target*opening - fee*abs(target-pos)
        blocked = candidate < 0
        paid = 0 if blocked or target == pos else fee
        if not blocked:
            pos, cash = target, candidate
        wealth = cash + pos*close
        need(row == (cash,pos,wealth,paid,blocked), f"第 {i+1} 期现金、成交或估值不守恒")
        peak = max(peak, wealth)
        loss = max(loss, peak-wealth)
    return dict(rows=rows, fees=sum(r[3] for r in rows), rejected=sum(r[4] for r in rows),
                drawdown=loss, cash_baseline=100, violations=0)


def evaluate(branch, w, plan):
    if branch == "book":
        prices = [(12,11),(12,14),(99,95),(94,80),(85,90),(90,97),(99,97),(91,80),(82,93),(85,88)]
        return dict(prices=prices, scenarios=[verify_book(w["backtest"], prices, fee) for fee in plan["fees"]])
    moves = {(t,b):m for t,b,m in plan["moves"]}
    reports = []
    for prob, cost in plan["cases"]:
        p = F(prob)
        exact, outcomes = F(0), {}
        for tape in product((False, True), repeat=4):
            result = w["rollout"](moves.copy(), list(tape), 2, cost)
            # Independently replay the frozen successful path S,S,R,R.
            expected = (2-cost,1,True) if not tape[2] else ((10,2,False) if tape[3] else (6-cost,2,True))
            need(result == expected, f"核对轨迹 {tape} 和失败终止时刻")
            outcomes[tape] = result
            exact += result[0]*p**sum(tape)*(1-p)**(4-sum(tape))
        batches = []
        for seed in plan["seeds"]:
            rng = Random(seed)
            samples = [outcomes[tuple(rng.random()<float(p) for _ in range(4))] for _ in range(200)]
            batches.append(dict(seed=seed, mean=sum(x[0] for x in samples)/200,
                                failures=sum(x[2] for x in samples), trials=200))
        reports.append(dict(p=prob, cost=cost, expected=str(exact), safe=4, violations=0, batches=batches))
    return reports


def execute(branch, path, action, output):
    folder = output / branch
    frozen = folder / "freeze.json"
    code_hash = sha256(path.read_bytes()).hexdigest()
    if action == "evaluate":
        need(frozen.is_file(), "先执行 freeze")
    w = runpy.run_path(str(path))
    protocol = dict(branch=branch, source=code_hash, plan=preflight(branch,w))
    if action == "freeze":
        publish(frozen, protocol)
        return frozen
    need(frozen.read_bytes() == serialize(protocol), "冻结后源码或策略已变，保留旧目录再重做")
    result = evaluate(branch, w, protocol["plan"])
    target = folder / "report.json"
    publish(target, dict(protocol=protocol, results=result))
    return target


def test():
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        for branch, old, bad in [("rl", "if fast > safe:", "if fast >= safe:"),
                                  ("book", "prices[i-1][1]", "prices[i][1]")]:
            code = block("P6-"+branch)
            file = root / f"{branch}.py"
            file.write_text(code, encoding="utf-8")
            fails(execute, branch, file, "evaluate", root)
            execute(branch, file, "freeze", root)
            report = execute(branch, file, "evaluate", root)
            original = report.read_bytes()
            execute(branch, file, "evaluate", root)
            file.write_text(code+"\n# revision\n", encoding="utf-8")
            fails(execute, branch, file, "evaluate", root)
            need(old in code, "错例位置")
            file.write_text(code.replace(old,bad), encoding="utf-8")
            fails(preflight, branch, runpy.run_path(str(file)))
            need(report.read_bytes() == original, "保留旧报告")
            print("PASS P6", branch, "冻结、复算、变更拒绝与错例")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description="只运行可信本地作答")
    cli.add_argument("branch", nargs="?", choices=["rl","book"])
    cli.add_argument("file", nargs="?", type=Path)
    cli.add_argument("action", nargs="?", choices=["freeze","evaluate"])
    cli.add_argument("--out", type=Path, default=KB.parent/".study"/"P6")
    cli.add_argument("--self-test", action="store_true")
    args = cli.parse_args()
    if args.self_test:
        test()
    elif not args.action:
        cli.error("给出分支、程序和 freeze 或 evaluate")
    else:
        try:
            print(execute(args.branch, args.file, args.action, args.out))
        except (ValueError, OSError) as exc:
            raise SystemExit(str(exc))
