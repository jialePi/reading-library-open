windows = [(1, 5), (6, 9), (7, 10), (8, 12)]
print([start for start, end in windows if end < 10])
