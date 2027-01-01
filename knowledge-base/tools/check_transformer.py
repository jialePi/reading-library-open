"""M11 微型解码器。默认检查库内参考实现，可选执行自己信任的练习文件。"""

import argparse
from copy import deepcopy
import json
import math
from pathlib import Path
import runpy
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace

if __name__ == "__main__":
    sys.dont_write_bytecode = True

from project_checks import fails, need
from tiny_transformer import diagnose, experiment as lab, layers, rotation, solution


def close(actual, expected, name, tol=1e-8):
    if isinstance(expected, (tuple, list)):
        need(len(actual) == len(expected), f"{name} 长度应为 {len(expected)}")
        for i, (a, b) in enumerate(zip(actual, expected)):
            close(a, b, f"{name}[{i}]", tol)
    else:
        need(math.isclose(actual, expected, abs_tol=tol, rel_tol=tol),
             f"{name} 得到 {actual}，预期约 {expected:.8g}")


def check_pack(ops):
    train, held = lab.split()
    need(len(set(train)) == 18 and len(set(held)) == 9 and not set(train) & set(held),
         "划分大小或分组重叠")
    for tags in train + held:
        need((len(set(tags)) == 2) == (tags in train), f"{tags} 分错组")
        a, b, c = tags
        text, targets = ops.pack(tags)
        need(text == tags + "?" + c + b + a, f"{tags} 检查输入最后一位")
        need(targets == "___" + c + b + a + "!", f"{tags} 检查首个监督目标和结束符")


def probes():
    yield [[1]], [[1]], [[-3]]
    yield [[1], [1]], [[0], [math.log(3)]], [[2], [6]]
    yield ([[0, 0], [math.sqrt(2), 0], [0, math.sqrt(2)]],
           [[0, 0], [math.log(3), math.log(2)], [7, 0]], [[2, 0], [6, 4], [5, 8]])


def check_head(ops):
    for q, k, v in probes():
        out, weights = ops.head(deepcopy(q), deepcopy(k), deepcopy(v))
        expected, rows = [], []
        for i, query in enumerate(q):
            scores = [sum(a * b for a, b in zip(query, key)) / math.sqrt(len(query))
                      for key in k[:i + 1]]
            # 与先减最大值的写法交叉核对。这里只用于较小的分数差。
            a = [1 / sum(math.exp(t - s) for t in scores) for s in scores]
            rows.append(a)
            expected.append([sum(p * x for p, x in zip(a, column)) for column in zip(*v)])
        close(weights, rows, "按可见位置归一化的权重")
        close(out, expected, "单头汇总")
    try:
        out, weights = ops.head([[1], [1]], [[1000], [1000]], [[1], [-1]])
    except OverflowError:
        raise ValueError("大分数溢出，尝试先减本行可见分数的最大值") from None
    close(weights, [[1], [0.5, 0.5]], "大分数的稳定性")
    close(out, [[1], [0]], "两值等权")


def check_loss(ops):
    rows = [[0.0] * 4, [2, 1, 3, 0], [0.0] * 4]
    value, grad = ops.loss(rows, "A_!")
    close(value, math.log(4), "有效行均值")
    close(grad, [[-3/8, 1/8, 1/8, 1/8], [0]*4, [1/8, 1/8, 1/8, -3/8]], "分数梯度")
    value, grad = ops.loss([[0, math.log(3), 0, 0]], "B")
    close(value, math.log(2), "观察大于零的目标分数")
    close(grad, [[1/6, -1/2, 1/6, 1/6]], "非均匀分数的梯度")
    try:
        value, grad = ops.loss([[1000, 1000, -1000, -1000]], "C")
    except (ValueError, OverflowError, ZeroDivisionError):
        raise ValueError("极小目标概率会舍为 0，检查是否在取对数前丢失了分数差") from None
    close(value, 2000 + math.log(2), "目标概率下溢时的损失")
    close(grad, [[0.5, 0.5, -1, 0]], "极端梯度")
    fails(ops.loss, [[0] * 4], "_")
    fails(ops.loss, [[0] * 4], "C!")


def difference(row, j, value):
    original = row[j]
    step = 1e-5
    try:
        row[j] = original + step
        hi = value()
        row[j] = original - step
        lo = value()
    finally:
        row[j] = original
    return (hi - lo) / (2 * step)


def check_head_grad(ops):
    for q, k, v in probes():
        weights = solution.head(q, k, v)[1]
        dout = [[(i + 1) * (-0.5) ** c for c in range(len(row))] for i, row in enumerate(q)]

        def objective():
            out = solution.head(q, k, v)[0]
            return sum(x * g for y, dy in zip(out, dout) for x, g in zip(y, dy))

        inputs = (q, k, v)
        args = (*inputs, weights, dout)
        copy = deepcopy(args)
        grads = ops.head_grad(*copy)
        need(copy == args, "请另建梯度表，不要修改输入")
        need(len(grads) == 3, "应返回 dq、dk、dv")
        for name, matrix, grad in zip("qkv", inputs, grads):
            expected = [[difference(row, j, objective) for j in range(len(row))] for row in matrix]
            close(grad, expected, f"d{name}，检查缩放和重复读取时的累加", 1e-7)


def check_forward(ops):
    w = layers.parameters(11)
    original = deepcopy(w)
    for bad in ("", "AAB?BAA!", "AAAAAAAA", "Z"):
        fails(ops.forward, w, bad)
    short, _, _ = ops.forward(w, "AAB?")
    for suffix in ("BAA", "CBB"):
        logits, weights, back = ops.forward(w, "AAB?" + suffix)
        close(logits[:4], short, "未来词元影响了早期分数")
        # 反向时使用一份与损失无关的梯度，以便单独检查块的连线。
        dout = [[(i + 1) / (j + 1) for j in range(4)] for i in range(7)]
        ref_logits, ref_weights, ref_back = solution.forward(original, "AAB?" + suffix)
        close(logits, ref_logits, "解码器分数")
        close(weights, ref_weights, "两头权重")
        grads, expected = back(deepcopy(dout)), ref_back(dout)
        need(set(grads) == set(w), "反向结果须覆盖全部参数组")
        for name in expected:
            close(grads[name], expected[name], f"反向 {name}", 1e-7)
    before, _, single_back = ops.forward(w, "A")
    close(before, solution.forward(original, "A")[0], "只有一行时的前向")
    single = single_back([[1, 0, 0, 0]])
    for name in ("token", "position"):
        zeros = [[0.0] * len(row) for row in w[name][1:]]
        close(single[name][1:], zeros, f"未用到的 {name} 行应保留全零梯度")
    need(w == original, "前向与反向阶段不能更新权重")


def check_decode(ops):
    for target, limit in [("AB!", 4), ("!", 1), ("CCCC", 4), ("BA", 2), ("", 0)]:
        seen = []

        def predict(text):
            need(len(seen) < len(target), "已经结束或到达上限")
            need(text == "BAC?" + target[:len(seen)], "核对前缀，必须回填上次生成的字母")
            token = target[len(seen)]
            seen.append(token)
            return [0 if t == token else -1 for t in "ABC!"]

        result, stop = ops.decode("BAC", predict, limit)
        need(result == target and len(seen) == len(target), "请按模型给出的分数逐步生成")
        need(stop == ("eos" if target.endswith("!") else "limit"), "核对结束原因")
    need(ops.decode("AAC", lambda text: [-2] * 4, 1)[0] == "A", "同分按 ABC! 顺序优先")


def full_gradient(ops):
    w = layers.parameters(11)
    batch = ["AAB", "CCA"]
    grads = [lab.example(w, t, ops)[1] for t in batch]

    def mean_loss():
        total = 0.0
        for t in batch:
            text, targets = ops.pack(t)
            logits = ops.forward(w, text)[0]
            total += ops.loss(logits, targets)[0]
        return total / len(batch)

    errors = []
    for name, i, j in lab.coordinates(w):
        exact = sum(g[name][i][j] for g in grads) / len(batch)
        estimated = difference(w[name][i], j, mean_loss)
        errors.append(abs(exact - estimated))
        need(errors[-1] < 1e-7, f"差分不符 {name}[{i}][{j}]，手推 {exact}，差分 {estimated}")
    need(len(errors) == 680, "检查参数总数")
    print(f"PASS {len(errors)} 项中心差分，最大绝对误差 {max(errors):.3g}")


def check_run(ops):
    train, held = lab.split()
    calls = []

    def record(tags):
        calls.append(tags)
        return ops.pack(tags)

    training = SimpleNamespace(pack=record, forward=ops.forward, loss=ops.loss)
    w, history = lab.fit(ops=training)
    need(calls == train * lab.STEPS, "训练应只用固定顺序的训练组，每步遍历一次")
    initial = layers.parameters(lab.SEED)
    need(all(initial[k] != w[k] for k in w), "有参数组没有变化")
    close(history[0], 1.956803469, "初始训练损失")
    loss, tokens, exact = lab.evaluate(w, train, ops)
    need(loss < 0.01 and tokens == 72 and exact == 18, "固定配置下未复现训练结果")
    with TemporaryDirectory() as folder:
        path = Path(folder) / "tiny.json"
        lab.save(w, path)
        restored = lab.load(path)
        need(w == restored, "重载参数不一致")
        fails(lab.save, w, path, error=FileExistsError)
        data = json.loads(path.read_text(encoding="utf-8"))
        data["config"]["outputs"] = "!CBA"
        path.write_text(json.dumps(data), encoding="utf-8")
        fails(lab.load, path)
    for tags in held:
        need(ops.forward(w, tags + "?")[0] == ops.forward(restored, tags + "?")[0], "重载分数")
        need(lab.generate(w, tags, ops) == lab.generate(restored, tags, ops), "重载生成")
    value, tokens, exact = lab.evaluate(restored, held, ops)
    need((tokens, exact) == (36, 9), "检查留出样本上的两种评分")
    print(f"PASS 训练损失 {history[0]:.6f} → {loss:.6f}，真实前缀 72/72，整串 18/18")
    print(f"PASS 留出损失 {value:.6f}，真实前缀 {tokens}/36，整串 {exact}/9，重载一致")
    restored["position"] = [[0.0] * layers.WIDTH for _ in range(layers.CONTEXT)]
    last = [ops.forward(restored, text)[0][-1] for text in ("ABC?", "CBA?")]
    close(last[0], last[1], "抹掉位置后的排列对照")
    print("PASS 位置对照")
    return w


def check_rotation(ops, original):
    train, held = lab.split()
    rotate = rotation.task(ops)
    for tags in train + held:
        expected = tags[1:] + tags[:1]
        need(rotate.pack(tags) == (tags + "?" + expected, "___" + expected + "!"), "轮转目标")
    frozen = lab.evaluate(original, held, rotate)
    changed, _ = lab.fit(ops=rotate)
    after = lab.evaluate(changed, held, rotate)
    need((frozen[2], after[2]) == (3, 9), "轮转任务，请确认生成时只使用模型分数")
    print("PASS 轮转对照")


def check_diagnostics():
    outputs = [value for _, value, _ in diagnose.attention_cases()]
    close(outputs, [4, 1, 1, 8/3], "现场 1 的观测")
    rows = list(diagnose.loss_cases())
    close([v for _, _, v, _ in rows], [math.log(16) / n for n in (2, 3, 3, 7)], "现场 2 的损失")
    (_, g, step), (_, altered, changed_step) = diagnose.first_steps()
    close(g, 0.1430283994, "全批平均梯度")
    close(step, -0.025 * g / (abs(g) + 1e-8), "Adam 首步更新", 1e-12)
    close(altered / g, 4/7, "现场 2 的梯度比")
    close(changed_step, step, "现场 2 的首步改变量")
    text, values, reported, estimated = diagnose.token_case()
    for tag in layers.INPUTS:
        total = sum(g for t, g in zip(text, values) if t == tag)
        close(estimated[tag], total, "现场 3 的中心差分")
        need((reported[tag] * total < 0) == (tag in "AB"), "现场 3 的反号位置")
    print("PASS 三个故障现场可复现")


CHECKS = dict(pack=check_pack, head=check_head, loss=check_loss,
              head_grad=check_head_grad, forward=check_forward, decode=check_decode)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", nargs="?", type=Path, help="只运行自己信任的作答，例如 shelf.py")
    parser.add_argument("--part", choices=[*CHECKS, "all"], default="all")
    args = parser.parse_args()
    ops = solution if args.file is None else SimpleNamespace(**runpy.run_path(str(args.file)))
    for name, check in CHECKS.items():
        if args.part in ("all", name):
            check(ops)
            print(f"PASS {name}")
    if args.part == "all":
        full_gradient(ops)
        original = check_run(ops)
        check_rotation(ops, original)
        check_diagnostics()


if __name__ == "__main__":
    try:
        main()
    except (ValueError, NotImplementedError, OSError, OverflowError) as error:
        raise SystemExit(str(error)) from None
