"""Two-resource convex budget model with projected-gradient diagnostics."""

import json
import math
import sys


TARGET = (2.0, 1.0)


def valid_budget(budget):
    if type(budget) not in (int, float) or not math.isfinite(budget) or not 0 < budget <= 10:
        raise ValueError("budget must be finite and in (0, 10]")
    return float(budget)


def project_triangle(point, budget):
    """Euclidean projection on x>=0, y>=0, x+y<=budget (2D only)."""
    budget = valid_budget(budget)
    if len(point) != 2 or any(type(v) not in (int, float) or not math.isfinite(v) for v in point):
        raise ValueError("point must contain two finite numbers")
    x, y = max(0.0, float(point[0])), max(0.0, float(point[1]))
    if x + y <= budget:
        return x, y

    # The budget binds. On the sloping edge, orthogonal projection
    # preserves x - y until it reaches an endpoint. Avoid squaring the
    # edge length, which can underflow even for a valid positive budget.
    smaller = max(0.0, (budget - abs(x - y)) / 2)
    larger = budget - smaller
    return (larger, smaller) if x >= y else (smaller, larger)


def objective(point):
    return 0.5 * ((point[0] - TARGET[0]) ** 2 + (point[1] - TARGET[1]) ** 2)


def dual_bound(budget, multiplier):
    """Infimum of L over x,y>=0 for a nonnegative budget multiplier."""
    budget = valid_budget(budget)
    if type(multiplier) not in (int, float) or not math.isfinite(multiplier) or multiplier < 0:
        raise ValueError("multiplier must be finite and nonnegative")
    x = max(0.0, TARGET[0] - multiplier)
    y = max(0.0, TARGET[1] - multiplier)
    return objective((x, y)) + multiplier * (x + y - budget)


def certificate_multiplier(budget):
    """Analytic dual optimum for this fixed target (2,1), not a generic solver."""
    budget = valid_budget(budget)
    if budget >= 3:
        return 0.0
    if budget >= 1:
        return (3 - budget) / 2
    return 2 - budget


def diagnostics(point, budget, step):
    budget = valid_budget(budget)
    lam = certificate_multiplier(budget)
    gradient = (point[0] - TARGET[0], point[1] - TARGET[1])
    projected = project_triangle((point[0] - step * gradient[0],
                                  point[1] - step * gradient[1]), budget)
    upper = objective(point)
    lower = dual_bound(budget, lam)
    return {
        "point": [point[0], point[1]],
        "objective": upper,
        "budget_violation": max(0.0, -point[0], -point[1], point[0] + point[1] - budget),
        "projected_gradient_norm": math.dist(point, projected) / step,
        "dual_multiplier": lam,
        "dual_lower_bound": lower,
        "primal_dual_gap": upper - lower,
        "next_point": projected,
    }


def solve(budget, *, step=0.25, tolerance=1e-9, max_iterations=1000):
    budget = valid_budget(budget)
    if type(step) not in (int, float) or not math.isfinite(step) or not 0 < step <= 1:
        raise ValueError("step must be finite and in (0, 1]")
    if type(tolerance) not in (int, float) or not math.isfinite(tolerance) or not 0 < tolerance <= 0.001:
        raise ValueError("tolerance must be finite and in (0, 0.001]")
    if type(max_iterations) is not int or max_iterations < 0:
        raise ValueError("max_iterations must be a nonnegative integer")
    point = (0.0, 0.0)
    trace = []
    for iteration in range(max_iterations + 1):
        report = diagnostics(point, budget, step)
        if iteration <= 5:
            trace.append({k: report[k] for k in ("point", "objective", "projected_gradient_norm",
                                                  "primal_dual_gap")})
        if (report["budget_violation"] <= 1e-12
                and report["projected_gradient_norm"] <= tolerance
                and -1e-12 <= report["primal_dual_gap"] <= tolerance):
            status = "converged"
            break
        if iteration == max_iterations:
            status = "max_iterations"
            break
        point = report["next_point"]
    del report["next_point"]
    report.update({"budget": budget, "step": step, "tolerance": tolerance,
                   "iterations": iteration, "status": status, "first_iterations": trace})
    return report


def main(argv):
    if len(argv) != 2:
        print("usage: constrained_budget_2d.py budget", file=sys.stderr)
        return 2
    try:
        result = solve(float(argv[1]))
    except ValueError as exc:
        print(f"input error: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
