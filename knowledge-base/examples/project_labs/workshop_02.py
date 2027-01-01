from bisect import bisect_right
queue = []
for level, name in [(2, "A"), (1, "B"), (2, "C")]:
    pos = bisect_right([v for v, _ in queue], level)
    queue.insert(pos, (level, name))
print([name for _, name in queue])
