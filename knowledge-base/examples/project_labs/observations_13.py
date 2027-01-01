delta = [9, -2, -1]
print(sum(delta) / len(delta))
for i in range(len(delta)):
    rest = delta[:i] + delta[i+1:]
    print(sum(rest) / len(rest))
