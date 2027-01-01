def filled(ahead, requested, volume):
    return min(requested, max(0, volume - ahead))

print([filled(4, 3, v) for v in [2, 4, 5, 9]])
