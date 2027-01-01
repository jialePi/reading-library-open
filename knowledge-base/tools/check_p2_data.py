"""检查 P2 数据练习。只运行可信的本机 Python 文件。"""

import argparse
from contextlib import closing
from pathlib import Path
import re
import runpy
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory

HEADER = "session_id\treader_id\tsplit\tpages\tminutes\n"
PATCH = "session_id\told_minutes\tnew_minutes\n"
RAW = HEADER + ("S04\tR03\ttest\t4\t12\nS02\tR01\ttrain\t2\t0\n"
                "S03\tR02\tvalid\t1\tNA\nS01\tR01\ttrain\t3\t9")
ROWS = [("S04", "R03", "test", 4, 12), ("S02", "R01", "train", 2, 0),
        ("S03", "R02", "valid", 1, None), ("S01", "R01", "train", 3, 9)]


def require(condition, message):
    if not condition:
        raise SystemExit(message)


def rejects(label, func, *args):
    try:
        func(*args)
    except ValueError:
        return
    raise SystemExit(f"{label} 应抛出 ValueError。")


def same_rows(actual, expected, label):
    require(actual == expected and all(type(row[3]) is int and
            (row[4] is None or type(row[4]) is int) for row in actual),
            f"{label} 预期 {expected!r}，实际 {actual!r}。")


def test_clean(clean):
    same_rows(clean(RAW), ROWS, "clean")
    same_rows(clean((RAW + "\n").replace("\n", "\r\n")), ROWS, "clean CRLF")
    same_rows(clean(HEADER + "S07\tR12\tvalid\t1000\t1440"),
              [("S07", "R12", "valid", 1000, 1440)], "clean 上界")
    for bad in (HEADER, RAW.replace("pages", "minutes"), RAW + "\n\n"):
        rejects(f"clean {bad!r}", clean, bad)
    for tail in ("S01\tR01\ttrain\t1\t2", "S05\tR01\ttest\t2\t8",
                 "X05\tR04\ttrain\t1\t2", "S05\tR4\ttrain\t1\t2",
                 "S05\tR04\tother\t1\t2", "S05\tR04\ttrain\t1"):
        rejects(f"clean 坏尾行 {tail!r}", clean, RAW + "\n" + tail)
    for value in ("0\t1", "1001\t1", "1\t1441", "01\t3", "3\t00", "1\t",
                  "1\t1_0", "1\t 0", "NA\t1", "1\t+1", "１\t1", "1\t-1"):
        rejects(f"clean 页数与分钟 {value!r}", clean, HEADER + "S07\tR12\ttrain\t" + value)
    print("PASS M26 清洗、分组和输入边界")


def test_versions(init, snapshot, revise, file):
    def verify(db, history):
        require(not db.in_transaction, "事务尚未结束。")
        for gen, expected in enumerate(history, 1):
            same_rows(snapshot(db, gen), expected, f"snapshot 第 {gen} 代")
        rejects("snapshot 未发布代次", snapshot, db, len(history) + 1)

    history = [ROWS]
    with closing(sqlite3.connect(file)) as db:
        init(db, ROWS.copy())
        verify(db, history)
    with closing(sqlite3.connect(file)) as db:
        verify(db, history)
        first = "S01\t9\t6\n"
        for patch in (PATCH, "bad header\n" + first, PATCH + first + "S04\t11\t15",
                      PATCH + first + "S01\t6\t8", PATCH + first + "S99\t1\t2",
                      PATCH + first + "S03\tNA\t1", PATCH + first + "S04\t12\t12",
                      PATCH + "S04\t12\tNA", PATCH + "S02\t0\t01",
                      PATCH + "S02\t0\t1441", PATCH + first + "S04\t12"):
            rejects(f"revise {patch!r}", revise, db, patch)
            verify(db, history)
        valid = PATCH + first + "S04\t12\t15\n"
        require(revise(db, valid) == 2, "revise 首次成功应发布第 2 代。")
        history.append([(*ROWS[0][:4], 15), ROWS[1], ROWS[2], (*ROWS[3][:4], 6)])
        verify(db, history)
        rejects("revise 旧补丁重放", revise, db, valid)
        verify(db, history)
        require(revise(db, PATCH + "S02\t0\t1440") == 3, "revise 应发布第 3 代。")
        history.append([history[1][0], (*ROWS[1][:4], 1440), *history[1][2:]])
        verify(db, history)
    with closing(sqlite3.connect(file)) as db:
        verify(db, history)
    print("PASS M16 整批回滚、重放拒绝和三代复算")


def grade(path):
    try:
        work = runpy.run_path(str(path))
        for name in ("clean", "init", "snapshot", "revise"):
            require(callable(work.get(name)), f"缺少 {name} 函数。")
        test_clean(work["clean"])
        with TemporaryDirectory() as folder:
            test_versions(work["init"], work["snapshot"], work["revise"],
                          Path(folder) / "reports.db")
    except SystemExit as error:
        if error.code in (None, 0):
            raise SystemExit("练习提前退出，请用 return 返回结果。")
        raise


def run(path, capture=False):
    try:
        return subprocess.run([sys.executable, "-I", "-X", "utf8", "-B", __file__, "--worker", str(path)],
                              capture_output=capture, encoding="utf-8", stdin=subprocess.DEVNULL, timeout=8)
    except subprocess.TimeoutExpired:
        raise SystemExit("检查超时，请检查循环或数据库锁。")


def self_test():
    answer = Path(__file__).resolve().parents[1] / "answers" / "P2-data.md"
    source, = re.findall(r"^```python\n(.*?)^```", answer.read_text(encoding="utf-8"), re.M | re.S)
    with TemporaryDirectory() as folder:
        path = Path(folder) / "data.py"
        path.write_text(source, encoding="utf-8")
        ok = run(path, True)
        require(ok.returncode == 0 and "PASS M16" in ok.stdout, ok.stdout + ok.stderr)
        print(ok.stdout, end="")
        errors = [
            ('None if minutes == "NA"', '0 if minutes == "NA"', "clean"),
            ("if sid in seen:", "if False:", "clean"),
            ("if groups.setdefault(rid, split) != split:", "if False:", "clean"),
            ("if changed.rowcount != 1:", "db.commit()\n            if changed.rowcount != 1:", "snapshot"),
            ("if changed.rowcount != 1:", "if False:", "revise"),
        ]
        for old, new, clue in errors:
            require(old in source, f"需要更新错例：{old}")
            path.write_text(source.replace(old, new), encoding="utf-8")
            bad = run(path, True)
            require(bad.returncode and clue in bad.stderr, f"未按预期识别 {old}：{bad.stderr}")
        print(f"PASS 识别 {len(errors)} 个故意错误版本")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    args = parser.add_mutually_exclusive_group(required=True)
    args.add_argument("practice", nargs="?", type=Path, help="例如 data.py")
    args.add_argument("--self-test", action="store_true", help="检查参考实现和错误版本")
    parser.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    options = parser.parse_args()
    if options.self_test:
        self_test()
    elif not options.practice.is_file():
        parser.error(f"找不到 {options.practice}")
    elif options.worker:
        grade(options.practice)
    else:
        return run(options.practice).returncode


if __name__ == "__main__":
    sys.exit(main())
