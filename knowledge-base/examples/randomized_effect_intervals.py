"""Two effect intervals for one completely randomized 4/4 teaching experiment.

Exact inversion requires a constant additive unit effect. The Neyman interval is
only a large-sample normal approximation for a general finite-population ATE.
"""

from fractions import Fraction
from itertools import combinations
import json
import math


def as_fraction_vector(values):
    return tuple(Fraction(value) for value in values)


def assignments(n, n_treated):
    return tuple(combinations(range(n), n_treated))


def validate(observed, treated):
    n = len(observed)
    chosen = tuple(sorted(treated))
    if n < 4 or len(set(chosen)) != len(chosen) or not all(
            type(i) is int and 0 <= i < n for i in chosen):
        raise ValueError("invalid assignment")
    if len(chosen) < 2 or n - len(chosen) < 2:
        raise ValueError("both groups need at least two observations")
    return chosen


def mean_difference(values, treated):
    chosen = set(treated)
    n = len(values)
    return (sum(values[i] for i in chosen) / len(chosen)
            - sum(values[i] for i in range(n) if i not in chosen) / (n - len(chosen)))


def sample_variance(values):
    average = sum(values) / len(values)
    return sum((value - average) ** 2 for value in values) / (len(values) - 1)


def neyman_normal_interval(observed, treated):
    chosen = validate(observed, treated)
    treated_values = [observed[i] for i in chosen]
    control_values = [observed[i] for i in range(len(observed)) if i not in chosen]
    effect = float(mean_difference(observed, chosen))
    proxy_variance = (float(sample_variance(treated_values)) / len(chosen)
                      + float(sample_variance(control_values)) / len(control_values))
    se = math.sqrt(proxy_variance)
    return {"estimate": effect, "variance_proxy": proxy_variance,
            "estimated_se": se,
            "nominal_95_interval": [effect - 1.96 * se, effect + 1.96 * se]}


def randomization_terms(observed, treated):
    """D_S(Y(0;delta)) = a_S - b_S*delta for each possible assignment S."""
    chosen = validate(observed, treated)
    original = set(chosen)
    n_treated = len(chosen)
    n_control = len(observed) - n_treated
    terms = []
    for alternative in assignments(len(observed), n_treated):
        overlap = len(original.intersection(alternative))
        a = mean_difference(observed, alternative)
        b = Fraction(overlap, n_treated) - Fraction(n_treated - overlap, n_control)
        terms.append((a, b))
    return terms, mean_difference(observed, chosen)


def extreme_count(terms, original_difference, delta):
    threshold = abs(original_difference - delta)
    return sum(abs(a - b * delta) >= threshold for a, b in terms)


def exact_randomization_p(observed, treated, delta):
    observed = as_fraction_vector(observed)
    terms, original_difference = randomization_terms(observed, treated)
    count = extreme_count(terms, original_difference, Fraction(delta))
    return Fraction(count, len(terms))


def _accepted(count, total, alpha):
    return Fraction(count, total) > alpha  # reject when p <= alpha


def _merge_cells(cells):
    """Union accepted open intervals and accepted singleton breakpoints."""
    cells.sort(key=lambda cell: (cell[0] is not None,
                                 Fraction(0) if cell[0] is None else cell[0],
                                 cell[1] is None,
                                 Fraction(0) if cell[1] is None else cell[1]))
    merged = []
    for current in cells:
        if not merged:
            merged.append(current)
            continue
        low, high, low_closed, high_closed = current
        prev_low, prev_high, prev_lc, prev_hc = merged[-1]
        touches = (prev_high is None or low is None or prev_high > low
                   or (prev_high == low and (prev_hc or low_closed)))
        if not touches:
            merged.append(current)
            continue
        if prev_high is None or (high is not None and prev_high > high):
            merged[-1] = (prev_low, prev_high, prev_lc, prev_hc)
        elif high is None or high > prev_high:
            merged[-1] = (prev_low, high, prev_lc, high_closed)
        else:
            merged[-1] = (prev_low, high, prev_lc, prev_hc or high_closed)
    return tuple(merged)


def constant_effect_confidence_set(observed, treated, alpha=Fraction(1, 20)):
    """Invert exact two-sided randomization tests over all real additive effects."""
    if not (0 < alpha < 1):
        raise ValueError("alpha must be in (0,1)")
    observed = as_fraction_vector(observed)
    terms, original_difference = randomization_terms(observed, treated)
    breakpoints = set()
    for a, b in terms:
        # Solve a-b*delta = +(Dobs-delta) and = -(Dobs-delta).
        if b != 1:
            breakpoints.add((a - original_difference) / (b - 1))
        if b != -1:
            breakpoints.add((a + original_difference) / (b + 1))
    breaks = sorted(breakpoints)
    cells = []
    for i in range(len(breaks) + 1):
        low = None if i == 0 else breaks[i - 1]
        high = None if i == len(breaks) else breaks[i]
        probe = (high - 1 if low is None else low + 1 if high is None
                 else (low + high) / 2)
        if _accepted(extreme_count(terms, original_difference, probe), len(terms), alpha):
            cells.append((low, high, False, False))
        if i < len(breaks) and _accepted(
                extreme_count(terms, original_difference, breaks[i]), len(terms), alpha):
            cells.append((breaks[i], breaks[i], True, True))
    return _merge_cells(cells)


def variance_from_potentials(control, treated):
    n = len(control)
    if n < 4 or n % 2 or len(treated) != n:
        raise ValueError("equal-size groups require an even population of at least four")
    effects = [treated[i] - control[i] for i in range(n)]
    s1 = sample_variance(treated)
    s0 = sample_variance(control)
    s_effect = sample_variance(effects)
    return {"finite_ate": sum(effects) / n, "s1": s1, "s0": s0,
            "s_effect": s_effect,
            "true_design_variance": s1 / (n // 2) + s0 / (n // 2) - s_effect / n,
            "expected_variance_proxy": s1 / (n // 2) + s0 / (n // 2)}


def coverage_audit(control, treatment, true_delta=None):
    """Synthetic full-potential oracle; never usable with real observed-only data."""
    n = len(control)
    if n < 4 or n % 2 or len(treatment) != n:
        raise ValueError("equal-size groups require an even population of at least four")
    if true_delta is not None and any(treatment[i] - control[i] != true_delta for i in range(n)):
        raise ValueError("exact inversion audit needs a constant unit effect")
    accepted_exact = accepted_normal = 0
    estimates = []
    proxies = []
    for chosen in assignments(n, n // 2):
        selected = set(chosen)
        observed = tuple(treatment[i] if i in selected else control[i] for i in range(n))
        normal = neyman_normal_interval(observed, chosen)
        estimates.append(normal["estimate"])
        proxies.append(normal["variance_proxy"])
        target = sum(treatment[i] - control[i] for i in range(n)) / n
        accepted_normal += normal["nominal_95_interval"][0] <= target <= normal["nominal_95_interval"][1]
        if true_delta is not None:
            accepted_exact += exact_randomization_p(observed, chosen, true_delta) > Fraction(1, 20)
    count = math.comb(n, n // 2)
    result = {"assignments": count,
              "mean_estimate": sum(estimates) / count,
              "enumerated_design_variance": sum((value - target) ** 2 for value in estimates) / count,
              "mean_variance_proxy": sum(proxies) / count,
              "normal_interval_coverage": accepted_normal / count}
    if true_delta is not None:
        result["constant_effect_exact_coverage"] = accepted_exact / count
    return result


def main():
    control = tuple(range(8))
    true_delta = 3
    treated = (0, 2, 4, 6)
    observed = tuple(control[i] + (true_delta if i in treated else 0)
                     for i in range(8))
    components = constant_effect_confidence_set(observed, treated)
    if len(components) != 1 or components[0][0] is None or components[0][1] is None:
        raise AssertionError("worked example unexpectedly has disconnected/unbounded set")
    result = {"assignment": treated, "observed": observed,
              "neyman": neyman_normal_interval(observed, treated),
              "constant_effect_test": {"p_delta_0": str(exact_randomization_p(observed, treated, 0)),
                                       "p_delta_3": str(exact_randomization_p(observed, treated, 3)),
                                       "confidence_set": [str(components[0][0]), str(components[0][1])],
                                       "endpoints_included": [components[0][2], components[0][3]]},
              "constant_effect_oracle": {
                  "potential_variance": variance_from_potentials(control,
                                                                  tuple(x + true_delta for x in control)),
                  "reassignment_audit": coverage_audit(control,
                                                         tuple(x + true_delta for x in control), true_delta)},
              "heterogeneous_oracle": {
                  "potential_variance": variance_from_potentials(control,
                                                                  tuple(2 * x for x in control)),
                  "reassignment_audit": coverage_audit(control, tuple(2 * x for x in control))}}
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
