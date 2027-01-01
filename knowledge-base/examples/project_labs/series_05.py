rows = [(0.9, 1), (0.8, 0), (0.7, 1), (0.6, 0)]
for cutoff in [0.6, 0.7, 0.9]:
    chosen = [y for p, y in rows if p >= cutoff]
    print(cutoff, sum(chosen), len(chosen), len(rows))
