"""Reproduce the M30 synthetic catalog report. No files or services required."""
import csv
import hashlib
import io
import sys
from collections import Counter, defaultdict
from fractions import Fraction


RAW = """source,id,rev,reader,ui,scope,seconds
A1,a01,1,p1,old,study,20
A1,a02,1,p1,old,study,30
A1,a03,1,p2,old,study,44
A1,a04,1,p3,old,study,TO
A1,a05,1,p4,old,study,55
A1,a06,1,p4,old,study,NA
A1,a07,1,p5,new,study,18
A1,d01,1,p0,new,demo,5
B1,a02,1,p1,old,study,30
B1,a05,2,p4,old,study,25
B1,a07,1,p5,new,study,18
B1,a08,1,p6,new,study,27
B1,a09,1,p6,new,study,30
B1,a10,1,p7,new,study,TO
B1,a11,1,p8,new,study,NA
B1,a12,1,p8,new,study,NA
B1,d02,1,p0,old,demo,8
"""


def clean(text):
    records = list(csv.DictReader(io.StringIO(text)))
    print("导出行数", len(records), dict(Counter(row["source"] for row in records)))
    versions = {}
    dropped = defaultdict(list)
    for row in records:
        key = (row["id"], int(row["rev"]))
        content = (row["reader"], row["ui"], row["scope"], row["seconds"])
        if key in versions:
            if versions[key] != content:
                raise ValueError(f"Inconsistent copies of {key}")
            dropped["重复副本"].append(key)
        else:
            versions[key] = content

    latest = {}
    for attempt, rev in versions:
        latest[attempt] = max(latest.get(attempt, rev), rev)
    kept = []
    for (attempt, rev), (reader, ui, scope, seconds) in versions.items():
        if rev != latest[attempt]:
            dropped["旧修订"].append((attempt, rev))
        elif scope != "study":
            dropped["演示"].append(attempt)
        else:
            kept.append((attempt, reader, ui, seconds))
    print(dict(dropped), "纳入尝试", len(kept))
    return sorted(kept)


def summarize(rows, ui, limit):
    group = [(attempt, seconds) for attempt, _, screen, seconds in rows if screen == ui]
    missing = [a for a, t in group if t == "NA"]
    met = [a for a, t in group if t not in ("NA", "TO") and int(t) <= limit]
    total, hits = len(group), len(met)
    known = total - len(missing)
    rate = Fraction(hits, known) if known else None
    lower = Fraction(hits, total)
    upper = Fraction(hits + len(missing), total)
    print(ui, limit, "秒，达标", met, "缺失", missing, "记录已知时",
          f"{hits}/{known}", "全部尝试下上界", f"{hits}/{total}", f"{hits + len(missing)}/{total}")
    return rate, lower, upper


def main():
    print("Python", sys.version.split()[0], "SHA-256", hashlib.sha256(RAW.encode()).hexdigest())
    rows = clean(RAW)
    assert len(rows) == 12 and ("a05", "p4", "old", "25") in rows
    old = summarize(rows, "old", 30)
    new = summarize(rows, "new", 30)
    assert old == (Fraction(3, 5), Fraction(3, 6), Fraction(4, 6))
    assert new == (Fraction(3, 4), Fraction(3, 6), Fraction(5, 6))
    print("已知结果的尝试，30 秒内达标率。每格 5 个百分点")
    for name, rate in [("旧版", old[0]), ("新版", new[0])]:
        blocks = rate * 20
        assert blocks.denominator == 1
        print(name, "█" * int(blocks) + "·" * (20 - int(blocks)), f"{float(rate):.0%}")
    print("新版减旧版，百分点", float(100 * (new[0] - old[0])))
    print("全部尝试的差值范围，百分点", float(100 * (new[1] - old[2])),
          float(100 * (new[2] - old[1])))
    old25, new25 = summarize(rows, "old", 25), summarize(rows, "new", 25)
    assert old25[0] == Fraction(2, 5) and new25[0] == Fraction(1, 4)
    print("25 秒，新版减旧版，百分点", float(100 * (new25[0] - old25[0])))
    # Check that file order cannot decide which revision wins.
    lines = RAW.splitlines()
    assert clean("\n".join([lines[0], *reversed(lines[1:])])) == rows
    try:
        clean(RAW.replace("B1,a07,1,p5,new,study,18", "B1,a07,1,p5,new,study,19"))
    except ValueError as error:
        print("同版本冲突已拦截", error)
    else:
        raise AssertionError("Conflicting copies were accepted")


if __name__ == "__main__":
    main()
