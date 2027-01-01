"""Rust 书签练习的字节与集合参考模型。数据不含孤立代理码位。
仅用空格模拟题中的 trim，手动调用 ASCII 降小写。借用关系需交给 rustc 检查。
"""
from collections import Counter
from itertools import product


def boundary(text, count):
    offsets = [0]
    for scalar in text:
        offsets.append(offsets[-1] + len(scalar.encode("utf-8")))
    return offsets[min(count, len(text))]


def clean(text):
    t = text.strip(" ")
    b = t.encode("utf-8")
    owned = any(65 <= x <= 90 for x in b)
    return b.lower().decode("utf-8"), "O" if owned else "B"


def first_two(lines):
    visible = []
    for i, raw in enumerate(lines, 1):
        if raw.startswith("#"):
            continue
        if not raw:
            return i
        if len(visible) < 2:
            visible.append(raw)
    return visible


def labels(lines):
    out = {}
    for i, raw in enumerate(lines, 1):
        t, _ = clean(raw)
        if not t:
            return i
        if t.startswith("#"):
            continue
        k = t.encode("utf-8")[:boundary(t, 2)].decode("utf-8")
        if k in out:
            out[k][1] += 1
        elif len(out) < 2:
            out[k] = [i, 1]
    return [(k, first, count) for k, (first, count) in out.items()]


def reference(lines):
    """对照算法先把所有行存下来，再逐一回找首次行号和总数。"""
    data = [s.strip(" ").translate(str.maketrans("ABCDEFGHIJKLMNOPQRSTUVWXYZ",
                                               "abcdefghijklmnopqrstuvwxyz"))
            for s in lines]
    if "" in data:
        return data.index("") + 1
    keys = [s[:2] if not s.startswith("#") else None for s in data]
    order = sorted(set(keys) - {None}, key=keys.index)
    return [(k, keys.index(k) + 1, keys.count(k)) for k in order[:2]]


def main():
    s = "Qé河🌙Z"
    a, b = boundary(s, 2), boundary(s, 4)
    assert (a, b) == (3, 10) and s.encode()[a:b].decode() == "河🌙"
    print("1  字节边界", a, b)
    for t in ("", "书", "abc", "北岸甲乙", "ab", "e\u0301", s):
        for n in range(8):
            assert t.encode()[:boundary(t, n)].decode() == t[:n]

    cases = [" Sea ", "sea", " É ", "ÉTé", "  "]
    keys, choices = zip(*(clean(v) for v in cases))
    assert keys == ("sea", "sea", "É", "Été", "")
    assert "".join(choices) == "OBBOB"
    print("2  标题和分支", keys, "".join(choices))

    rows = ["#a", "sun", "#b", "#c", "fog", "sea"]
    picked = []
    inspected = 0
    for i, row in enumerate(rows, 1):
        inspected += 1
        if not row.startswith("#"):
            picked.append(i)
            if len(picked) == 2:
                break
    assert picked == [2, 5] and inspected == 5
    bad = ["ok", "ok2", "#skip", "", "end"]
    assert first_two(bad) == 4 and first_two(bad[:2]) == ["ok", "ok2"]
    print("3  原行号、调用次数", picked, inspected)

    words = ["oak", "ash", "oak", "oak", "elm", "ash"]
    counts = Counter(words)
    found = (words.index("ash") + 1, counts["ash"], len(counts))
    assert found == (2, 2, 3)
    order = ["z", "m", "z", "a", "m"]
    assert sorted(set(order)) == ["a", "m", "z"]
    index = {}
    for row, word in enumerate(order, 1):
        index.setdefault(word, [row, 0])[1] += 1
    by_input = [(word, *info) for word, info in index.items()]
    assert by_input == [("z", 1, 2), ("m", 2, 2), ("a", 4, 1)]
    print("4  首行、频次、创建数", found, "首次出现顺序", by_input)

    lines = [" #X ", "山Ab", "XY", "xylophone", "树", "山a!", "   "]
    assert labels(lines) == 7
    lines[-1] = " XY "
    assert labels(lines) == [("山a", 2, 2), ("xy", 3, 3)]
    print("30 天", labels(lines))
    for bad in [["a", "b", ""], ["a", "b", "a"]]:
        assert labels(bad) != labels(bad[:2])
    values = ["", " #x", " b ", "山a!", "山A", "É", "C", "C🌙z", "  "]
    checked = 0
    for size in range(5):
        for inputs in product(values, repeat=size):
            assert labels(inputs) == reference(inputs)
            checked += 1
    print(checked, "组两键与全表对照通过")


if __name__ == "__main__":
    main()
