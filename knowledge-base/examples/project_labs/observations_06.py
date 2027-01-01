def valid(o, h, low, c, size):
    return low <= min(o, c) <= max(o, c) <= h and size >= 0

print(valid(20, 24, 20, 24, 3))
print(valid(20, 24, 20, 25, 3))
