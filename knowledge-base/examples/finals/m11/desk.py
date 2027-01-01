"""Offline training, saved-state checks and evidence tests for M11."""
import json
from math import exp, log1p, tanh
from pathlib import Path
from tempfile import TemporaryDirectory


ROWS = [(2, 0), (4, 0), (8, 1), (10, 1)]
BITS = "00110011001100"
CONFIG = {"network": "tanh2", "center": 6, "scale": 4,
          "sequence": "two-lag-attention", "encoding": {"0": -1, "1": 1},
          "cutoff": 0.5}


def sigmoid(z):
    return 1 / (1 + exp(-z))


def mlp(w, count, config):
    a, b, c, d, u, v, bias = w
    x = (count - config["center"]) / config["scale"]
    h, j = tanh(a * x + b), tanh(c * x + d)
    z = u * h + v * j + bias
    dh, dj = u * (1 - h * h), v * (1 - j * j)
    return z, [dh * x, dh, dj * x, dj, h, j, 1]


def sequence(w, bits, t, config):
    score, slope, bias = w
    left = config["encoding"][bits[t - 2]]
    right = config["encoding"][bits[t - 1]]
    alpha = sigmoid(score)
    value = alpha * left + (1 - alpha) * right
    z = slope * value + bias
    return z, [slope * alpha * (1 - alpha) * (left - right), value, 1]


def batch(w, outputs):
    """Average over real prediction targets. dz contains one derivative per parameter."""
    total, grad, n = 0, [0.0] * len(w), 0
    for (z, dz), y in outputs:
        n += 1
        total += max(z, 0) + log1p(exp(-abs(z))) - y * z
        for i, derivative in enumerate(dz):
            grad[i] += (sigmoid(z) - y) * derivative
    return total / n, [g / n for g in grad]


def network_loss(w):
    return batch(w, ((mlp(w, x, CONFIG), y) for x, y in ROWS))


def sequence_loss(w):
    return batch(w, ((sequence(w, BITS, t, CONFIG), int(BITS[t]))
                     for t in range(2, len(BITS))))


def train(name, loss, w, rate, steps):
    start, grad = loss(w)
    eps = 1e-5
    errors = []
    for i, g in enumerate(grad):
        plus, minus = w.copy(), w.copy()
        plus[i] += eps
        minus[i] -= eps
        estimate = (loss(plus)[0] - loss(minus)[0]) / (2 * eps)
        errors.append(abs(g - estimate))
    print(name, "初始梯度", grad, "逐项绝对误差", errors)
    print("误差最大项（从 1 数）", errors.index(max(errors)) + 1, max(errors))
    assert max(errors) < 1e-7
    for _ in range(steps):
        _, grad = loss(w)
        w = [p - rate * g for p, g in zip(w, grad, strict=True)]
    end, _ = loss(w)
    print(name, "损失", start, "→", end, "参数", w)
    assert end < start
    return w


def probabilities(model, bits):
    return [sigmoid(sequence(model["seq"], bits, t, model["config"])[0])
            for t in range(2, len(bits) + 1)]


def probe(model):
    config = model["config"]
    assert (config["network"], config["sequence"]) == ("tanh2", "two-lag-attention")
    q = sigmoid(mlp(model["net"], 7, config)[0])
    bits = "00"
    for _ in range(6):
        prob = probabilities(model, bits)[-1]
        bits += "1" if prob >= config["cutoff"] else "0"
    return q, probabilities(model, "001001"), bits


def train_and_reload():
    net = train("网络", network_loss, [0.4, 0.1, -0.3, 0.2, 0.5, -0.4, 0.1], 0.4, 30)
    seq = train("序列", sequence_loss, [0.0, -0.5, 0.0], 0.8, 24)
    model = {"config": CONFIG, "net": net, "seq": seq}
    expected = probe(model)
    with TemporaryDirectory() as folder:
        path = Path(folder) / "state.json"
        path.write_text(json.dumps(model), encoding="utf-8")
        restored = json.loads(path.read_text(encoding="utf-8"))
    assert probe(restored) == expected
    print("重载一致", expected)
    assert expected[-1] == "00110011"
    p = probabilities(restored, "001001")
    q = probabilities(restored, "001110")
    assert p[:2] == q[:2] and p[2] != q[2]
    print("后缀对照", p, q)
    # Change only the relative attention score, keeping the learned output layer.
    uniform = {**restored, "seq": [0.0, *restored["seq"][1:]]}
    assert probabilities(uniform, "01") == probabilities(uniform, "10")
    for context in ("01", "10"):
        print("原注意力与等权", context, probabilities(restored, context),
              probabilities(uniform, context))


# Candidate order is fixed. Each tuple gives ID, branch, version, field and value.
DOCS = [("D1", "北", 1, "保留分钟", 30),
        ("D2", "北", 2, "保留分钟", 15),
        ("D3", "北", 2, "座位数", 40),
        ("D4", "南", 2, "续约次数", 2)]


def lookup(branch, field, docs):
    hits = [d for d in docs if d[1] == branch]
    sources = [(i, value) for i, _, version, key, value in hits
               if version == 2 and key == field]
    unit = {"保留分钟": "分钟", "续约次数": "次"}[field]
    answer = "资料不足"
    if len(sources) == 1:
        doc_id, value = sources[0]
        answer = f"{value} {unit}，依据 {doc_id}"
    return [d[0] for d in hits], answer, 1 + len(hits)


def live_queue(branch):
    raise TimeoutError(f"{branch}馆排队人数查询超时")


def audit():
    remaining = 12
    for field, truth in [("保留分钟", "15 分钟，依据 D2"), ("续约次数", "资料不足")]:
        hits, answer, cost = lookup("北", field, DOCS)
        assert answer == truth
        remaining -= cost
        print("北馆", field, hits, answer, "成本", cost, "剩余", remaining)
    assert remaining >= 3
    remaining -= 3
    try:
        live_queue("北")
    except TimeoutError as error:
        print("live_queue(北)", error, "人数未知，未重试，成本 3，剩余", remaining)
    else:
        raise AssertionError("Expected a simulated timeout")
    assert remaining == 1
    reduced = [d for d in DOCS if d[0] != "D2"]
    hits, answer, cost = lookup("北", "保留分钟", reduced)
    assert answer == "资料不足" and cost == 3
    print("另起一轮，删去 D2", hits, answer, "成本", cost, "剩余", 12 - cost)


if __name__ == "__main__":
    train_and_reload()
    audit()
