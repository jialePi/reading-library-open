"""第 63 篇两项迁移练习。Python 3.11+，从仓库根目录运行。

先用 freeze 写入指定的新计划，再用 evaluate 读取同一计划。父目录须已存在。
固定种子和 CSV 便于复算，无法强制盲测。文件摘要仅用于发现意外改动。
"""

import argparse
import csv
import hashlib
import json
import math
import random
import statistics
from pathlib import Path
from typing import NamedTuple


CSV = Path("knowledge-base/examples/research_penguins/penguins_raw.csv")
CSV_SHA = "144f623143c9360fd77322a4f86acb06dc198814dbd2669724c63e6457b907bd"
SEASONS = ("PAL0708", "PAL0809", "PAL0910")
SPECIES = ("Adelie", "Chinstrap", "Gentoo")
TICKETS = {
    "features": ["amount", "prior_incidents", "callback"],
    "seed": 19, "callback_seed_offset": 2000, "callback_probability": .35,
    "available_hours": [0, 0, 5], "decision_hour": 6, "maturity_hour": 24,
    "end_days": [180, 240, 300], "cuts": [32, 1],
    "steps": 400, "rate": .25, "penalty": 0, "fn_cost": 4,
    "thresholds": [.2, .3, .4, .5, .6], "tie": "lower",
}
PENGUINS = {
    "features": ["Culmen Length (mm)", "Culmen Depth (mm)"],
    "steps": 800, "rate": .08, "penalty": .04, "fn_cost": 1,
    "thresholds": [i / 100 for i in range(35, 66, 5)], "tie": "near_half",
    "seasons": list(SEASONS), "csv_sha256": CSV_SHA,
}


class Row(NamedTuple):
    index: int
    group: str
    x: list
    y: int


def check(condition, message):
    if not condition:
        raise ValueError(message)


def sigmoid(z):
    return 1 / (1 + math.exp(-z))


def tickets(start, end):
    # 金额与事故次数在到达时可见。第 5 小时回访独立抽样，不使用第 12 小时结案字段。
    rng = random.Random(TICKETS["seed"])
    rows = []
    for day in range(end):
        amount, prior = rng.randrange(5, 61), rng.randrange(4)
        label = int(rng.random() < sigmoid(-3.3 + .065 * amount + .72 * prior))
        if day < start:
            continue
        callback_rng = random.Random(TICKETS["callback_seed_offset"] + day)
        callback = int(callback_rng.random() < TICKETS["callback_probability"])
        arrival = 24 * day
        decision = arrival + TICKETS["decision_hour"]
        check(all(arrival + h <= decision for h in TICKETS["available_hours"]),
              "输入晚于决策")
        check(arrival + TICKETS["maturity_hour"] <= 24 * end, "标签尚未成熟")
        rows.append(Row(day, "工单", [amount, prior, callback], label))
    return rows


def penguins(seasons):
    # 先按季划分，再看该季标签和两项测量。各缺失列可重叠，每行最多排除一次。
    rows = {season: [] for season in seasons}
    counts = {(s, g): [0] * 5 for s in seasons for g in SPECIES}
    with CSV.open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        for raw in reader:
            season = raw["studyName"]
            if season not in rows:
                continue
            group = raw["Species"].split()[0]
            sex = raw["Sex"]
            x = [raw[name] for name in PENGUINS["features"]]
            missing = [sex not in ("MALE", "FEMALE"), x[0] == "NA", x[1] == "NA"]
            for i, flag in enumerate([1, *missing, not any(missing)]):
                counts[season, group][i] += flag
            if not any(missing):
                rows[season].append(Row(reader.line_num, group, list(map(float, x)),
                                        int(sex == "MALE")))
    print("季节、物种及计数（原始、缺性别、缺长、缺深、纳入）")
    for (season, group), count in counts.items():
        print(season, group, *count)
    return [rows[s] for s in seasons]


def transform(model, x):
    return [1.] + [(a - b) / c for a, b, c in
                   zip(x, model["means"], model["scales"], strict=True)]


def probability(model, z):
    return sigmoid(sum(w * v for w, v in zip(model["weights"], z, strict=True)))


def fit(rows, config):
    # 只拟合训练行的总体标准差。全批量梯度同步更新，不惩罚截距。
    columns = list(zip(*(r.x for r in rows), strict=True))
    model = {
        "means": [statistics.mean(col) for col in columns],
        "scales": [statistics.pstdev(col) for col in columns],
        "baseline": statistics.mean(r.y for r in rows),
        "weights": [0.] * (len(columns) + 1),
    }
    check(min(model["scales"]) > 0, "特征方差为零")
    data = [(transform(model, r.x), r.y) for r in rows]
    for _ in range(config["steps"]):
        errors = [probability(model, z) - y for z, y in data]
        next_weights = []
        for j, w in enumerate(model["weights"]):
            gradient = sum(e * z[j] for e, (z, _) in zip(errors, data)) / len(rows)
            if j:
                gradient += config["penalty"] * w
            next_weights.append(w - config["rate"] * gradient)
        model["weights"] = next_weights
    return model


def matrix(models, threshold, rows, baseline=False, examples=False):
    cells = [0] * 4
    for r in rows:
        m = models[r.group]
        q = m["baseline"] if baseline else probability(m, transform(m, r.x))
        cell = {(1, 1): 0, (0, 0): 1, (1, 0): 2, (0, 1): 3}[q >= threshold, r.y]
        if examples and cell >= 2 and not cells[cell]:
            print(("FP", "FN")[cell-2], r.group, r.index, r.x, f"概率 {q:.6f}", "标签", r.y)
        cells[cell] += 1
    return cells


def select(train, valid, config):
    groups = sorted({r.group for r in train})
    models = {g: fit([r for r in train if r.group == g], config) for g in groups}

    def rank(t):
        _, _, fp, fn = matrix(models, t, valid)
        distance = abs(round(100 * t) - 50) if config["tie"] == "near_half" else 0
        return fp + fn * config["fn_cost"], distance, t

    threshold = min(config["thresholds"], key=rank)
    print("验证阈值与成本", [(t, rank(t)[0]) for t in config["thresholds"]])
    print("冻结阈值", threshold, "验证四格", matrix(models, threshold, valid))
    for g in groups:
        print(g, matrix(models, threshold, [r for r in valid if r.group == g]))
    return {"config": config, "threshold": threshold, "models": models}


def checksum(value):
    raw = json.dumps(value, sort_keys=True, allow_nan=False).encode()
    return hashlib.sha256(raw).hexdigest()


def freeze(path):
    train_end, valid_end, _ = TICKETS["end_days"]
    train, valid = penguins(SEASONS[:2])
    check((len(train), len(valid)) == (103, 113), "企鹅开发季入样数不符")
    plan = {
        "tickets": select(tickets(0, train_end), tickets(train_end, valid_end), TICKETS),
        "penguins": select(train, valid, PENGUINS),
    }
    payload = {"plan": plan, "sha256": checksum(plan)}
    with path.open("x", encoding="utf-8") as stream:
        json.dump(payload, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
    print("已保存计划", path)


def load_plan(path):
    payload = json.loads(path.read_text(encoding="utf-8"))
    plan = payload["plan"]
    check(checksum(plan) == payload["sha256"], "计划摘要不符")
    for name, config, groups, threshold in [
        ("tickets", TICKETS, ("工单",), .2), ("penguins", PENGUINS, SPECIES, .35)
    ]:
        item = plan[name]
        check(item["config"] == config, f"{name} 配置版本不符")
        check(item["threshold"] == threshold, f"{name} 阈值回归失败")
        check(set(item["models"]) == set(groups), f"{name} 分组不符")
        for model in item["models"].values():
            n = len(config["features"])
            check(len(model["weights"]) == n + 1 and len(model["means"]) == n
                  and len(model["scales"]) == n and min(model["scales"]) > 0,
                  f"{name} 参数维度或尺度错误")
    return plan


def report(item, rows, expected, expected_base):
    models, t = item["models"], item["threshold"]
    totals = matrix(models, t, rows, examples=True)
    base = matrix(models, t, rows, baseline=True)
    for name, cells in [("模型", totals), ("基线", base)]:
        print(name, cells, "总成本", cells[2] + item["config"]["fn_cost"] * cells[3])
    check((totals, base) == (expected, expected_base), "模型或基线的四格回归失败")

    def rate(a, b):
        return f"{a/b:.4f}" if b else "未定义"

    def slices(parts):
        tables = []
        for label, subset in parts:
            cells = matrix(models, t, subset)
            tp, tn, fp, fn = cells
            print(label, cells, "误报率", rate(fp, fp+tn), "漏报率", rate(fn, tp+fn))
            tables.append(cells)
        check(list(map(sum, zip(*tables))) == totals, "分组未加回总体")

    if item["config"] == TICKETS:
        for j, cut in enumerate(TICKETS["cuts"]):
            name = TICKETS["features"][j]
            slices([(f"{name}≤{cut}", [r for r in rows if r.x[j] <= cut]),
                    (f"{name}>{cut}", [r for r in rows if r.x[j] > cut])])
    else:
        slices([(g, [r for r in rows if r.group == g]) for g in SPECIES])


def evaluate(path):
    plan = load_plan(path)
    print("六小时工单，按零起日期列出错例")
    _, start, end = TICKETS["end_days"]
    report(plan["tickets"], tickets(start, end), [25, 10, 24, 1], [26, 0, 34, 0])
    print("企鹅保留季，按 CSV 物理行号列出错例")
    test, = penguins(SEASONS[2:])
    report(plan["penguins"], test, [55, 42, 16, 4], [59, 0, 58, 0])
    print("通过阈值、总体四格、基线与分组加和检查。复用保留季仅供探索。")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("freeze", "evaluate"))
    parser.add_argument("plan", type=Path, help="已有目录中的计划文件路径")
    args = parser.parse_args()
    try:
        check(CSV.is_file(), f"请从仓库根目录运行，需存在 {CSV}")
        check(hashlib.sha256(CSV.read_bytes()).hexdigest() == CSV_SHA, "CSV 哈希不符")
        print("四格顺序为 TP、TN、FP、FN")
        if args.stage == "freeze":
            check(args.plan.parent.is_dir(), "计划目录不存在")
            check(not args.plan.exists(), "计划已存在，请使用新路径")
            freeze(args.plan)
        else:
            check(args.plan.is_file(), "请指定已冻结的计划文件")
            evaluate(args.plan)
    except (OSError, ValueError, TypeError, KeyError, IndexError) as exc:
        parser.error(f"数据或计划检查失败，{exc}")


if __name__ == "__main__":
    main()
