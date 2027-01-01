prices = [8, 12, 14, 10]
avg = prices[0]
for price in prices[1:]:
    avg = (price + avg) / 2
    print(avg)
