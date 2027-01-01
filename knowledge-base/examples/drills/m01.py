"""灯光指令的字节模型。穷举小范围，对照先拍快照的直接算法。
这里不给 Python 列表施加 C 指针规则。分配失败用显式开关模拟。
"""


def decode(x):
    return x >> 5, (x & 31) + 1


def encode(color, beats):
    if not (0 <= color < 8 and 1 <= beats <= 32):
        raise ValueError("指令超出范围")
    return color * 32 + beats - 1


def reserve(capacity, used, extra):
    if not (0 <= used <= capacity and capacity > 0 and extra >= 0):
        raise ValueError("容量无效")
    new = used + extra
    while capacity < new:
        capacity *= 2
    return capacity, new


def duplicate(buf, n, start, count, point):
    """就地插入。列表长度充当固定容量，返回新长度或 None。"""
    if not (0 <= n <= len(buf) and 0 <= start <= n and 0 <= point <= n):
        return None
    if not (0 <= count <= n - start and count <= len(buf) - n):
        return None
    if count:
        for i in range(n - 1, point - 1, -1):
            buf[i + count] = buf[i]
        for j in range(count):
            i = start + j
            buf[point + j] = buf[i if i < point else i + count]
    return n + count


def recolor(buf, n, point, new_color, *, fail=False):
    """有效的长度、下标和不同的新颜色由调用者保证。"""
    color, beats = decode(buf[point])
    if beats < 2:
        return None
    replacement = [encode(color, 1), encode(new_color, 1)]
    if beats > 2:
        replacement.append(encode(color, beats - 2))
    more = len(replacement) - 1
    if n + more > len(buf):
        if fail:
            return None
        buf.extend([None] * (n + more - len(buf)))
    for i in range(n - 1, point, -1):
        buf[i + more] = buf[i]
    buf[point:point + 1 + more] = replacement
    return n + more


def playback(data):
    return [v // 32 for v in data for _ in range(v % 32 + 1)]


def main():
    for x in range(256):
        c, t = decode(x)
        assert (c, t) == (x // 32, x % 32 + 1)
        assert encode(c, t) == x
        extended = (x + 1) % 256
        assert (decode(extended) == (c, t + 1)) == (t < 32)
    total = len(playback([95, 128, 255]))
    assert total == 65
    print("1  合计拍数", total)
    for x in [61, 63, 255]:
        print(x, decode(x), "整字节加一并存回", decode((x + 1) % 256))

    original = [8, 6, 7, 5, 3, 0, 9]
    a = original.copy()
    a[2:4] = a[5:7]
    assert a[:4] == original[:2] + original[5:]
    print("2  搬动与剩余", len(original[5:]), len(a[:4]), "有效", a[:4])
    left = [2, 4, 6, 8, 10, 12, 14]
    wrong = left.copy()
    for i in range(3, 7):
        left[i - 2] = left[i]
    for i in reversed(range(3, 7)):
        wrong[i - 2] = wrong[i]
    assert left == [2, 8, 10, 12, 14, 12, 14]
    assert wrong[:5] == [2, 12, 14, 12, 14]
    print("左移", left, "反向逐格的错例", wrong)

    cap, n, trace = 3, 2, []
    for extra in [1, 4, 2, 7]:
        cap, n = reserve(cap, n, extra)
        trace.append(cap)
    assert trace == [3, 12, 12, 24]
    print("3  容量", trace)

    positions = [i if i < 2 else i + 4 for i in range(1, 5)]
    assert positions == [1, 6, 7, 8]
    cases = 0
    for n in range(9):
        seq = list(range(n))  # 让每格的值能唯一标识旧位置
        for start in range(n + 2):
            for count in range(n + 2):
                for p in range(n + 2):
                    for spare in range(n + 1):
                        original = seq + [None] * spare
                        test = original.copy()
                        length = duplicate(test, n, start, count, p)
                        if start + count > n or p > n or count > spare:
                            assert test == original and length is None
                        else:
                            want = seq[:p] + seq[start:start + count] + seq[p:]
                            assert length == len(want) and test[:length] == want
                        cases += 1
    print("4  来源", positions, "快照对照", cases, "组")

    old = [32, 99, 7, 193]
    sample = old + [None]
    assert recolor(sample, 4, 1, 5) == 6
    assert sample == [32, 96, 160, 97, 7, 193]
    print("30 天", sample, "拍数", len(playback(sample)))
    for x in range(256):
        original = [32, x, 7, 193]
        for c in range(8):
            if c == x // 32:
                continue
            for cap in [4, 5, 6]:
                for fail in [False, True]:
                    buf = original + [None] * (cap - 4)
                    before = buf.copy()
                    n = recolor(buf, 4, 1, c, fail=fail)
                    beats = x % 32 + 1
                    required = 6 if beats > 2 else 5
                    if beats == 1 or (fail and cap < required):
                        assert n is None and buf == before
                    else:
                        assert n == required
                        expect = playback(original)
                        expect[2] = c  # 第一条恰有一拍
                        assert playback(buf[:n]) == expect
                        assert buf[:1] == original[:1] and buf[n-2:n] == original[2:]


if __name__ == "__main__":
    main()
