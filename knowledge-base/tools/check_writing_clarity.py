"""Checks numerical scope of a fictional three-machine writing example."""

from decimal import Decimal as D


baseline = [D(x) for x in (100, 110, 90)]
treatment = [D(x) for x in (80, 90, 70)]
assert len(baseline) == len(treatment) == 3
assert [b - a for b, a in zip(baseline, treatment)] == [D(20)] * 3
mean_b = sum(baseline) / len(baseline)
mean_a = sum(treatment) / len(treatment)
assert (mean_b, mean_a, mean_b - mean_a) == (100, 80, 20)
assert (mean_b - mean_a) / mean_b == D("0.20")
assert (mean_b - mean_a) / mean_a == D("0.25")
print("WRITE-CLARITY: paired differences, means and denominator-dependent percentages passed")
