def first(path):
    for x in path:
        if x >= 12:
            return "upper"
        if x <= 8:
            return "lower"
    return "neither"

for path in [[10, 12, 8, 11], [10, 8, 12, 11], [10, 11]]:
    print(first(path))
