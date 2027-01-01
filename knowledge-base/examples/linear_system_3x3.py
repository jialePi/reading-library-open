"""Three small linear systems: elimination, input sensitivity, pivot choice.

Teaching code, not a general-purpose numerical linear algebra library.
"""

import json
import math


def solve(matrix, rhs, *, partial_pivot=True):
    n = len(rhs)
    if n == 0 or len(matrix) != n or any(len(row) != n for row in matrix):
        raise ValueError("expected nonempty square system")
    if any(not math.isfinite(float(value)) for row in matrix for value in row) or any(
            not math.isfinite(float(value)) for value in rhs):
        raise ValueError("finite values required")
    work = [[float(value) for value in row] + [float(rhs[i])]
            for i, row in enumerate(matrix)]
    swaps = []
    for column in range(n):
        chosen = (max(range(column, n), key=lambda row: abs(work[row][column]))
                  if partial_pivot else column)
        if work[chosen][column] == 0.0:
            raise ValueError("zero pivot; no unique solution established")
        if chosen != column:
            work[column], work[chosen] = work[chosen], work[column]
            swaps.append([column + 1, chosen + 1])
        for row in range(column + 1, n):
            multiplier = work[row][column] / work[column][column]
            work[row][column] = 0.0
            for j in range(column + 1, n + 1):
                work[row][j] -= multiplier * work[column][j]
    x = [0.0] * n
    for row in range(n - 1, -1, -1):
        x[row] = (work[row][n] - math.fsum(work[row][j] * x[j]
                                          for j in range(row + 1, n))) / work[row][row]
    return {"solution": x, "swaps": swaps}


def residual_infinity(matrix, rhs, x):
    return max(abs(float(rhs[i]) - math.fsum(float(a) * x[j]
                                           for j, a in enumerate(row)))
               for i, row in enumerate(matrix))


def report():
    regular_a = [[0, 1, 1], [1, 1, 0], [1, 0, 1]]
    regular_b = [5, 3, 4]
    regular = solve(regular_a, regular_b)
    regular["residual_infinity"] = residual_infinity(regular_a, regular_b, regular["solution"])

    epsilon = 0.001
    sensitive_a = [[1, 1, 0], [1, 1 + epsilon, 0], [0, 0, 1]]
    sensitive_b = [2, 2 + epsilon, 1]
    changed_b = [2, 2 + 2 * epsilon, 1]
    sensitive = {"epsilon": epsilon,
                 "original_solution": solve(sensitive_a, sensitive_b)["solution"],
                 "changed_solution": solve(sensitive_a, changed_b)["solution"],
                 "changed_rhs_infinity": epsilon,
                 "candidate_solution": [0, 2, 1],
                 "candidate_residual_infinity": residual_infinity(
                     sensitive_a, sensitive_b, [0, 2, 1]),
                 "condition_infinity_exact_formula": "(2+epsilon)^2/epsilon",
                 "condition_infinity_value": (2 + epsilon) ** 2 / epsilon}

    tiny = 1e-20
    pivot_a = [[tiny, 1, 0], [1, 1, 0], [0, 0, 1]]
    pivot_b = [1 + tiny, 2, 1]
    pivoted = solve(pivot_a, pivot_b)
    unpivoted = solve(pivot_a, pivot_b, partial_pivot=False)
    pivot_choice = {"tiny": tiny, "stored_rhs_first": pivot_b[0],
                    "partial_pivot": pivoted,
                    "partial_pivot_residual_infinity": residual_infinity(
                        pivot_a, pivot_b, pivoted["solution"]),
                    "no_pivot": unpivoted,
                    "no_pivot_residual_infinity": residual_infinity(
                        pivot_a, pivot_b, unpivoted["solution"])}
    return {"regular": regular, "sensitive": sensitive, "pivot_choice": pivot_choice}


if __name__ == "__main__":
    print(json.dumps(report(), ensure_ascii=False, indent=2))
