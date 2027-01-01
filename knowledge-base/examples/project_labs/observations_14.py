end = {("A", "calm"): 1002, ("B", "calm"): 1005,
       ("A", "stress"): 993, ("B", "stress"): 991}
for case in ["calm", "stress"]:
    gap = end["B", case] - end["A", case]
    print(case, round(100 * gap / 1000, 2))
