"""Predeclared initialization and bounded-input checks for the tiny XOR MLP."""

import json
import math

import tiny_mlp_lifecycle as mlp


INIT_SEEDS = (5, 11, 23)
AMPLITUDES = (0.0, 0.15, 0.30)


def fit_plan(train_rows, validation_rows, seeds=INIT_SEEDS):
    """Choose a checkpoint using validation rows only; never inspect test labels."""
    candidates = []
    for seed in seeds:
        model, epoch, _ = mlp.train(train_rows, validation_rows, seed=seed)
        candidates.append({"seed": seed, "best_epoch": epoch,
                           "train_loss": mlp.loss(model, train_rows),
                           "validation_loss": mlp.loss(model, validation_rows),
                           "model": model})
    chosen = min(candidates, key=lambda item: item["validation_loss"])
    return {"seed_order": list(seeds), "selected_seed": chosen["seed"],
            "selection_rule": "minimum validation cross-entropy; ties use seed order",
            "candidates": candidates}


def variants(x, amplitude):
    if amplitude < 0 or amplitude > .30:
        raise ValueError("the fixed XOR corner labels are only used up to amplitude .30")
    return [(x[0] + amplitude * dx, x[1] + amplitude * dy)
            for dx in (-1, 0, 1) for dy in (-1, 0, 1)]


def sample_loss(probability, label):
    return -math.log(probability) if label else -math.log1p(-probability)


def evaluate_model(model, test_rows, amplitudes=AMPLITUDES):
    """Paired 3x3 perturbations; a row fails if any predeclared variant fails."""
    result = []
    for amplitude in amplitudes:
        failures = []
        max_losses = []
        for row_id, (x, label) in enumerate(test_rows):
            probabilities = [mlp.forward(model, variant)[2]
                             for variant in variants(x, amplitude)]
            max_losses.append(max(sample_loss(p, label) for p in probabilities))
            if any(int(p >= .5) != label for p in probabilities):
                failures.append(row_id)
        result.append({"amplitude": amplitude,
                       "all_variant_accuracy": (len(test_rows) - len(failures)) / len(test_rows),
                       "mean_worst_loss": sum(max_losses) / len(max_losses),
                       "failed_row_ids": failures})
    return result


def report():
    train_rows, validation_rows, test_rows = mlp.data()
    plan = fit_plan(train_rows, validation_rows)
    candidates = []
    for item in plan["candidates"]:
        model = item["model"]
        candidates.append({"seed": item["seed"], "best_epoch": item["best_epoch"],
                           "train_loss": round(item["train_loss"], 6),
                           "validation_loss": round(item["validation_loss"], 6),
                           "test": [{**{k: v for k, v in case.items() if k != "mean_worst_loss"},
                                     "mean_worst_loss": round(case["mean_worst_loss"], 6)}
                                    for case in evaluate_model(model, test_rows)]})
    return {"data_seed": 41, "train_validation_test_counts": [120, 60, 60],
            "initialization_seeds": list(INIT_SEEDS), "amplitudes": list(AMPLITUDES),
            "perturbation_rule": "each row: Cartesian grid {-a,0,+a} x {-a,0,+a}; same corner label",
            "selection_rule": plan["selection_rule"], "selected_seed": plan["selected_seed"],
            "candidates": candidates}


if __name__ == "__main__":
    print(json.dumps(report(), ensure_ascii=False, indent=2))
