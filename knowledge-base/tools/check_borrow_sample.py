"""Recalculate the two Markdown tables without external files or packages."""
from fractions import Fraction
from pathlib import Path
import re

from project_checks import need

KB = Path(__file__).resolve().parents[1]


def read_rows(text):
    records = {}
    for key, period, history, label in re.findall(r"^\|([a-z])\|([AB])\|(\d+|\?)\|([01?])\|$", text, re.M):
        need(key not in records, f"借阅号重复 {key}")
        records[key] = (period, None if history == "?" else int(history), None if label == "?" else int(label))
    need("".join(sorted(records)) == "abcdefghijkl", "应有 a 至 l 共十二笔借阅")
    return records


def train(records):
    rows = [(key, x, y) for key, (period, x, y) in records.items() if period == "A"]
    need(len(rows) == 6 and all(x is not None and y is not None for _, x, y in rows), "第一期缺字段")
    errors = {t: sorted(k for k, x, y in rows if int(x >= t) != y) for t in range(1, 4)}
    best = min(errors, key=lambda t: (len(errors[t]), t))
    return best, errors


def score(records, threshold):
    test = {k: (x, y) for k, (period, x, y) in records.items() if period == "B"}
    predicted = {k: int(x >= threshold) for k, (x, _) in test.items() if x is not None}
    known = {k: test[k][1] for k in predicted if test[k][1] is not None}
    errors = sorted(k for k in known if predicted[k] != known[k])
    n, wrong = len(predicted), len(errors)
    return (Fraction(n, len(test)), errors, Fraction(wrong, len(known)),
            Fraction(wrong, n), Fraction(wrong + n - len(known), n))


def main():
    text = (KB / "知识体系补全" / "十二次借阅.md").read_text(encoding="utf-8")
    answers = (KB / "answers" / "十二次借阅.md").read_text(encoding="utf-8")
    original = read_rows(text)
    threshold, errors = train(original)
    need((threshold, errors) == (2, {1: ["b", "f"], 2: ["e"], 3: ["c", "e"]}), "第一期选择错误")
    for key, new, wrong in [(None, None, "hj"), ("j", 1, "h"), ("i", 0, "hij")]:
        data = original.copy()
        if key:
            period, x, y = data[key]
            need(period == "B" and new != y, "更正对象或修订值有误")
            data[key] = period, x, new
        coverage, ids, rate, lo, hi = score(data, threshold)
        n = len(wrong)
        need(coverage == Fraction(5, 6) and ids == list(wrong) and
             rate == Fraction(n, 4) and (lo, hi) == (Fraction(n, 5), Fraction(n+1, 5)), "分母或错误行不一致")
        need(f"|5/6|{'、'.join(ids)}|{n}/4|{n}/5 至 {n+1}/5|" in answers, "参考解与重算结果不一致")
        need(train(data)[0] == threshold, "第二期不应参与选择阈值")
    print("PASS 十二次借阅，核对阈值、缺失、三个版本的错误行与分母")


if __name__ == "__main__":
    main()
