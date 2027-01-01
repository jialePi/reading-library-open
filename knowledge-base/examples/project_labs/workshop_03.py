from bisect import bisect_left, bisect_right
levels = [1, 2, 2, 2, 4]
for k in [2, 3, 5]:
    lo = bisect_left(levels, k)
    hi = bisect_right(levels, k)
    print(lo, hi, hi - lo)
