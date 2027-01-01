from collections import Counter
expected = set(range(5))
seen = Counter([0, 1, 3, 3, 4])
print(sorted(expected - seen.keys()))
print(sorted(k for k, n in seen.items() if n > 1))
