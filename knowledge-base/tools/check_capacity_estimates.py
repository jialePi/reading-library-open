"""Deterministic arithmetic for DESIGN-CAPACITY, not a load test."""

from math import isclose


daily = 1_000_000
average_rps = daily / 86_400
peak_rps = average_rps * 10
assert isclose(average_rps, 11.574074074, rel_tol=1e-9)
assert isclose(peak_rps, 115.74074074, rel_tol=1e-9)
assert isclose(0.1 * 20 + 0.9 * 2, 3.8)
assert isclose(daily * 3.8 * 30 / 1_000_000, 114)
assert isclose(114 * 3, 342)
assert 100 * 0.2 == 20
assert 100 * 1 != 20  # p95 cannot replace mean W
write_rps = 116 * 0.2
db_operations = write_rps * 2
assert isclose(db_operations, 46.4)
assert isclose((write_rps - 40 / 2) * 900, 2880)
assert (120 - 100) * 600 == 12000
print("DESIGN-CAPACITY: units, storage, bottleneck, queue and Little-law checks passed")
