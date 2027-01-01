def merge(a, b):
    if b[0] - a[0] != 5:
        return None
    return a[0], a[1], max(a[2], b[2]), min(a[3], b[3]), b[4], a[5]+b[5]

a = (0, 12, 15, 10, 14, 7)
b = (5, 14, 16, 13, 15, 2)
print(merge(a, b))
print(merge(b, a))
