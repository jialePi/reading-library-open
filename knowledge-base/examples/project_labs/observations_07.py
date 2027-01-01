closing = [8, 11, 9, 12]
opening = [7, 8, 13, 10]
for i, price in enumerate(closing):
    if price > 10:
        print(i, opening[i+1] if i+1 < len(opening) else None)
