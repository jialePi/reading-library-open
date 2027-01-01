"""M11 倒序书架实验的六个练习接口。矩阵一行对应一个位置。"""

import math

if __name__ == "__main__":
    raise SystemExit("运行 experiment.py 训练模型，或用 check_transformer.py 分项检查。")

from tiny_transformer import layers


def pack(labels):
    """仅在制作监督样本时使用正确答案。"""
    sequence = labels + "?" + labels[::-1] + "!"
    return sequence[:-1], "___" + sequence[4:]


def head(q, k, v):
    """单头因果注意力。权重只存可见部分，第 i 行有 i+1 项。"""
    width = len(q[0])
    out, weights = [], []
    for i, query in enumerate(q):
        scores = []
        for key in k[:i + 1]:
            product = math.fsum(x * y for x, y in zip(query, key))
            scores.append(product / math.sqrt(width))
        peak = max(scores)
        numerators = [math.exp(s - peak) for s in scores]
        total = math.fsum(numerators)
        a = [e / total for e in numerators]
        weights.append(a)
        out.append([math.fsum(p * v[j][c] for j, p in enumerate(a))
                    for c in range(width)])
    return out, weights


def loss(logits, targets):
    """自然对数交叉熵，返回监督行上的均值和对每行原始分数的导数。"""
    count = len(targets) - targets.count("_")
    if not count or len(targets) != len(logits):
        raise ValueError("检查有效目标数和行数")
    total = 0.0
    grad = []
    for row, target in zip(logits, targets):
        if target == "_":
            grad.append([0.0] * 4)
            continue
        t = "ABC!".index(target)
        peak = max(row)
        shifted = [x - peak for x in row]
        exp = [math.exp(x) for x in shifted]
        z = math.fsum(exp)
        total += math.log(z) - shifted[t]
        grad.append([(e / z - (i == t)) / count for i, e in enumerate(exp)])
    return total / count, grad


def head_grad(q, k, v, weights, dout):
    """把汇总向量上的梯度传给查询、键、值。每个键和值可能被多行读到。"""
    width = len(q[0])
    dq = [[0.0] * width for _ in q]
    dk = [[0.0] * width for _ in k]
    dv = [[0.0] * width for _ in v]
    for i, a in enumerate(weights):
        da = [math.fsum(g * x for g, x in zip(dout[i], value)) for value in v[:i + 1]]
        mean = math.fsum(p * g for p, g in zip(a, da))
        for j, p in enumerate(a):
            ds = p * (da[j] - mean)
            for c in range(width):
                dq[i][c] += ds * k[j][c] / math.sqrt(width)
                dk[j][c] += ds * q[i][c] / math.sqrt(width)
                dv[j][c] += p * dout[i][c]
    return dq, dk, dv


def forward(w, text):
    """返回各位置的下一词元分数、两头的注意力权重及反向函数。"""
    if not 1 <= len(text) <= layers.CONTEXT:
        raise ValueError("输入长度须为 1 到 7")
    ids = [layers.INPUTS.index(t) for t in text]
    x = layers.add([w["token"][i] for i in ids], w["position"][:len(text)])

    u, norm1_back = layers.norm(x, w["norm1"])
    q, q_back = layers.linear(u, w["q"])
    k, k_back = layers.linear(u, w["k"])
    v, v_back = layers.linear(u, w["v"])
    heads, weights, attention_back = layers.attention(q, k, v, head, head_grad)
    mixed, mix_back = layers.linear(heads, w["mix"])
    r = layers.add(x, mixed)

    b, norm2_back = layers.norm(r, w["norm2"])
    pre, up_back = layers.linear(b, w["up"])
    active, gelu_back = layers.gelu(pre)
    ff, down_back = layers.linear(active, w["down"])
    h = layers.add(r, ff)

    y, norm3_back = layers.norm(h, w["norm3"])
    logits, read_back = layers.linear(y, w["read"])

    def backward(dlogits):
        grad = {}
        dy, grad["read"] = read_back(dlogits)
        dh, grad["norm3"] = norm3_back(dy)

        dactive, grad["down"] = down_back(dh)
        db, grad["up"] = up_back(gelu_back(dactive))
        dr_branch, grad["norm2"] = norm2_back(db)
        dr = layers.add(dh, dr_branch)

        dheads, grad["mix"] = mix_back(dr)
        dq, dk, dv = attention_back(dheads)
        du_q, grad["q"] = q_back(dq)
        du_k, grad["k"] = k_back(dk)
        du_v, grad["v"] = v_back(dv)
        dx_branch, grad["norm1"] = norm1_back(layers.add(layers.add(du_q, du_k), du_v))
        dx = layers.add(dr, dx_branch)

        grad["position"] = dx + [[0.0] * layers.WIDTH for _ in range(layers.CONTEXT - len(ids))]
        grad["token"] = [[0.0] * layers.WIDTH for _ in layers.INPUTS]
        for i, row in zip(ids, dx):
            for c, g in enumerate(row):
                grad["token"][i][c] += g
        return grad

    return logits, weights, backward


def decode(labels, next_logits, limit=4):
    """只传当前输入。达到步数上限和模型主动结束是两个不同的事件。"""
    answer = ""
    for _ in range(limit):
        row = next_logits(labels + "?" + answer)
        token = "ABC!"[max(range(4), key=lambda i: row[i])]
        answer += token
        if token == "!":
            return answer, "eos"
    return answer, "limit"
