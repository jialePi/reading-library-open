"""字幕报告的纸上数据。只演示小表，用精确分数比较两种方差算法。"""

import csv
import io
from collections import Counter
from fractions import Fraction
from itertools import combinations_with_replacement
from statistics import median, pvariance


def expect_failure(call, error):
    try:
        call()
    except error:
        return
    raise AssertionError("坏输入没有按约定报错")


def parse(raw, expected=("id", "note", "lag")):
    """保留物理行号。这里校验表头和列数，数字转换放在使用处。"""
    reader = csv.reader(io.StringIO(raw, newline=""), strict=True)
    if next(reader, None) != list(expected):
        raise ValueError("表头不符")
    rows = []
    for row in reader:
        if len(row) != len(expected):
            raise ValueError(f"检查物理行 {reader.line_num} 附近")
        rows.append((reader.line_num, dict(zip(expected, row, strict=True))))
    return rows


def join(readings, tags, *, left):
    """按频道展开所有匹配。字幕元组的字段是编号、频道、偏差。"""
    for key, channel, lag in readings:
        matches = [tag for name, tag in tags if name == channel]
        if left and not matches:
            matches = [None]
        for tag in matches:
            yield key, channel, lag, tag


def correction(table, t):
    """table 是同一个频道的规则。先筛时间，再检查最新版是否唯一。"""
    valid = [z for z in table if z[0] <= t < z[1] and z[2] <= t]
    if not valid:
        raise ValueError("没有可用规则")
    latest = max(z[2] for z in valid)
    winners = [z[3] for z in valid if z[2] == latest]
    if len(winners) != 1:
        raise ValueError("最新发布并列")
    return winners[0]


def summary(values):
    if not values:
        return 0, None, None
    n = len(values)
    mean = Fraction(sum(values), n)
    return n, mean, sum((x - mean) ** 2 for x in values)


def merge(a, b):
    n1, m1, s1 = a
    n2, m2, s2 = b
    if not n1:
        return b
    if not n2:
        return a
    n = n1 + n2
    mean = Fraction(n1 * m1 + n2 * m2, n)
    total = s1 + s2 + n1 * (m1 - mean) ** 2 + n2 * (m2 - mean) ** 2
    return n, mean, total


def histogram_median(counts):
    """各格只含非负计数，键的范围是整数 -10 到 10。"""
    n = counts.total()
    if n == 0:
        return None

    def at(rank):
        seen = 0
        for value in range(-10, 11):
            seen += counts[value]
            if seen >= rank:
                return value
        raise ValueError("计数格超出范围")

    return Fraction(at((n + 1) // 2) + at((n + 2) // 2), 2)


def check_csv():
    raw = 'id,note,lag\na,"钟,声",4\nb,"第""二""\n行",0\nc,尾声,-1\n'
    rows = parse(raw)
    end_line, record = rows[1]
    assert record["note"] == '第"二"\n行'
    assert (len(rows), end_line, len(record["note"])) == (3, 4, 6)
    print("1A", rows)

    original = 'id,note,lag\nu,"甲\n乙",1\n'
    duplicate = "id,lag,lag\nv,2,9\n"
    assert list(csv.DictReader(original.splitlines()))[0]["note"] == "甲乙"
    assert list(csv.DictReader(duplicate.splitlines())) == [{"id": "v", "lag": "9"}]
    assert parse(original)[0][1]["note"] == "甲\n乙"
    expect_failure(lambda: parse(duplicate), ValueError)
    expect_failure(lambda: parse(original + "w,2\n"), ValueError)
    expect_failure(lambda: parse(original + 'w,"未闭合,2\n'), csv.Error)


def check_join():
    events = [("a", "P", 4), ("b", "P", -2), ("c", "Q", 7), ("d", "R", 1)]
    tags = list(zip("PPPQSS", range(6), strict=True))
    for left, expected in [(False, (7, 13)), (True, (8, 14))]:
        rows = list(join(events, tags, left=left))
        result = len(rows), sum(row[2] for row in rows)
        assert result == expected
        print("2A", "左连接" if left else "内连接", *result)

    # 穷举四个标签归属的频道，忽略标签名称和文件顺序。
    readings = [(ch.lower(), ch, i) for i, ch in enumerate("ABCD", 1)]
    possible = []
    for names in combinations_with_replacement("ABCD", 4):
        if max(Counter(names).values()) > 2 or len(set(names)) == 4:
            continue
        tags = list(zip(names, range(4), strict=True))
        rows = list(join(readings, tags, left=False))
        if len(rows) == 4 and sum(row[2] for row in rows) == 10:
            possible.append("".join(row[0] for row in rows))
    assert possible == ["aadd", "bbcc"]
    print("2B 骗过行数和总和的两类编号", possible)


def check_rules():
    table = [(0, 4, 0, 2), (4, 9, 3, 3), (4, 9, 8, 5), (9, 12, 9, -1)]
    values = [10 - correction(table, t) for t in (3, 4, 7, 8, 9)]
    print("3A", values)
    assert values == [8, 7, 7, 5, 11]

    table = [(0, 6, 0, 1), (0, 6, 3, 2), (6, 9, 3, -1)]
    once = iter(table)
    assert correction(once, 2) == 1
    expect_failure(lambda: correction(once, 3), ValueError)
    assert [correction(table, t) for t in (2, 3)] == [1, 2]
    expect_failure(lambda: correction(table, 9), ValueError)
    table.append((0, 6, 3, 9))
    for order in (table, table[::-1]):
        assert correction(order, 2) == 1
        expect_failure(lambda: correction(order, 3), ValueError)


def check_summaries():
    n, mean, total = merge((3, 4, 8), (1, 8, 0))
    assert (mean, total, total / n) == (5, 20, 5)
    assert total / n == pvariance([2, 4, 6, 8])
    print("4A", mean, total, total / n)
    assert summary([0, 3, 3]) == summary([1, 1, 4]) == (3, 2, 6)
    assert median([0, 3, 3]) != median([1, 1, 4])
    assert histogram_median(Counter()) is None
    for length in range(1, 6):
        for values in combinations_with_replacement((-10, -1, 0, 3, 10), length):
            for index in range(length + 1):
                a, b = values[:index], values[index:]
                merged = merge(summary(a), summary(b))
                assert merged == summary(values)
                assert merged[2] / merged[0] == pvariance(map(Fraction, values))
                assert histogram_median(Counter(a) + Counter(b)) == median(values)


def check_retest():
    raw = (
        'id,channel,t,note,lag\np,A,1,"序,曲",3\nq,B,4,"慢\n放",2\n'
        'r,A,4,重唱,11\ns,B,5,尾声,6\n'
    )
    tables = {"A": [(0, 8, 0, 2), (0, 8, 4, 4)], "B": [(0, 5, 0, -1), (5, 8, 2, 1)]}
    rows = parse(raw, ("id", "channel", "t", "note", "lag"))
    assert rows[1][0] == 4 and rows[1][1]["note"] == "慢\n放"
    corrected = []
    for _, record in rows:
        channel, t = record["channel"], int(record["t"])
        lag = int(record["lag"]) - correction(tables[channel], t)
        corrected.append((record["id"], channel, lag))
    values = [r[2] for r in corrected]
    assert values == [1, 3, 7, 5]
    n, mean, total = merge(summary(values[:2]), summary(values[2:]))
    assert (n, mean, total) == (4, 4, 20)
    assert total / n == pvariance(values) == 5
    tags = [("A", "音乐"), ("A", "现场")]
    expanded = list(join(corrected, tags, left=False))
    wrong = [row[2] for row in expanded]
    assert len(wrong) == n and summary(wrong)[1] == mean
    assert pvariance(wrong) == 9
    assert Counter(row[0] for row in expanded) != Counter(row[0] for row in corrected)
    print("复测 连接前后", values, wrong, "总体方差", pvariance(values), pvariance(wrong))


if __name__ == "__main__":
    check_csv()
    check_join()
    check_rules()
    check_summaries()
    check_retest()
