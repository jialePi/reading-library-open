"""Pure arithmetic and paper grids. No native memory operations."""
from itertools import product


def rows(origin, width, height, stride):
    assert 0 <= origin and 0 < width <= stride and height > 0
    return [[origin + r * stride + c for c in range(width)] for r in range(height)]


def positions(grid):
    return {p for row in grid for p in row}


def copy_letters(text, source, destination, count, method):
    assert 0 <= source and 0 <= destination and 0 < count
    assert max(source, destination) + count <= len(text)
    if method == "snapshot":
        piece = text[source:source + count]
        return text[:destination] + piece + text[destination + count:]
    assert method in ("forward", "reverse")
    order = range(count)
    paper = list(text)
    for i in order if method == "forward" else reversed(order):
        paper[destination + i] = paper[source + i]
    return "".join(paper)


def check_directions():
    cases = 0
    for length in range(1, 9):
        text = "ABCDEFGH"[:length]
        for count in range(1, length + 1):
            for a, b in product(range(length - count + 1), repeat=2):
                original = copy_letters(text, a, b, count, "snapshot")
                order = "forward" if b <= a else "reverse"
                assert copy_letters(text, a, b, count, order) == original
                if abs(a - b) >= count:
                    assert copy_letters(text, a, b, count, "reverse") == original
                    assert copy_letters(text, a, b, count, "forward") == original
                cases += 1
    return cases


def paint(order):
    canvas = list("ABCDEFGHIJKL")
    for r in order:
        for c in (1, 2):
            canvas[3 * (r + 1) + c] = canvas[3 * r + c]
    return ["".join(canvas[start:start + 3]) for start in range(0, 12, 3)]


def main():
    cells = positions(rows(3, 4, 3, 7))
    assert (len(cells), max(cells) + 1) == (12, 21)
    strides = [s for s in range(3, 24) if max(positions(rows(2, 3, 4, s))) < 23]
    assert strides == [3, 4, 5, 6]
    print(1, len(cells), max(cells) + 1, strides)

    whole = rows(2, 6, 4, 9)
    piece = [row[3:6] for row in whole[1:3]]
    assert piece == [[14, 15, 16], [23, 24, 25]]
    foreign = positions(rows(4, 3, 2, 8)) - positions(rows(0, 5, 3, 8))
    assert foreign == {5, 6, 13, 14}
    print(2, piece, sorted(foreign))

    expected = [("ABABCDEH", "ABABABAH"), ("CDEFGFGH", "GFGFGFGH")]
    for (a, b, way), pair in zip([(0, 2, "forward"), (2, 0, "reverse")], expected, strict=True):
        result = tuple(copy_letters("ABCDEFGH", a, b, 5, mode) for mode in ("snapshot", way))
        assert result == pair
        print(3, result)
    print("single-row comparisons", check_directions())

    cards = {"A": ("东", 7), "B": ("西", 7), "C": ("东", 8),
             "D": ("西", 7), "E": ("东", 9)}
    current = {"东": 9, "西": 7}
    live = "".join(name for name, (desk, batch) in cards.items() if batch == current[desk])
    assert live == "BDE"
    assert min(k for k in range(1, 5) if k % 2 == 0) == 2
    print(4, live)

    board = rows(1, 3, 4, 6 - 1)
    assert [r[1:] for r in board] == [[2, 3], [7, 8], [12, 13], [17, 18]]
    correct, wrong = paint([2, 1, 0]), paint([0, 1, 2])
    assert correct == ["ABC", "DBC", "GEF", "JHI"]
    assert wrong == ["ABC", "DBC", "GBC", "JBC"]
    print("day 30", board, correct, wrong)


if __name__ == "__main__":
    main()
