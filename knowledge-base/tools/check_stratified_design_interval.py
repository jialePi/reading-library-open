"""Exact rational and combinatorial checks for a stratified SRS teaching model."""

from fractions import Fraction
from math import comb, isclose, sqrt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "examples"))
from stratified_design_interval import Stratum, enumerate_small_design, estimate


def near(observed, expected):
    assert isclose(observed, float(expected), rel_tol=1e-12, abs_tol=1e-12), (observed, expected)


def main():
    larger = estimate((Stratum(400, 80, 60), Stratum(600, 60, 12)))
    near(larger["unweighted_sample_rate"], Fraction(72, 140))
    near(larger["weighted_rate"], Fraction(2, 5) * Fraction(3, 4)
         + Fraction(3, 5) * Fraction(1, 5))
    # Compute each component from counts using exact fractions, independent of code floats.
    a = Fraction(2, 5) ** 2 * Fraction(4, 5) * Fraction(15, 79) / 80
    b = Fraction(3, 5) ** 2 * Fraction(9, 10) * Fraction(48, 295) / 60
    near(larger["estimated_variance"], a + b)
    near(larger["estimated_se"], sqrt(float(a + b)))
    lower, upper = larger["approximate_95_interval"]
    near(lower, Fraction(21, 50) - 1.96 * sqrt(float(a + b)))
    near(upper, Fraction(21, 50) + 1.96 * sqrt(float(a + b)))
    assert upper < 0.5

    small = enumerate_small_design()
    assert small["designs"] == comb(4, 2) * comb(6, 3) == 120
    near(small["true_finite_rate"], Fraction(1, 2))
    near(small["mean_estimate"], Fraction(1, 2))
    # Full finite-population S_A^2=1/4, S_B^2=4/15; no sample-based approximation.
    true_variance = Fraction(2, 5) ** 2 * Fraction(1, 2) * Fraction(1, 4) / 2
    true_variance += Fraction(3, 5) ** 2 * Fraction(1, 2) * Fraction(4, 15) / 3
    assert true_variance == Fraction(13, 500)
    near(small["exact_design_variance"], true_variance)
    near(small["mean_estimated_variance"], true_variance)

    # A separate hypergeometric-count enumeration verifies approximate coverage.
    covered = 0
    for success_a in range(3):
        ways_a = comb(3, success_a) * comb(1, 2 - success_a) if 0 <= 2 - success_a <= 1 else 0
        for success_b in range(4):
            ways_b = comb(2, success_b) * comb(4, 3 - success_b) if 0 <= 3 - success_b <= 4 else 0
            if ways_a * ways_b == 0:
                continue
            bounds = estimate((Stratum(4, 2, success_a), Stratum(6, 3, success_b)))["approximate_95_interval"]
            if bounds[0] <= 0.5 <= bounds[1]:
                covered += ways_a * ways_b
    assert covered == 84
    near(small["approximate_interval_coverage"], Fraction(84, 120))

    census = estimate((Stratum(2, 2, 1), Stratum(3, 3, 2)))
    near(census["estimated_variance"], 0)
    near(census["weighted_rate"], Fraction(3, 5))
    for invalid in ((1, 1, 1), (4, 5, 1), (4, 2, 3), (4, 2, True)):
        try:
            Stratum(*invalid)
            raise AssertionError("invalid stratum accepted")
        except ValueError:
            pass
    print("PASS stratified design: exact large fractions, finite-population variance, "
          "120-design enumeration, 84/120 coverage, census and invalid counts")


if __name__ == "__main__":
    main()
