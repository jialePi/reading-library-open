"""倒序书架标签。只用 Python 3.11+ 标准库，固定划分、全批训练和贪心生成。"""

import argparse
from itertools import product
import json
import math
from pathlib import Path
from tempfile import TemporaryDirectory

if not __package__:
    import sys
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tiny_transformer import layers, solution


SEED, STEPS, RATE = 11, 60, 0.025


def split():
    """同一个三元组的四个监督目标永远归在一起。"""
    train, held = [], []
    for tags in product("ABC", repeat=3):
        code = sum("ABC".index(t) for t in tags)
        destination = held if code % 3 == 0 else train
        destination.append("".join(tags))
    return train, held


def coordinates(w):
    for name, matrix in w.items():
        for i, row in enumerate(matrix):
            for j in range(len(row)):
                yield name, i, j


def example(w, tags, ops=solution):
    text, targets = ops.pack(tags)
    logits, _, backward = ops.forward(w, text)
    value, dlogits = ops.loss(logits, targets)
    return value, backward(dlogits)


def fit(seed=SEED, steps=STEPS, ops=solution):
    """同一步的全部样本共享旧权重。Adam 的两个矩和步数只在训练时用。"""
    w = layers.parameters(seed)
    train, _ = split()
    keys = list(coordinates(w))
    first, second = [0.0] * len(keys), [0.0] * len(keys)
    history = []
    for step in range(1, steps + 1):
        losses, grads = zip(*(example(w, tags, ops) for tags in train))
        history.append(math.fsum(losses) / len(train))
        for n, (name, i, j) in enumerate(keys):
            g = math.fsum(grad[name][i][j] for grad in grads) / len(train)
            first[n] = 0.9 * first[n] + 0.1 * g
            second[n] = 0.999 * second[n] + 0.001 * g * g
            m = first[n] / (1 - 0.9 ** step)
            v = second[n] / (1 - 0.999 ** step)
            w[name][i][j] -= RATE * m / (math.sqrt(v) + 1e-8)
    return w, history


def generate(w, tags, ops=solution):
    def next_logits(prefix):
        logits, _, _ = ops.forward(w, prefix)
        return logits[-1]

    return ops.decode(tags, next_logits, 4)


def evaluate(w, words, ops=solution):
    """真实前缀逐位得分和自由生成整串得分分开算。"""
    total, token_hits, sequence_hits = 0.0, 0, 0
    for tags in words:
        generated, stop = generate(w, tags, ops)
        text, targets = ops.pack(tags)
        sequence_hits += stop == "eos" and generated == targets[3:]

        logits, _, _ = ops.forward(w, text)
        value, _ = ops.loss(logits, targets)
        total += value
        for row, target in zip(logits, targets):
            if target != "_":
                best = max(range(len(row)), key=row.__getitem__)
                token_hits += layers.OUTPUTS[best] == target
    return total / len(words), token_hits, sequence_hits


def config():
    return dict(version=1, inputs=layers.INPUTS, outputs=layers.OUTPUTS, width=layers.WIDTH,
                heads=layers.HEADS, hidden=layers.HIDDEN, norm_eps=layers.EPS,
                context=layers.CONTEXT, activation="gelu", decode="greedy")


def save(w, path):
    data = json.dumps({"config": config(), "weights": w}, allow_nan=False)
    with path.open("x", encoding="utf-8") as file:
        file.write(data)


def load(path):
    state = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(state, dict) or state.get("config") != config():
        raise ValueError("推理配置不匹配")
    w = state.get("weights")
    shapes = layers.parameters(0)
    if not isinstance(w, dict) or set(w) != set(shapes):
        raise ValueError("参数名称不完整")
    for name, rows in shapes.items():
        if not isinstance(w[name], list) or len(rows) != len(w[name]):
            raise ValueError(f"{name} 行数有误")
        for row, expected in zip(w[name], rows):
            if (not isinstance(row, list) or len(row) != len(expected)
                    or not all(type(a) is float and math.isfinite(a) for a in row)):
                raise ValueError(f"{name} 列数或数值有误")
    return w


def report(w):
    train, held = split()
    for label, words in (("训练", train), ("留出", held)):
        loss, tokens, exact = evaluate(w, words)
        print(f"{label}  平均损失 {loss:.6f}  真实前缀 {tokens}/{4 * len(words)}"
              f"  自由生成 {exact}/{len(words)}")
    echo = sum(word == word[::-1] for word in held)
    repeat = sum(word[-1] * 3 == word[::-1] for word in held)
    n = len(held)
    print(f"留出整串  原样照抄 {echo}/{n}  重复末位 {repeat}/{n}  按规则倒序 {n}/{n}")
    for tags in held:
        generated, stop = generate(w, tags)
        print(f"{tags}?  期望 {tags[::-1]}!  实际 {generated:<4}  {stop}")


def trace(w, tags):
    """打印每一步真实使用的前缀、两头最后一行权重、四个分数和选择。"""
    def next_logits(text):
        logits, weights, _ = solution.forward(w, text)
        print(text)
        for n, head in enumerate(weights, 1):
            print(f"  头 {n}", " ".join(f"{p:7.4f}" for p in head[-1]))
        print("  ABC!", " ".join(f"{x:7.4f}" for x in logits[-1]))
        return logits[-1]

    answer, stop = solution.decode(tags, next_logits, 4)
    print("  自由续写", answer, stop)
    text, targets = solution.pack(tags)
    logits, _, _ = solution.forward(w, text)
    forced = "".join(layers.OUTPUTS[row.index(max(row))] for row in logits[3:])
    print("  每步给真实前缀", forced, "  目标", targets[3:])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, help=f"初始化种子，默认 {SEED}")
    parser.add_argument("--steps", type=int, help=f"全批 Adam 更新次数，默认 {STEPS}")
    parser.add_argument("--trace", metavar="ABC", help="追踪一个三字母输入的逐步生成")
    parser.add_argument("--zero-position", action="store_true", help="仅在评测前抹去位置嵌入，不改变存档")
    files = parser.add_mutually_exclusive_group()
    files.add_argument("--save", type=Path, help="将推理状态写入指定新文件")
    files.add_argument("--load", type=Path, help="只读取自己保存的推理状态，跳过训练")
    args = parser.parse_args()
    if args.load and (args.steps is not None or args.seed is not None):
        parser.error("读取推理状态时不使用训练选项")
    if args.steps is not None and args.steps < 0:
        parser.error("更新次数须为非负数")
    if args.trace is not None and (len(args.trace) != 3 or set(args.trace) - set("ABC")):
        parser.error("标签必须是三个字母，每个字母为 A、B 或 C")
    if args.load:
        w = load(args.load)
    else:
        seed = SEED if args.seed is None else args.seed
        steps = STEPS if args.steps is None else args.steps
        w, history = fit(seed, steps)
        print(f"种子 {seed}  参数 {len(list(coordinates(w)))}  更新 {steps} 步")
        if history:
            print(f"训练初始平均损失 {history[0]:.6f}")
        with TemporaryDirectory() as folder:
            path = args.save or Path(folder) / "decoder.json"
            save(w, path)
            w = load(path)
    if args.zero_position:
        w["position"] = [[0.0] * layers.WIDTH for _ in range(layers.CONTEXT)]
        print("评测时将所有位置向量置零")
    report(w)
    if args.trace:
        trace(w, args.trace)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as error:
        raise SystemExit(str(error)) from None
