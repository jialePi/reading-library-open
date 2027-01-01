from bisect import bisect_right
times = [3, 8, 14]
for t in [2, 3, 7, 9]:
    i = bisect_right(times, t) - 1
    print(t, None if i < 0 else times[i])
