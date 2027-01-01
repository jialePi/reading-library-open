"""Independent geometric, KKT, dual-bound and CLI checks for the 2D model."""

from pathlib import Path
import importlib.util
import json
import math
import random
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]
PROGRAM = ROOT / "examples/constrained_budget_2d.py"
spec = importlib.util.spec_from_file_location("constrained_budget_2d", PROGRAM)
model = importlib.util.module_from_spec(spec)
spec.loader.exec_module(model)


def close(actual, expected, tolerance=1e-8):
    assert abs(actual - expected) <= tolerance, (actual, expected)


def cli(value):
    return subprocess.run([sys.executable, str(PROGRAM), value],
                          capture_output=True, text=True, check=False)


def main():
    # Exact active-set answers worked independently of the iterative solver.
    cases = [
        (0.5, (0.5, 0.0), 1.625, 1.5),
        (1.0, (1.0, 0.0), 1.0, 1.0),
        (1.5, (1.25, 0.25), 0.5625, 0.75),
        (2.0, (1.5, 0.5), 0.25, 0.5),
        (2.5, (1.75, 0.75), 0.0625, 0.25),
        (3.0, (2.0, 1.0), 0.0, 0.0),
        (4.0, (2.0, 1.0), 0.0, 0.0),
    ]
    for budget, point, value, multiplier in cases:
        report = model.solve(budget)
        assert report["status"] == "converged", report
        for got, wanted in zip(report["point"], point):
            close(got, wanted)
        close(report["objective"], value)
        close(report["dual_multiplier"], multiplier)
        close(report["dual_lower_bound"], value)
        assert report["budget_violation"] <= 1e-12
        assert report["projected_gradient_norm"] <= 1e-9
        assert -1e-12 <= report["primal_dual_gap"] <= 1e-9
        # KKT at the independently stated analytic answer.
        mu_y = max(0.0, multiplier - 1.0)
        close(point[0] - 2 + multiplier, 0)
        close(point[1] - 1 + multiplier - mu_y, 0)
        close(multiplier * (sum(point) - budget), 0)
        close(mu_y * point[1], 0)

    for point, wanted in [((-1, 1), (0, 1)), ((3, 2), (1.5, 0.5)),
                          ((2, -1), (2, 0)), ((10, 10), (1, 1)),
                          ((0.2, 0.3), (0.2, 0.3))]:
        projected = model.project_triangle(point, 2)
        for got, expected in zip(projected, wanted):
            close(got, expected)

    # For tiny budgets the squared edge length rounds to zero. Check
    # coordinates directly so an absolute tolerance cannot hide a zero.
    tiny = 1e-200
    assert model.project_triangle((1, 1), tiny) == (tiny / 2, tiny / 2)
    assert model.project_triangle((1, -1), tiny) == (tiny, 0)
    assert model.project_triangle((1, 2), tiny) == (0, tiny)
    small_report = cli("1e-200")
    assert small_report.returncode == 0 and small_report.stderr == ""
    assert json.loads(small_report.stdout)["status"] == "converged"

    # Projection variational inequality against sampled feasible points.
    rng = random.Random(20261023)
    geometric_checks = 0
    dual_checks = 0
    for _ in range(250):
        p = (rng.uniform(-4, 6), rng.uniform(-4, 6))
        q = model.project_triangle(p, 2)
        assert min(q) >= -1e-12 and sum(q) <= 2 + 1e-12
        for _ in range(4):
            a, b = rng.random(), rng.random()
            z = (2 * min(a, b), 2 * (max(a, b) - min(a, b)))
            assert (p[0] - q[0]) * (z[0] - q[0]) + (p[1] - q[1]) * (z[1] - q[1]) <= 1e-10
            geometric_checks += 1
            lam = rng.uniform(0, 3)
            assert model.dual_bound(2, lam) <= model.objective(z) + 1e-12
            dual_checks += 1

    truncated = model.solve(2, max_iterations=0)
    assert truncated["status"] == "max_iterations" and truncated["iterations"] == 0
    assert truncated["primal_dual_gap"] > 2
    sample = cli("2")
    assert sample.returncode == 0 and sample.stderr == ""
    assert json.loads(sample.stdout)["status"] == "converged"
    bad = ["0", "-1", "11", "nan", "inf", "oops"]
    for item in bad:
        result = cli(item)
        assert result.returncode == 2 and result.stdout == "" and result.stderr.startswith("input error:")
    for kwargs in ({"step": 0}, {"step": 1.1}, {"tolerance": 0},
                   {"max_iterations": -1}, {"max_iterations": 1.5}):
        try:
            model.solve(2, **kwargs)
        except ValueError:
            pass
        else:
            raise AssertionError(kwargs)
    assert math.isclose(model.dual_bound(2, 0.5), 0.25)
    print(json.dumps({"active_set_cases": len(cases), "projection_inequalities": geometric_checks,
                      "dual_lower_bound_checks": dual_checks, "invalid_cli": len(bad),
                      "budget_2_iterations": model.solve(2)["iterations"]}))


if __name__ == "__main__":
    main()
