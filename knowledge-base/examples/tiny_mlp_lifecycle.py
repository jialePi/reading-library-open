"""Train, select, save, reload, and evaluate a tiny neural network on synthetic XOR."""

import json
import math
import random
from pathlib import Path


def data(seed=41):
    rng = random.Random(seed)
    rows = []
    for _ in range(240):
        a, b = rng.randrange(2), rng.randrange(2)
        x = (a + rng.uniform(-.17, .17), b + rng.uniform(-.17, .17))
        rows.append((x, a ^ b))
    return rows[:120], rows[120:180], rows[180:]


def sigmoid(z):
    return 1 / (1 + math.exp(-z)) if z >= 0 else math.exp(z) / (1 + math.exp(z))


def init(seed=5, width=4):
    rng = random.Random(seed)
    return {"w1": [[rng.uniform(-1, 1) for _ in range(2)] for _ in range(width)],
            "b1": [0.0] * width,
            "w2": [rng.uniform(-1, 1) for _ in range(width)], "b2": 0.0}


def forward(model, x):
    hidden = [math.tanh(sum(w * v for w, v in zip(row, x)) + bias)
              for row, bias in zip(model["w1"], model["b1"])]
    logit = sum(w * h for w, h in zip(model["w2"], hidden)) + model["b2"]
    return hidden, logit, sigmoid(logit)


def loss(model, rows):
    # Softplus avoids log(0) and works for large logits.
    return sum(max(z, 0) + math.log1p(math.exp(-abs(z))) - y * z
               for x, y in rows for _, z, _ in [forward(model, x)]) / len(rows)


def gradients(model, rows):
    width = len(model["w2"])
    g = {"w1": [[0.0, 0.0] for _ in range(width)],
         "b1": [0.0] * width, "w2": [0.0] * width, "b2": 0.0}
    for x, y in rows:
        hidden, _, p = forward(model, x)
        delta_out = p - y
        g["b2"] += delta_out
        for j in range(width):
            g["w2"][j] += delta_out * hidden[j]
            delta_hidden = delta_out * model["w2"][j] * (1 - hidden[j] ** 2)
            g["b1"][j] += delta_hidden
            for k in range(2):
                g["w1"][j][k] += delta_hidden * x[k]
    n = len(rows)
    return {"w1": [[v/n for v in row] for row in g["w1"]],
            "b1": [v/n for v in g["b1"]],
            "w2": [v/n for v in g["w2"]], "b2": g["b2"]/n}


def step(model, gradient, rate=.7):
    width = len(model["w2"])
    for j in range(width):
        model["w2"][j] -= rate * gradient["w2"][j]
        model["b1"][j] -= rate * gradient["b1"][j]
        for k in range(2):
            model["w1"][j][k] -= rate * gradient["w1"][j][k]
    model["b2"] -= rate * gradient["b2"]


def accuracy(model, rows):
    return sum((forward(model, x)[2] >= .5) == y for x, y in rows) / len(rows)


def train(train_rows, validation_rows, seed=5, max_epochs=600, patience=80):
    model = init(seed)
    best = None
    best_loss = float("inf")
    best_epoch = 0
    history = []
    for epoch in range(1, max_epochs + 1):
        step(model, gradients(model, train_rows))
        validation_loss = loss(model, validation_rows)
        if epoch in (1, 50, 200, max_epochs):
            history.append((epoch, round(loss(model, train_rows), 4), round(validation_loss, 4)))
        if validation_loss < best_loss - 1e-9:
            best_loss = validation_loss
            best = json.loads(json.dumps(model))
            best_epoch = epoch
        if epoch - best_epoch >= patience:
            break
    return best, best_epoch, history


def save(model, path):
    Path(path).write_text(json.dumps({"architecture": "2-tanh4-sigmoid1", "model": model}),
                          encoding="utf-8")


def load(path):
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    if payload["architecture"] != "2-tanh4-sigmoid1":
        raise ValueError("unexpected architecture")
    return payload["model"]


def report():
    train_rows, validation_rows, test_rows = data()
    model, epoch, history = train(train_rows, validation_rows)
    prevalence = sum(y for _, y in train_rows) / len(train_rows)
    baseline_label = int(prevalence >= .5)
    baseline_test = sum(y == baseline_label for _, y in test_rows) / len(test_rows)
    return {"counts": [len(train_rows), len(validation_rows), len(test_rows)],
            "train_prevalence": round(prevalence, 4), "baseline_test_accuracy": round(baseline_test, 4),
            "best_epoch": epoch, "history": history,
            "test_loss": round(loss(model, test_rows), 4),
            "test_accuracy": round(accuracy(model, test_rows), 4)}


if __name__ == "__main__":
    print(json.dumps(report(), indent=2))
