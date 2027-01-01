"""纸上语言的语法树、自由变量、替换和求值。用有限样本找反例，通用结论仍需论证。"""
from itertools import count, product


def free(e):
    if isinstance(e, int):
        return set()
    if isinstance(e, str):
        return {e}
    if e[0] == "let":
        _, name, rhs, body = e
        return free(rhs) | (free(body) - {name})
    _, a, b = e
    return free(a) | free(b)


def replace(e, target, value, fresh):
    """fresh 提供整棵树和替换式中均未用过的不同名字。"""
    if isinstance(e, int):
        return e
    if isinstance(e, str):
        return value if e == target else e
    if e[0] == "let":
        _, name, rhs, body = e
        rhs = replace(rhs, target, value, fresh)
        if target != name and target in free(body):
            if name in free(value):
                new = next(fresh)
                body = replace(body, name, new, fresh)
                name = new
            body = replace(body, target, value, fresh)
        return "let", name, rhs, body
    op, a, b = e
    return op, replace(a, target, value, fresh), replace(b, target, value, fresh)


def run(e, env):
    if isinstance(e, int):
        return e
    if isinstance(e, str):
        return env[e]
    if e[0] == "let":
        _, name, rhs, body = e
        return run(body, env | {name: run(rhs, env)})
    op, a, b = e
    left = run(a, env)
    right = run(b, env)
    if op == "+":
        return left + right
    if op == "-":
        return left - right
    assert op.startswith("div")
    if not right:
        raise ZeroDivisionError(op[3:])
    return left // right


def observe(e, **env):
    try:
        return run(e, env)
    except ZeroDivisionError as exc:
        return str(exc)


def live(code):
    """用 (写入名, 读取名串) 描述指令。最后一行返回，只读不写。"""
    before = set()
    after = []
    for dest, inputs in reversed(code):
        if dest:
            after.append("".join(sorted(before)))
        before.discard(dest)
        before.update(inputs)
    assert not before
    return after[::-1]


def call(n, k):
    # 独立模拟原函数的调用顺序
    if not n:
        return "A"
    p = 18 // n + k
    q = n
    local = q - 1
    return 12 // q + p + local


if __name__ == "__main__":
    left = ("let", "r", ("+", "n", "t"), ("+", "r", "s"))
    right = ("let", "s", "k", ("+", "n", "s"))
    expr = ("let", "n", ("+", "n", "r"), ("-", left, right))
    assert sorted(free(expr)) == list("knrst")
    inner = ("+", "p", "u")
    cut = ("let", "p", ("-", "u", 1), inner)
    assert free(cut) == {"u"} and free(inner) == {"p", "u"}
    assert observe(cut, u=12) == observe(inner, p=11, u=12) == 23
    assert observe(inner, p=10, u=12) == 22
    print("1  外部名字", sorted(free(expr)), sorted(free(cut)), sorted(free(inner)))

    tree = ("let", "y", 5, ("+", "x", ("let", "x", ("-", "x", "y"), ("+", "x", "y"))))
    safe = replace(tree, "x", ("-", "y", 2), iter(["z"]))
    nested = ("let", "i", ("+", "i", 1),
              ("+", ("let", "i", ("+", "i", 2), ("-", "w", "i")), "i"))
    both = replace(nested, "w", ("+", "i", 3), (f"i{n}" for n in count(1)))
    bad = ("let", "i", ("+", "i", 1),
           ("+", ("let", "i2", ("+", "i", 2), ("-", ("+", "i", 3), "i2")), "i"))
    assert observe(safe, y=11) == 18
    assert (observe(both, i=4), observe(bad, i=4)) == (5, 6)
    for x in range(-100, 101):
        assert observe(safe, y=x) == observe(tree, x=x-2, y=x)
        assert observe(both, i=x) == observe(nested, w=x+3, i=x)
    print("2  两次换名", both, "结果", observe(both, i=4))

    first = ("divP", 9, "x")
    second = ("divQ", 12, "x")
    moved = [("let", "v", first, ("+", second, "v")), ("+", second, first)]
    results = [observe(t, x=x) for x in (0, 3) for t in moved]
    assert results == ["P", "Q", 7, 7]
    rest = ("-", 6, "r")
    exceptions = []
    for d in (("+", ("+", "r", "r"), 1), ("+", "r", 1)):
        original = ("let", "q", ("divH", 4, d), rest)
        exceptions.append([r for r in range(-50, 51)
                           if observe(original, r=r) != observe(rest, r=r)])
    assert exceptions == [[], [-1]]
    print("3  观察结果", results, "样本中删去定义会出错的输入", exceptions)

    start = [("a", ""), ("b", ""), ("c", "ab")]
    a = live(start + [("d", "ca"), ("e", "db"), ("f", "ce"), ("", "f")])
    b = live(start + [("d", "bc"), ("e", "ad"), ("", "e")])
    assert list(map(len, a)) == [1, 2, 3, 3, 2, 1]
    assert b == ["a", "ab", "abc", "ad", "e"]
    r1, r2 = 8, 3
    r3 = r1 - r2
    r2 = r2 + r3
    r1 = r1 + r2
    assert r1 == 16
    print("4  活跃集合", a, b, "返回", r1)

    arg = ("+", ("divA", 18, "n"), "k")
    pasted = ("let", "k", ("-", "n", 1),
              ("+", ("+", ("divB", 12, "n"), arg), "k"))
    fixed = ("let", "p1", arg,
             ("let", "q1", "n",
              ("let", "k1", ("-", "q1", 1),
               ("+", ("+", ("divB", 12, "q1"), "p1"), "k1"))))
    for n, k in product(range(-20, 21), repeat=2):
        assert observe(fixed, n=n, k=k) == call(n, k)
    for n, k, correct, wrong in [(3, 7, 19, 14), (0, 1, "A", "B")]:
        assert call(n, k) == correct and observe(pasted, n=n, k=k) == wrong
        print("30 天", (n, k), "原调用、错误展开", correct, wrong)
