"""Two-asset synthetic mean-variance arithmetic, not an investable optimizer."""

from decimal import Decimal


D = Decimal
mu_a, mu_b = D("0.08"), D("0.06")
var_a = var_b = D("0.04")
cov = D("0.01")


def variance(a, covar=cov):
    b = 1 - a
    return a * a * var_a + b * b * var_b + 2 * a * b * covar


half = D("0.5")
assert variance(half) == D("0.025")
assert half * mu_a + half * mu_b == D("0.07")
assert half * (half * var_a + half * cov) == D("0.0125")
assert 2 * D("0.0125") == variance(half)
assert variance(half, D("0.04")) == D("0.04")
assert variance(half, D("0.005")) == D("0.0225")  # estimated, not actual risk


def objective(a):
    b = 1 - a
    return a * mu_a + b * mu_b - variance(a)  # lambda=2


grid = [D(i) / 100 for i in range(101)]
unconstrained = max(grid, key=objective)
allowed = [a for a in grid if 2 * abs(a - half) <= D("0.20")]
constrained = max(allowed, key=objective)
assert unconstrained in (D("0.66"), D("0.67"))
assert constrained == D("0.60")
print("FIN-PORTFOLIO: variance, risk contributions and turnover-capped grid optimum passed")
