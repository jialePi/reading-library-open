"""四周改错课的起始程序。每周有一个故意留下的错误。

先复制到仓库根目录并改名为 my_debug.py，保留库内这份原稿。
用 python3 my_debug.py 1 观察第 1 周的错误。把 1 换成其他周次可单独运行。
"""


def extra_minutes(raw):
    extra = 0
    for field in raw.split(","):
        text = field.strip()
        if not (1 <= len(text) <= 9 and text.isascii() and text.isdecimal()):
            raise ValueError("分钟格式不符")
        minutes = int(text)
        if minutes > 20:
            extra += text - 20
    return extra


def test_1(f):
    assert f("0,020,19") == 0


def button_log(buttons):
    counts = [0, 0]
    history = []
    for button in buttons:
        counts[button] += 1
        history.append(counts)
    return history


def test_2(f):
    assert f([1]) == [[0, 1]]


def longest_rise(readings):
    if not readings:
        return 0
    tail = 1
    best = 1
    for i in range(1, len(readings)):
        if readings[i] > readings[i - 1]:
            tail = best + 1
        else:
            tail = 1
        best = max(best, tail)
    return best


def test_3(f):
    assert f([2, 3, 4, 1]) == 3


def min_pages(books, days):
    if not books or days < len(books):
        raise ValueError("请核对书目和天数")
    lo, hi = 1, max(books)
    while lo < hi:
        mid = (lo + hi) // 2
        needed = 0
        for pages in books:
            needed += (pages + mid - 1) // mid
        if needed < days:
            hi = mid
        else:
            lo = mid + 1
    return lo


def test_4(f):
    assert f([7, 4], 4) == 4


if __name__ == "__main__":
    import sys

    # 直接运行时只演示选中的一周。判题器会另行调用上面的函数和测试。
    week = sys.argv[1] if len(sys.argv) == 2 else ""
    if week == "1":
        print(extra_minutes("15,022,25"))
    elif week == "2":
        print(button_log([1, 0, 1]))
    elif week == "3":
        print(longest_rise([2, 4, 6, 0, 0, 3, 1]))
    elif week == "4":
        print(min_pages([8, 3], 4))
    elif week in ("test1", "test2", "test3", "test4"):
        tests = {
            "test1": (test_1, extra_minutes),
            "test2": (test_2, button_log),
            "test3": (test_3, longest_rise),
            "test4": (test_4, min_pages),
        }
        check, function = tests[week]
        check(function)
        print("本周的自写测试已跑完。它能识别旧错误吗？")
    else:
        print("四周改错课。保留原稿，复制到根目录后运行 python3 my_debug.py 1。")
        print("最后一项填 1、2、3 或 4。第 1 周最初会故意报错。")
