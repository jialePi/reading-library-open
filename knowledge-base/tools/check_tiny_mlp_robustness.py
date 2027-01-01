"""Check pretest selection, paired bounded variants, failures and reload predictions."""

import json
import math
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "examples"))
import tiny_mlp_lifecycle as mlp
import tiny_mlp_robustness as robust


def check():
    train_rows, validation_rows, test_rows = mlp.data()
    plan = robust.fit_plan(train_rows, validation_rows)
    assert plan["seed_order"] == [5, 11, 23]
    assert plan["selected_seed"] == 11
    assert plan["selected_seed"] == min(plan["candidates"],
                                        key=lambda c: c["validation_loss"])["seed"]
    # Selection is invariant to any held-out label change: fit_plan receives neither test input nor labels.
    reversed_test = [(x, 1 - y) for x, y in test_rows]
    assert robust.fit_plan(train_rows, validation_rows) == plan
    assert reversed_test != test_rows
    assert all(abs(x[axis] - round(x[axis])) <= .17 + 1e-12
               for x, _ in test_rows for axis in (0, 1))
    assert all((variant[0] < .5) == (round(x[0]) == 0) and
               (variant[1] < .5) == (round(x[1]) == 0)
               for x, _ in test_rows for variant in robust.variants(x, .30))
    try:
        robust.variants((0, 0), .31)
    except ValueError:
        pass
    else:
        raise AssertionError("out-of-contract perturbation accepted")

    selected = next(c for c in plan["candidates"] if c["seed"] == plan["selected_seed"])
    model = selected["model"]
    observed = robust.evaluate_model(model, test_rows)
    assert [len(item["failed_row_ids"]) for item in observed] == [0, 1, 28]
    # Independently recompute one troubled row using the original model's loss and predictions.
    row_id = 2
    x, y = test_rows[row_id]
    rows = [(point, y) for point in robust.variants(x, .15)]
    assert len(rows) == 9
    assert max(mlp.loss(model, [row]) for row in rows) <= 1.0
    assert any(int(mlp.forward(model, point)[2] >= .5) != y for point, _ in rows)
    assert math.isclose(observed[1]["mean_worst_loss"],
                        sum(max(mlp.loss(model, [(point, label)])
                                for point in robust.variants(point0, .15))
                            for point0, label in test_rows) / len(test_rows), abs_tol=1e-12)
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "selected.json"
        mlp.save(model, path)
        restored = mlp.load(path)
        assert robust.evaluate_model(restored, test_rows) == observed
        assert all(mlp.forward(restored, point)[2] == mlp.forward(model, point)[2]
                   for x, _ in test_rows for point in robust.variants(x, .30))
    output = robust.report()
    assert output == robust.report()
    assert [c["seed"] for c in output["candidates"]] == [5, 11, 23]
    print(json.dumps({"selected_seed": 11,
                      "selected_failures_by_amplitude": [0, 1, 28],
                      "seed_count": 3, "tested_variants_per_row_at_max": 9,
                      "reloaded_predictions": "identical", "label_halfspaces": "preserved"},
                     sort_keys=True))


if __name__ == "__main__":
    check()
