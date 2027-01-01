"""Minimal train/serve state contract; no third-party ML runtime."""

import json


def read_feature(row):
    if not isinstance(row, dict) or set(row) != {"x"}:
        raise ValueError("expected one feature named x")
    # bool is an int subclass, but the exercise only accepts plain integers.
    if type(row["x"]) is not int or not 0 <= row["x"] <= 100:
        raise ValueError("expected exactly one integer feature x from 0 to 100")
    return row["x"]


def fit_centering(training):
    if not training:
        raise ValueError("empty training set")
    return {"features": ["x"], "mean": sum(map(read_feature, training)) / len(training), "version": 1}


def transform(row, state):
    if state != {"features": ["x"], "mean": state.get("mean"), "version": 1}:
        raise ValueError("unsupported state")
    return read_feature(row) - state["mean"]


train = [{"x": x} for x in (0, 2, 4)]
test = [{"x": 100}]
state = fit_centering(train)
assert state["mean"] == 2
assert transform(test[0], state) == 98
assert transform(train[2], state) == 2
leaked = fit_centering(train + test)
assert leaked["mean"] == 26.5
assert transform(train[2], leaked) == -22.5
restored = json.loads(json.dumps(state))
assert transform({"x": 4}, restored) == 2
assert transform({"x": 0}, restored) == -2
assert transform({"x": 100}, restored) == 98
assert [transform(row, restored) for row in (train[2], test[0])] == [2, 98]
assert transform(train[2], fit_centering(train + [{"x": 10}])) == 0
for row in (None, {}, {"y": 4}, {"x": 4, "extra": 1}, {"x": True}, {"x": 1.2}, {"x": -1}, {"x": 101}):
    for operation, args in ((fit_centering, ([row],)), (transform, (row, restored))):
        try:
            operation(*args)
        except ValueError:
            pass
        else:
            raise AssertionError(f"schema mismatch accepted: {row!r}")
print("PY-TRAIN: fit-scope leakage, persisted state, schema rejection passed")
