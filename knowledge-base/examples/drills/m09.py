"""纸笔练习的有限枚举。只复核给定协议和翻转模型，不模拟实际链路。"""

from itertools import combinations, product


def frames(bits):
    """已知第一帧的起点。格式失败时不返回部分结果。"""
    pos = 0
    result = []
    while pos < len(bits):
        start = pos
        size = bits[pos:pos+2]
        if len(size) != 2 or size == "00":
            raise ValueError(f"头有误，起点 {pos+1}")
        pos += 2
        n = int(size, 2)
        if pos + n > len(bits):
            raise ValueError("帧尾不全")
        result.append((start + 1, bits[pos:pos+n]))
        pos += n
    return result


def stuff(symbols):
    return "".join({"E": "E0", "F": "E1"}.get(c, c) for c in symbols)


def unstuff(stream):
    result = []
    assert stream[0] == stream[-1] == "F"
    for part in stream.split("F"):
        if not part:
            continue
        row = []
        tokens = iter(part)
        for c in tokens:
            if c != "E":
                row.append(c)
                continue
            digit = next(tokens, None)
            if digit not in ("0", "1"):
                break
            row.append("EF"[int(digit)])
        else:
            result.append("".join(row))
    return result


CODE = dict(zip("ABCD", ("00000", "00111", "11001", "11110")))


def decode(bits):
    candidates = [name for name, word in CODE.items()
                  if sum(a != b for a, b in zip(bits, word, strict=True)) <= 1]
    return candidates[0] if len(candidates) == 1 else "X"


def flip(bits, start, length):
    """从 1 计数的位号，按连续一段翻转。"""
    return "".join(str(1 - int(ch)) if start <= i < start + length else ch
                   for i, ch in enumerate(bits, 1))


def check_frames():
    starts = [pos for pos, value in frames(flip("110011010", 1, 1))]
    assert starts == [1, 4, 7]
    assert frames("100011000") == [(1, "00"), (5, "000")]
    assert frames(flip("100011000", 2, 1)) == [(1, "001"), (6, "00")]
    assert unstuff("FPE1FQEFFE0RFSE2FTF") == ["PF", "ER", "T"]
    assert unstuff("FABCFDE0F") == ["ABC", "DE"]
    for n in range(1, 5):
        for row in product("EF01P", repeat=n):
            s = "".join(row)
            assert unstuff("F" + stuff(s) + "F") == [s]
    print("头的位置", starts, "交付符号数", sum(map(len, unstuff("FPE1FQEFFE0RFSE2FTF"))))


def check_distance():
    decisions = "".join(map(decode, ("01010", "10001", "00011", "11111")))
    assert decisions == "XCBD"
    for name, word in CODE.items():
        assert decode(word) == name
        for i in range(1, 6):
            assert decode(flip(word, i, 1)) == name
        doubles = flip(flip(word, 1, 1), 3, 1)
        assert decode(doubles) == "X"
    for symbols in product("01", repeat=5):
        distances = [sum(a != b for a, b in zip(symbols, word, strict=True))
                     for word in CODE.values()]
        if min(distances) > 1:
            assert min(distances) == 2 and distances.count(2) > 1
    for erased in combinations(range(5), 2):
        kept = {tuple(word[i] for i in range(5) if i not in erased) for word in CODE.values()}
        assert len(kept) == 4
    assert CODE["A"][:2] == CODE["B"][:2]
    assert decode(flip(CODE["A"], 3, 2)) == "B"
    print("逐行译码", decisions, "所有双擦除都可还原")


def order(rows):
    return [(r, c) for c in range(1, 6) for r in range(1, rows + 1)]


def check_order():
    hit = [r for r, c in order(4)[6:12]]
    assert [r for r in range(1, 5) if hit.count(r) > 1] == [3, 4]
    assert [order(3)[i-1] for i in (2, 3, 8, 9)] == [(2, 1), (3, 1), (2, 3), (3, 3)]
    assert order(3).index((1, 5)) + 1 == 13
    print("四行交织中被击中的行", hit)


def encode(messages):
    return "".join(CODE[messages[r-1]][c-1] for r, c in order(len(messages)))


def check_review():
    payload, = unstuff("FNEFE0E0NPE1F")
    assert len(payload) == 5
    bits = "".join(f"{'NEFP'.index(c):02b}" for c in payload)
    assert decode(bits[::2]) + decode(bits[1::2]) == "BD"
    matches = []
    for pair in product(CODE, repeat=2):
        original = encode(pair)
        assert original != bits
        for n in range(1, 5):
            for pos in range(1, 12 - n):
                if flip(original, pos, n) == bits:
                    matches.append(("".join(pair), pos, n))
    assert sorted(matches) == [("AC", 7, 4), ("BD", 5, 2)]
    print("可能来源（消息、起点、长度）", matches)
    for word in product(CODE, repeat=4):
        before = encode(word)
        for n in range(1, 5):
            for pos in range(1, 22 - n):
                after = flip(before, pos, n)
                assert tuple(decode(after[r::4]) for r in range(4)) == word
    print("四行方案通过全部 256 种输入及每种 74 个非空突发位置与长度组合")


if __name__ == "__main__":
    check_frames()
    check_distance()
    check_order()
    check_review()
