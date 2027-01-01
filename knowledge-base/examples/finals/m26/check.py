"""核对 M26。可选参数为自己信任的单文件实现，检查时会执行它。"""

import argparse
import json
from pathlib import Path
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
HEADER = b"reader\tday\tdone\n"
SAMPLE = (HERE / "activity.tsv").read_bytes().replace(b"\r\n", b"\n")
EMPTY = [None] * 3
EXPECTED = {
    "rows": [
        {"reader": "01", "seen": 3, "known": 3, "total": 18, "mean": 6},
        {"reader": "02", "seen": 1, "known": 0, "total": 0, "mean": None},
        {"reader": "1", "seen": 3, "known": 2, "total": 16, "mean": 8},
    ],
    "overall": {"seen": 7, "known": 5, "total": 34, "mean": 6.8},
    "passed": [
        [[0, 1, 0], EMPTY, [1, None, 1]],
        [[0, 1, 1], EMPTY, [0, None, 1]],
    ],
}


def valid_cases():
    yield "原表", SAMPLE, EXPECTED
    lines = SAMPLE.splitlines()
    yield "倒序、CRLF、无末行换行", b"\r\n".join([lines[0], *lines[:0:-1]]), EXPECTED
    yield "全缺失与缺失重发", HEADER + b"002\t3\t?\n002\t3\t?", {
        "rows": [{"reader": "002", "seen": 1, "known": 0, "total": 0, "mean": None}],
        "overall": {"seen": 1, "known": 0, "total": 0, "mean": None},
        "passed": [[EMPTY], [EMPTY]],
    }
    yield "零值、边界、恰好达标", HEADER + b"0\t3\t0\n0\t1\t5\n0\t2\t99\n", {
        "rows": [{"reader": "0", "seen": 3, "known": 3, "total": 104, "mean": 104/3}],
        "overall": {"seen": 3, "known": 3, "total": 104, "mean": 104/3},
        "passed": [[[1, 1, 0]], [[1, 1, 0]]],
    }


def invalid_cases():
    yield "空表", b""
    yield "仅表头", HEADER
    yield "表头不符", SAMPLE.replace(b"reader", b"id")
    yield "孤立回车", SAMPLE.replace(b"\n", b"\r", 1)
    for why, tail in [
        ("数值冲突", b"01\t2\t0"), ("缺失与数值冲突", b"1\t2\t0"),
        ("缺列", b"01\t2"), ("空行", b""), ("错误编码", b"\xff"),
        ("越界", b"7\t1\t100"), ("负数", b"7\t1\t-1"),
        ("多余空格", b"7\t1\t2 "), ("前导零", b"7\t1\t01"),
        ("无效日期", b"7\t4\t1"), ("全角编号", "７\t1\t2".encode()),
    ]:
        yield why, SAMPLE + tail + b"\n"


def matches(got, want, field=None):
    if field == "mean" and want is not None:
        return type(got) in (float, int) and got == want
    # Python 中 True == 1，须另外检查计数字段、达标标记和布尔值的类型。
    if type(got) is not type(want):
        return False
    if isinstance(want, dict):
        return got.keys() == want.keys() and all(
            matches(got[key], value, key) for key, value in want.items()
        )
    if isinstance(want, list):
        return len(got) == len(want) and all(matches(x, y) for x, y in zip(got, want))
    return got == want


def check(solution):
    publish = runpy.run_path(str(solution)).get("publish")
    if not callable(publish):
        raise SystemExit("缺少 publish(src, dst)")
    count = 0
    with TemporaryDirectory() as folder:
        base = Path(folder)
        src, dst = base / "activity.tsv", base / "result.json"
        for name, raw, want in valid_cases():
            src.write_bytes(raw)
            if count:
                dst.write_bytes(b"old")
            publish(src, dst)
            got = json.loads(dst.read_bytes().decode("utf-8"))
            if not matches(got, want) or src.read_bytes() != raw:
                raise SystemExit(f"{name} 失败，预期 {want!r}，实际 {got!r}，请检查原始输入。")
            count += 1
        for name, raw in invalid_cases():
            src.write_bytes(raw)
            for old in [b"old\n", None]:
                if old is None:
                    dst.unlink(missing_ok=True)
                else:
                    dst.write_bytes(old)
                try:
                    publish(src, dst)
                except ValueError:
                    pass
                else:
                    raise SystemExit(f"{name} 应抛出 ValueError")
                if src.read_bytes() != raw or (dst.read_bytes() if dst.exists() else None) != old:
                    raise SystemExit(f"{name} 导致输入或输出被改动")
                count += 1
    print(f"PASS M26 共 {count} 次检查。另核对手算、替换过程与改题。")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("solution", type=Path, nargs="?", default=HERE / "report.py")
    parser.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.worker:
        check(args.solution)
    else:
        # 临时工作目录、独立解释器及超时都不能把不可信代码变成可信代码。
        # -I ignores the parent's UTF-8 environment when output is redirected.
        cmd = [sys.executable, "-I", "-B", "-X", "utf8", str(Path(__file__).resolve()),
               "--worker", str(args.solution.resolve())]
        with TemporaryDirectory() as tmp:
            try:
                status = subprocess.run(cmd, cwd=tmp, stdin=subprocess.DEVNULL, timeout=10)
            except subprocess.TimeoutExpired:
                raise SystemExit("检查超时，请查看是否有等待输入或无法退出的循环")
            raise SystemExit(status.returncode)
