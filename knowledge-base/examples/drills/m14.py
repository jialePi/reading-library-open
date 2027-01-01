"""纸笔模型。输入限于题面中的 ASCII、短选项和模拟状态。
不启动子进程，不替代实际 Bash 的解析、等待与调度实验。
"""
from itertools import permutations, product


def expand(value):
    # None 代表未设置，"" 代表设置为空。
    return (
        "X" if value is None else value,
        value or "X",
        "" if value is None else "Y",
        "Y" if value else "",
    )


def label(arg, env):
    if arg is not None:
        return arg
    return env if env is not None else "Local"


def parse(argv, start=0):
    """仅模拟题中的 -v、-k 和 --。下标从 0 起。"""
    verbose, key = 0, "all"
    i = start
    while i < len(argv):
        word = argv[i]
        if word == "--":
            i += 1
            break
        if not word.startswith("-") or word == "-":
            break
        i += 1
        for pos in range(1, len(word)):
            opt = word[pos]
            if opt == "v":
                verbose = 1
            elif opt == "k":
                if pos + 1 < len(word):
                    key = word[pos + 1:]
                elif i < len(argv):
                    key = argv[i]
                    i += 1
                else:
                    return 2, "missing -k"
                break
            else:
                return 2, "unknown -" + opt
    return 0, (verbose, key, len(argv[i:]))


def report(code):
    if code == 0:
        return "yes\n", 0
    if code == 1:
        return "no\n", 0
    return "", code


def first_error(codes):
    return next((status for status in codes if status), 0)


def aggregate(finished):
    """按店号收回，返回标准输出和退出码。"""
    jobs = dict(finished)
    found = 0
    failure = 0
    for shop in sorted(jobs):
        code = jobs[shop]
        if code == 0:
            found += 1
        elif code > 1 and failure == 0:
            failure = code
    return ("", failure) if failure else (f"{found}\n", 0)


def main():
    lengths = tuple(map(len, expand("")))
    assert lengths == (0, 1, 1, 0)
    for arg, env in product((None, "", "Radio"), repeat=2):
        correct = next(x for x in (arg, env, "Local") if x is not None)
        assert label(arg, env) == correct
    assert ("" or "Radio") != label("", "Radio")
    print("1  四项长度", lengths, "空参数仍为空", repr(label("", "Radio")))

    assert parse(["-v", "-k", "Jazz", "east", "west"]) == (0, (1, "Jazz", 2))
    assert parse(["-vkSolo", "--", "-v"]) == (0, (1, "Solo", 1))
    result = parse(["-k", "--", "-v", "--", "north", "river bank"])
    assert result == (0, (1, "--", 2))
    assert parse(["-k"]) == (2, "missing -k")
    assert parse(["-k", ""]) == (0, (0, "", 0))
    assert parse(["-x"]) == (2, "unknown -x")
    second = ["-v", "east"]
    assert parse(second) == (0, (1, "all", 1))
    assert parse(second, 1) == (0, (0, "all", 1))
    print("2  解析", result[1], "漏读首格", parse(second, 1)[1])

    rows = ["mix", "mix+", "", "-e", "mix"]
    hits = [rows.count(x) for x in ("mix", "-e", "mi.", "")]
    assert hits == [2, 1, 0, 1]
    assert sum("mix" in row for row in rows) == 3
    answers = [report(s) for s in [0, 1, 6]]
    assert answers == [("yes\n", 0), ("no\n", 0), ("", 6)]
    print("3  命中行数", hits, "三种查询", answers)

    order = dict(zip("丁丙甲乙", [7, 0, 0, 5]))
    by_input = [order[k] for k in "甲乙丙丁"]
    assert first_error(by_input) == 5
    assert first_error(order.values()) == 7
    assert [first_error(pair) for pair in [(9, 0), (0, 3), (4, 2), (0, 0)]] == [9, 3, 4, 0]
    print("4  按输入顺序", by_input, "返回", first_error(by_input))

    shops = [["tea", ""], ["tea", "tea", "-n"], ["-n", "tea"]]
    for arg, expected in [(None, 3), ("", 1), ("-n", 2), ("milk", 0)]:
        key = "tea" if arg is None else arg
        codes = [(i, 0 if key in rows else 1) for i, rows in enumerate(shops, 1)]
        assert aggregate(codes) == (f"{expected}\n", 0)
        print("30 天", repr(arg), codes, aggregate(codes))
    assert aggregate([(3, 6), (1, 1), (2, 4)]) == ("", 4)
    assert aggregate([(1, 0), (2, 2), (3, 1)]) == ("", 2)
    checked = 0
    for codes in product([0, 1, 2, 4, 6], repeat=3):
        errors = [s for s in codes if s > 1]
        want = ("", errors[0]) if errors else (f"{codes.count(0)}\n", 0)
        for order in permutations(list(enumerate(codes, 1))):
            assert aggregate(order) == want
            checked += 1
    print(checked, "组状态与完成排列通过")


if __name__ == "__main__":
    main()
