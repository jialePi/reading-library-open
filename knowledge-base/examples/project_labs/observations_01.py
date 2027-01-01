ticks = [(10, 2), (13, 1), (9, 4), (11, 1)]
prices = [p for p, _ in ticks]
print(prices[0], max(prices), min(prices), prices[-1])
print(sum(n for _, n in ticks))
