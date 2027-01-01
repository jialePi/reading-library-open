"""Design-based stratified proportion lesson with an exact small-population audit.

The 1.96 interval is a normal approximation, not an exact coverage guarantee.
"""

from dataclasses import dataclass
from itertools import combinations, product
import json
import math


@dataclass(frozen=True)
class Stratum:
    population: int
    sampled: int
    successes: int

    def __post_init__(self):
        if any(type(value) is not int for value in
               (self.population, self.sampled, self.successes)):
            raise ValueError("counts must be integers")
        if not (2 <= self.sampled <= self.population and
                0 <= self.successes <= self.sampled):
            raise ValueError("need 2<=sampled<=population and valid successes")


def estimate(strata):
    """Fixed stratum sizes, independent SRS without replacement in each stratum."""
    if not strata:
        raise ValueError("nonempty strata required")
    z = 1.96
    total_population = sum(item.population for item in strata)
    total_sampled = sum(item.sampled for item in strata)
    weighted = 0.0
    estimated_variance = 0.0
    components = []
    for item in strata:
        weight = item.population / total_population
        rate = item.successes / item.sampled
        sample_variance = (item.sampled / (item.sampled - 1)) * rate * (1 - rate)
        fpc = 1 - item.sampled / item.population
        contribution = weight * weight * fpc * sample_variance / item.sampled
        weighted += weight * rate
        estimated_variance += contribution
        components.append({"weight": weight, "rate": rate,
                           "sample_variance": sample_variance,
                           "fpc": fpc, "variance_contribution": contribution})
    se = math.sqrt(estimated_variance)
    return {"unweighted_sample_rate": sum(item.successes for item in strata) / total_sampled,
            "weighted_rate": weighted, "estimated_variance": estimated_variance,
            "estimated_se": se,
            "approximate_95_interval": [max(0.0, weighted - z * se),
                                         min(1.0, weighted + z * se)],
            "components": components}


def enumerate_small_design():
    """Known synthetic population is an audit oracle, not information a survey has."""
    populations = ((1, 1, 1, 0), (1, 1, 0, 0, 0, 0))
    sample_sizes = (2, 3)
    true_rate = sum(sum(group) for group in populations) / sum(map(len, populations))
    possible = []
    selections = [list(combinations(range(len(group)), sample_size))
                  for group, sample_size in zip(populations, sample_sizes)]
    for selected_a, selected_b in product(*selections):
        sample = (Stratum(4, 2, sum(populations[0][i] for i in selected_a)),
                  Stratum(6, 3, sum(populations[1][i] for i in selected_b)))
        outcome = estimate(sample)
        low, high = outcome["approximate_95_interval"]
        possible.append((outcome["weighted_rate"], outcome["estimated_variance"],
                         low <= true_rate <= high))
    count = len(possible)
    return {"designs": count, "true_finite_rate": true_rate,
            "mean_estimate": sum(item[0] for item in possible) / count,
            "exact_design_variance": sum((item[0] - true_rate) ** 2 for item in possible) / count,
            "mean_estimated_variance": sum(item[1] for item in possible) / count,
            "approximate_interval_coverage": sum(item[2] for item in possible) / count}


def main():
    report = {"larger_stratified_example": estimate((Stratum(400, 80, 60),
                                                       Stratum(600, 60, 12))),
              "small_exact_design_audit": enumerate_small_design()}
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
