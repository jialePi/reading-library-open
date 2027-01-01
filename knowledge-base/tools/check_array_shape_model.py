"""Independent teaching model; deliberately does not import NumPy."""

from math import nan


def broadcast(a, b):
    out = []
    for x, y in zip(reversed(a), reversed(b), strict=False):
        if x != y and x != 1 and y != 1:
            raise ValueError((a, b))
        out.append(max(x, y))
    longer = a if len(a) > len(b) else b
    out.extend(reversed(longer[: abs(len(a) - len(b))]))
    return tuple(reversed(out))


assert broadcast((2, 3), (3,)) == (2, 3)
assert broadcast((2, 3), (2, 1)) == (2, 3)
assert broadcast((4, 1, 3), (5, 3)) == (4, 5, 3)
try:
    broadcast((2, 3), (2,))
except ValueError:
    pass
else:
    raise AssertionError("incompatible shapes accepted")

rows = [[10, 12, 14], [20, 22, 24]]
assert [sum(col) for col in zip(*rows)] == [30, 34, 38]  # axis=0 model
assert [sum(row) for row in rows] == [36, 66]  # axis=1 model
assert [[v - offset for v in row] for row, offset in zip(rows, [1, 2])] == [
    [9, 11, 13], [18, 20, 22]
]
values = [4, nan, 8]
valid = [v for v in values if v == v]
assert sum(valid) / len(valid) == 6
assert sum(0 if v != v else v for v in values) / len(values) == 4
print("PY-ARRAY: shape, axis, broadcast rejection, mask mean model passed")
