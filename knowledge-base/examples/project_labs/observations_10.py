values = [100, 120, 90, 110, 125]
peak = values[0]
for v in values:
    peak = max(peak, v)
    print(peak, round(100 * (peak - v) / peak, 1))
