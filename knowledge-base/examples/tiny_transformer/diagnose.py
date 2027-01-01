"""三份故意写错的计算。先运行题号，再加 --probe 观察中间量，最后才看源码。"""

import argparse
import math
from types import SimpleNamespace

if not __package__:
    import sys
    from pathlib import Path
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tiny_transformer import experiment as lab, layers, solution


def attention_cases():
    """宽度为 1，位置 1 的查询为 1。这里故意把截断做晚了。"""
    trials = [
        ("无后缀", [], []),
        ("ln6, +100", [math.log(6)], [100]),
        ("ln6, -100", [math.log(6)], [-100]),
        ("0, -100", [0.0], [-100]),
    ]
    for name, later_keys, later_values in trials:
        keys = [0.0, 0.0] + later_keys
        values = [2.0, 6.0] + later_values
        peak = max(keys)
        exp = [math.exp(k - peak) for k in keys]
        denominator = math.fsum(exp)
        weights = [x / denominator for x in exp][:2]
        output = sum(p * v for p, v in zip(weights, values))
        yield name, output, weights


def faulty_loss(logits, targets):
    """各行计算正确，最后做平均时故意用错分母。"""
    total, grad = 0.0, []
    for row, target in zip(logits, targets):
        if target == "_":
            grad.append([0.0] * len(row))
        else:
            value, (drow,) = solution.loss([row], target)
            total += value
            grad.append([g / len(targets) for g in drow])
    return total / len(targets), grad


def loss_cases():
    for targets, peak in [("A!", 0), ("A_!", 0), ("A_!", 1000), ("__A___!", 0)]:
        rows = [[peak if t == "_" else 0, 0, 0, 0] for t in targets]
        value, grad = faulty_loss(rows, targets)
        yield targets, peak, value, grad


def first_steps():
    """观察同一个读出层参数在两种损失下的首次更新。"""
    for name, loss in [("参考", solution.loss), ("待查", faulty_loss)]:
        ops = SimpleNamespace(pack=solution.pack, forward=solution.forward, loss=loss)
        w = layers.parameters(lab.SEED)
        train, _ = lab.split()
        gradients = [lab.example(w, tags, ops)[1]["read"][0][0] for tags in train]
        after, _ = lab.fit(steps=1, ops=ops)
        delta = after["read"][0][0] - w["read"][0][0]
        yield name, math.fsum(gradients) / len(train), delta


def token_case():
    """查表反传时故意覆盖旧值。用同一损失的中心差分做独立对照。"""
    w = layers.parameters(lab.SEED)
    text, targets = solution.pack("AAB")
    _, grad = lab.example(w, "AAB")
    rows = [row[0] for row in grad["position"]]
    reported = dict.fromkeys(layers.INPUTS, 0.0)
    for tag, dx in zip(text, rows):
        reported[tag] = dx

    def value():
        logits = solution.forward(w, text)[0]
        return solution.loss(logits, targets)[0]

    estimated = {}
    for tag, vector in zip(layers.INPUTS, w["token"]):
        x = vector[0]
        vector[0] = x + 1e-5
        high = value()
        vector[0] = x - 1e-5
        low = value()
        vector[0] = x
        estimated[tag] = (high - low) / 2e-5
    return text, rows, reported, estimated


def show_attention(probe):
    print("位置 1 的输出")
    for name, output, weights in attention_cases():
        print(f"  {name:10} {output:.6f}")
        if probe:
            print(f"    可见权重 {weights[0]:.6f} {weights[1]:.6f}")


def show_loss(probe):
    for targets, peak, value, grad in loss_cases():
        print(f"{targets}  忽略行首项 {peak}  损失 {value:.6f}")
        if probe:
            print(f"  A 行首项梯度 {grad[targets.index('A')][0]:+.6f}")
    if probe:
        print("read[0][0] 首步平均梯度和参数改变量")
        for name, g, delta in first_steps():
            print(f"  {name}  {g:+.6f}  {delta:+.10f}")


def show_token(probe):
    text, rows, reported, estimated = token_case()
    print(text, "  词元表第 0 列")
    print("    待查梯度    中心差分")
    for tag in layers.INPUTS:
        print(f"{tag}  {reported[tag]:+.6f}   {estimated[tag]:+.6f}")
    if probe:
        print("各行输入向量第 0 列的梯度")
        for i, (tag, g) in enumerate(zip(text, rows)):
            print(f"  {i}  {tag}  {g:+.6f}")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("case", choices=("1", "2", "3"), help="题号")
    cli.add_argument("--probe", action="store_true", help="多打印一组观测")
    args = cli.parse_args()
    {"1": show_attention, "2": show_loss, "3": show_token}[args.case](args.probe)
