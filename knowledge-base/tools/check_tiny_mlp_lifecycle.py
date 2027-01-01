"""Check an end-to-end training path and selected backpropagation derivatives."""

import json
import math
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "examples"))
import tiny_mlp_lifecycle as mlp


def check():
    train, validation, test = mlp.data()
    assert len(train) == 120 and len(validation) == len(test) == 60
    model = mlp.init()
    sample = train[:3]
    g = mlp.gradients(model, sample)
    epsilon = 1e-5
    for key, indexes in (("w1", (0, 0)), ("b1", (1,)), ("w2", (2,)), ("b2", ())):
        target = model[key]
        for index in indexes:
            target = target[index]
        target_g = g[key]
        for index in indexes:
            target_g = target_g[index]
        def perturb(value):
            copy = json.loads(json.dumps(model))
            spot = copy[key]
            for index in indexes[:-1]:
                spot = spot[index]
            if indexes:
                spot[indexes[-1]] += value
            else:
                copy[key] += value
            return mlp.loss(copy, sample)
        numerical = (perturb(epsilon) - perturb(-epsilon)) / (2 * epsilon)
        assert math.isclose(numerical, target_g, abs_tol=1e-8)
    best, epoch, history = mlp.train(train, validation)
    assert 1 <= epoch <= 600
    assert mlp.loss(best, train) < mlp.loss(mlp.init(), train)
    assert mlp.accuracy(best, test) > .9
    assert mlp.report() == mlp.report()
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "model.json"
        mlp.save(best, path)
        restored = mlp.load(path)
        assert all(mlp.forward(best, x)[2] == mlp.forward(restored, x)[2] for x, _ in test)
    # The held-out labels are not an argument to training or validation selection.
    inverted_test = [(x, 1-y) for x, y in test]
    assert mlp.train(train, validation)[:2] == (best, epoch)
    assert mlp.accuracy(best, inverted_test) == 1 - mlp.accuracy(best, test)
    print("PASS: four derivatives, training, validation checkpoint, reload/inference, held-out label isolation")


if __name__ == "__main__":
    check()
