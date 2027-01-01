"""Checks numerical teaching examples; not a literature-quality evaluator."""

from decimal import Decimal as D


def mean_by_mix(warm_fraction, warm, cold):
    return warm_fraction * warm + (1 - warm_fraction) * cold


assert mean_by_mix(D(".9"), D(80), D(130)) == 85
assert mean_by_mix(D(".2"), D(80), D(130)) == 120
assert mean_by_mix(D(".9"), D(100), D(100)) == 100
assert (100 - 85) / 100 == 0.15
assert (120 - 100) / 100 == 0.2
assert D(100 - 80) / D(100) == D("0.2")
print("WRITE-EVIDENCE: synthetic warm/cold mean and reversal arithmetic passed")
