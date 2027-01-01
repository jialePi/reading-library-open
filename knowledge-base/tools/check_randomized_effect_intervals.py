"""Independent finite-assignment checks for exact and approximate effect intervals."""

from fractions import Fraction
from itertools import combinations
from math import isclose, sqrt
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "examples"))
import randomized_effect_intervals as lesson


def near(actual, expected):
    assert isclose(actual, float(expected), rel_tol=1e-12, abs_tol=1e-12), (actual, expected)


def direct_p(observed, treated, delta):
    """Reconstruct both potential outcomes, then enumerate assignments directly."""
    n = len(observed)
    original = set(treated)
    control = [Fraction(observed[i]) - (delta if i in original else 0)
               for i in range(n)]
    treatment = [value + delta for value in control]
    def difference(chosen):
        selected = set(chosen)
        treated_mean = sum(treatment[i] for i in selected) / len(selected)
        control_mean = sum(control[i] for i in range(n) if i not in selected) / (n - len(selected))
        return treated_mean - control_mean
    observed_stat = abs(difference(treated) - delta)
    assignments = list(combinations(range(n), len(treated)))
    extreme = sum(abs(difference(chosen) - delta) >= observed_stat
                  for chosen in assignments)
    return Fraction(extreme, len(assignments))


def in_components(value, components):
    for low, high, low_closed, high_closed in components:
        if low is not None and (value < low or (value == low and not low_closed)):
            continue
        if high is not None and (value > high or (value == high and not high_closed)):
            continue
        return True
    return False


def main():
    original = (0, 2, 4, 6)
    observed = (3, 1, 5, 3, 7, 5, 9, 7)
    normal = lesson.neyman_normal_interval(observed, original)
    near(normal["estimate"], 2)
    near(normal["variance_proxy"], Fraction(10, 3))
    near(normal["estimated_se"], sqrt(Fraction(10, 3)))
    near(normal["nominal_95_interval"][0], 2 - 1.96 * sqrt(Fraction(10, 3)))
    near(normal["nominal_95_interval"][1], 2 + 1.96 * sqrt(Fraction(10, 3)))

    for delta, expected in ((-5, Fraction(2, 70)), (-4, Fraction(4, 70)),
                            (0, Fraction(32, 70)), (3, Fraction(48, 70)),
                            (8, Fraction(4, 70)), (9, Fraction(2, 70))):
        assert lesson.exact_randomization_p(observed, original, delta) == expected
        assert direct_p(observed, original, Fraction(delta)) == expected
    components = lesson.constant_effect_confidence_set(observed, original)
    assert components == ((Fraction(-4), Fraction(8), True, True),)
    for numerator in range(-41, 42):
        delta = Fraction(numerator, 4)
        assert in_components(delta, components) == (direct_p(observed, original, delta) > Fraction(1, 20))

    # The breakpoint algorithm must agree with direct imputation beyond the worked case.
    rng = random.Random(20261024)
    for _ in range(30):
        alternative_observed = tuple(rng.randrange(-4, 9) for _ in range(8))
        alternative_treated = tuple(sorted(rng.sample(range(8), 4)))
        parts = lesson.constant_effect_confidence_set(alternative_observed, alternative_treated)
        for numerator in range(-32, 33):
            delta = Fraction(numerator, 4)
            assert in_components(delta, parts) == (
                direct_p(alternative_observed, alternative_treated, delta) > Fraction(1, 20))

    base = tuple(range(8))
    constant = lesson.coverage_audit(base, tuple(x + 3 for x in base), 3)
    assert constant["assignments"] == 70
    near(constant["mean_estimate"], 3)
    near(constant["enumerated_design_variance"], 3)
    near(constant["mean_variance_proxy"], 3)
    near(constant["constant_effect_exact_coverage"], Fraction(68, 70))
    near(constant["normal_interval_coverage"], Fraction(62, 70))
    heterogeneous = lesson.coverage_audit(base, tuple(2 * x for x in base))
    near(heterogeneous["mean_estimate"], Fraction(7, 2))
    near(heterogeneous["enumerated_design_variance"], Fraction(27, 4))
    near(heterogeneous["mean_variance_proxy"], Fraction(15, 2))
    assert "constant_effect_exact_coverage" not in heterogeneous
    for bad in ((0, 0, 2, 4), (0, 2, 4, 8), (0, 2.0, 4, 6)):
        try:
            lesson.neyman_normal_interval(observed, bad)
            raise AssertionError("bad assignment accepted")
        except ValueError:
            pass
    try:
        lesson.coverage_audit(base, tuple(2 * x for x in base), 3)
        raise AssertionError("heterogeneous effects mislabeled constant")
    except ValueError:
        pass
    print("PASS effect intervals: hand variance, direct Fisher imputation, exact real-line "
          "set vs 30 alternate traces, 70-assignment coverage and heterogeneity boundary")


if __name__ == "__main__":
    main()
