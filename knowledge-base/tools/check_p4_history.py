from itertools import product

from project_checks import fails, need, run


def check(w):
    unpack, settle = w["unpack"], w["settle"]
    for n in range(33):
        raw = bytearray(b"\1Q"*n)
        got = unpack(raw)
        raw[:] = bytes(len(raw))
        need(got == [b"Q"]*n and all(type(b) is bytes for b in got), "快照或长度")
    need(unpack(bytearray(b"\x08abcdefgh")) == [b"abcdefgh"], "上界")
    for raw in (b"\0", b"\x09abcdefghi", b"\1X\2Y", b"\1A"*32 + b"\1", b"\1A"*33):
        fails(unpack, bytearray(raw))
    for depth in (True, 0, -1):
        fails(settle, [], depth)
    fails(settle, [["A","A"]], 2)
    choices = [[], ["A"], ["B","A"], ["A",None], ["B",None], ["B","A",None]]
    count = 0
    for seq, d in product(product(choices, repeat=3), (1,2,3,4)):
        expected, history = [], []
        for chain in seq:
            new = []
            for i, x in enumerate(chain):
                if x is not None and len(chain)-i >= d and x not in history:
                    new.append(x)
                    history.append(x)
            expected.append((new, sorted(x for x in history if x not in chain)))
        need(settle(list(seq), d) == expected, f"重组顺序 {seq} 深度 {d}")
        count += 1
    return f"快照边界与 {count} 组重组历史"


if __name__ == "__main__":
    run("P4-history", check, lambda w: print(w["settle"]([["A"],["B",None],["A",None]],2)), [
        ("len(raw) > 64", "len(raw) >= 64"),
        ("-depth+1", "-depth"),
        (" and x not in done", ""),
    ])
