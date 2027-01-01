"""微型解码器的基础层。前向函数返回结果及反向函数，后者沿用本次的中间量。"""

import math
from operator import mul
from random import Random

WIDTH, HEADS, HIDDEN = 8, 2, 16
EPS = 1e-5
INPUTS, OUTPUTS = "ABC?", "ABC!"
CONTEXT = 7


def parameters(seed):
    """权重都是二维列表。线性层一行存一个输出分量的权重。"""
    rng = Random(seed)

    def matrix(rows, cols):
        bound = math.sqrt(6 / (rows + cols))
        return [[rng.uniform(-bound, bound) for _ in range(cols)] for _ in range(rows)]

    def affine():
        return [[1.0] * WIDTH, [0.0] * WIDTH]

    return {
        "token": matrix(len(INPUTS), WIDTH), "position": matrix(CONTEXT, WIDTH),
        "norm1": affine(), "q": matrix(WIDTH, WIDTH), "k": matrix(WIDTH, WIDTH),
        "v": matrix(WIDTH, WIDTH), "mix": matrix(WIDTH, WIDTH),
        "norm2": affine(), "up": matrix(HIDDEN, WIDTH), "down": matrix(WIDTH, HIDDEN),
        "norm3": affine(), "read": matrix(len(OUTPUTS), WIDTH),
    }


def add(x, y):
    if len(x) != len(y) or any(len(a) != len(b) for a, b in zip(x, y)):
        raise ValueError("逐项相加要求两张表行数相同，对应行宽度相同")
    return [[a + b for a, b in zip(u, v)] for u, v in zip(x, y)]


def dot_rows(x, w):
    """按行取点积，计算 X 乘 Wᵀ。"""
    return [[math.fsum(map(mul, row, weight)) for weight in w] for row in x]


def linear(x, w):
    if any(len(row) != len(w[0]) for row in x):
        raise ValueError(f"线性投影要求每行输入有 {len(w[0])} 个分量")

    def backward(dy):
        dx = dot_rows(dy, list(zip(*w)))
        dw = dot_rows(zip(*dy), list(zip(*x)))
        return dx, dw

    return dot_rows(x, w), backward


def norm(x, affine):
    """每个位置独立地在特征维上归一化。增益与平移在各个位置共享。"""
    gamma, beta = affine
    width = len(gamma)
    if any(len(row) != width for row in x):
        raise ValueError(f"层归一化要求每行输入有 {width} 个分量")
    inverse, standard, output = [], [], []
    for row in x:
        mean = math.fsum(row) / width
        variance = math.fsum((a - mean) ** 2 for a in row) / width
        inv = 1 / math.sqrt(variance + EPS)
        z = [(a - mean) * inv for a in row]
        inverse.append(inv)
        standard.append(z)
        output.append([g * u + b for g, u, b in zip(gamma, z, beta)])

    def backward(dy):
        dg, db = [0.0] * width, [0.0] * width
        dx = []
        for grad, z, inv in zip(dy, standard, inverse):
            dz = [g * a for g, a in zip(gamma, grad)]
            center = math.fsum(dz) / width
            scale = math.fsum(map(mul, dz, z)) / width
            dx.append([inv * (a - center - b * scale) for a, b in zip(dz, z)])
            for c in range(width):
                dg[c] += grad[c] * z[c]
                db[c] += grad[c]
        return dx, [dg, db]

    return output, backward


def gelu(x):
    """逐元素计算 x Φ(x)，反向使用 Φ(x) + x φ(x)。"""
    root = math.sqrt(2)
    cdf = [[0.5 * (1 + math.erf(a / root)) for a in row] for row in x]
    output = [[a * p for a, p in zip(row, probs)] for row, probs in zip(x, cdf)]

    def backward(dy):
        def slope(a, p):
            return p + a * math.exp(-0.5 * a * a) / math.sqrt(2 * math.pi)

        return [[g * slope(a, p) for g, a, p in zip(grad, row, probs)]
                for grad, row, probs in zip(dy, x, cdf)]

    return output, backward


def attention(q, k, v, head, head_grad):
    """按特征列切头，独立读前缀，再按原顺序拼回。"""
    width = WIDTH // HEADS

    def split(matrix, h):
        return [row[h * width:(h + 1) * width] for row in matrix]

    def join(parts):
        return [[a for row in group for a in row] for group in zip(*parts)]

    inputs = [(split(q, h), split(k, h), split(v, h)) for h in range(HEADS)]
    outputs, weights = zip(*(head(*part) for part in inputs))

    def backward(dy):
        grads = [head_grad(*part, weights[h], split(dy, h))
                 for h, part in enumerate(inputs)]
        dq, dk, dv = zip(*grads)
        return join(dq), join(dk), join(dv)

    return join(outputs), weights, backward
