def settle(rows, end):
    eligible = [(t, p) for t, p in rows if t <= end]
    if not eligible:
        return None
    t, p = max(eligible, key=lambda row: row[0])
    return p if end - t <= 3 else None

print(settle([(17, 50), (21, 40)], 20))
print(settle([(16, 50)], 20))
