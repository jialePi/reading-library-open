"""Finite card-counting exercises, not cryptographic software."""
from collections import Counter
from fractions import Fraction
from itertools import combinations, product


def columns(word):
    return [(word[:i], word[i:]) for i in range(1, len(word))
            if 1 <= i <= 4 and 1 <= len(word) - i <= 4]


def red_posterior(originals, suits):
    red = [item for item in originals for color in suits[item] if color == "R"]
    return Fraction(red.count("A"), len(red))


def card(s, a, x):
    return (s + a * x) % 7


def possibilities(x, y, z, w):
    return [(s, a) for s, a in product(range(7), repeat=2)
            if (card(s, a, x), card(s, a, z)) == (y, w)]


def property_checks():
    for x in range(1, 7):
        for s in range(7):
            # Every observed value is equally frequent at each possible origin.
            assert sorted(card(s, a, x) for a in range(7)) == list(range(7))
    for x, z in combinations(range(1, 7), 2):
        pairs = {(card(s, a, x), card(s, a, z)) for s, a in product(range(7), repeat=2)}
        assert len(pairs) == 49


def available_days():
    # Renaming the 20 days puts the first person's absences on days 0 and 1.
    possible = list(combinations(range(20), 2))
    counts = set()
    for b, c in product(possible, repeat=2):
        missing = Counter((0, 1) + b + c)
        counts.add(20 - sum(n >= 2 for n in missing.values()))
    return counts


def with_label(origins):
    remaining = [s for s in origins for a in range(7) if card(s, a, 1) == 6]
    white = [s for s in remaining if s in (1, 2)]
    return Fraction(remaining.count(2), len(remaining)), Fraction(white.count(2), len(white))


def main():
    splits = columns("ABCDEF")
    assert len(splits) == 3
    print(1, splits)

    shares = [red_posterior("AAAB", {"A": "RBB", "B": "RRB"}),
              red_posterior("AB", {"A": "RRRB", "B": "RBBB"}),
              red_posterior("AB", {"A": "RRBB", "B": "RRBB"})]
    assert shares == [Fraction(3, 5), Fraction(3, 4), Fraction(1, 2)]
    print(2, *shares)

    property_checks()
    pair = possibilities(2, 6, 5, 0)
    keep = [(s, a) for s, a in product(range(7), repeat=2) if card(s, a, 1) == 3]
    assert pair == [(3, 5)] and [s for s, a in keep if a == 0] == [3]
    print(3, pair, keep)

    enough = sum(sum(value != 0 for value in cases) >= 2
                 for cases in product(range(5), repeat=3))
    days = available_days()
    assert Fraction(enough, 125) == Fraction(896, 1000)
    assert days == {17, 18, 19, 20}
    print(4, Fraction(enough, 125), sorted(days))

    prior = with_label([1, 1, 1, 1, 2, 2, 3, 4])
    assert prior == (Fraction(1, 4), Fraction(1, 3))
    assert with_label([1, 2, 3, 4]) == (Fraction(1, 4), Fraction(1, 2))
    assert possibilities(1, 6, 3, 0) == [(2, 4)]
    assert possibilities(1, 6, 3, 2) == [(1, 5)]
    for large, small in product((0, 1), repeat=2):
        assert (large * 2 + small >= 2) == bool(large)
    print("day 30", *prior)


if __name__ == "__main__":
    main()
