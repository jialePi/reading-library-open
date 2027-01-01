"""Hand and adversarial checks for three-variable elimination and sensitivity."""

import importlib.util
import math
from pathlib import Path
import sys

PROGRAM = Path(__file__).resolve().parents[1] / "examples" / "linear_system_3x3.py"
spec = importlib.util.spec_from_file_location("linear_system_3x3", PROGRAM)
model = importlib.util.module_from_spec(spec)
spec.loader.exec_module(model)


def close(values, expected, tolerance=1e-10):
    assert all(math.isclose(a, b, rel_tol=tolerance, abs_tol=tolerance)
               for a, b in zip(values, expected)), (values, expected)


regular_a = [[0, 1, 1], [1, 1, 0], [1, 0, 1]]
regular_b = [5, 3, 4]
regular = model.solve(regular_a, regular_b)
close(regular["solution"], [1, 2, 3])
assert regular["swaps"] == [[1, 2]]
assert model.residual_infinity(regular_a, regular_b, regular["solution"]) == 0
try:
    model.solve(regular_a, regular_b, partial_pivot=False)
except ValueError:
    pass
else:
    raise AssertionError("zero first pivot accepted without a swap")

# New nonsingular matrices with a known x, not the worked example's augmented rows.
for a, x in [([[2, 1, 0], [0, 3, 1], [1, 0, 2]], [2, -1, 3]),
             ([[0, 0, 2], [3, 0, 1], [0, 4, 1]], [-2, 1, 5]),
             ([[1, 2, 3], [0, 1, 4], [5, 6, 0]], [1, 0, -1])]:
    b = [sum(row[j] * x[j] for j in range(3)) for row in a]
    solved = model.solve(a, b)["solution"]
    close(solved, x)
    assert model.residual_infinity(a, b, solved) < 1e-10

exercise_a = [[2, 1, 0], [0, 3, 1], [1, 0, 2]]
exercise_b = [3, 0.03, 8]
exercise_x = model.solve(exercise_a, exercise_b)["solution"]
close(exercise_x, [2 - 0.06 / 13, -1 + 0.12 / 13, 3 + 0.03 / 13])
assert model.residual_infinity(exercise_a, exercise_b, exercise_x) < 1e-10

epsilon = 1 / 1000
ill_a = [[1, 1, 0], [1, 1 + epsilon, 0], [0, 0, 1]]
original = [2, 2 + epsilon, 1]
changed = [2, 2 + 2 * epsilon, 1]
close(model.solve(ill_a, original)["solution"], [1, 1, 1])
close(model.solve(ill_a, changed)["solution"], [0, 2, 1])
small_residual = model.residual_infinity(ill_a, original, [0, 2, 1])
assert math.isclose(small_residual, epsilon, rel_tol=1e-10)
assert small_residual / max(abs(v) for v in original) < 0.001
assert max(abs(u - v) for u, v in zip([0, 2, 1], [1, 1, 1])) == 1
assert math.isclose((2 + epsilon) ** 2 / epsilon, 4004.001, rel_tol=1e-12)

report = model.report()
assert report["pivot_choice"]["stored_rhs_first"] == 1.0
close(report["pivot_choice"]["partial_pivot"]["solution"], [1, 1, 1])
close(report["pivot_choice"]["no_pivot"]["solution"], [0, 1, 1])
assert report["pivot_choice"]["partial_pivot_residual_infinity"] == 0.0
assert report["pivot_choice"]["no_pivot_residual_infinity"] == 1.0

for a, b in [([[1, 2], [2, 4]], [3, 6]),
             ([[1, 2], [2, 4]], [3, 7]),
             ([[1, 2, 3]], [1]),
             ([[1, float("nan")], [0, 1]], [1, 1])]:
    try:
        model.solve(a, b)
    except ValueError:
        pass
    else:
        raise AssertionError("invalid or singular system accepted")

print("PASS: hand 3x3, three unseen systems, tiny RHS change/large solution change, small residual, pivot contrast and invalid systems")
