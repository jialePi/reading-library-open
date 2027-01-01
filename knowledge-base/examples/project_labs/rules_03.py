values = [6, 7, 8, 9, 7, 8]
bits = [v % 2 for v in values]
changed = [1 - b if v in (6, 9) else b
           for v, b in zip(values, bits)]
print("".join(map(str, bits)))
print("".join(map(str, changed)))
