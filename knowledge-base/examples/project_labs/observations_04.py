pairs = [(0.8, 1), (0.6, 0), (0.9, None)]
errors = [(p - y)**2 for p, y in pairs if y is not None]
print(len(errors), len(pairs), round(sum(errors) / len(errors), 3))
