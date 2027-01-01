"""检查 P2 分组和排名小实验。只对自己信任的 Python 作答运行。"""

import argparse
from itertools import combinations, product
from pathlib import Path
import re
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory


def same(actual, expected):
    if type(actual) is not type(expected):
        return False
    if isinstance(expected, (list, tuple)):
        return len(actual) == len(expected) and all(
            same(x, y) for x, y in zip(actual, expected)
        )
    return actual == expected


def check(functions, name, rows, expected, *args, **kwargs):
    function = functions.get(name)
    if not callable(function):
        raise SystemExit(f"请定义 {name}。")
    original = rows.copy()  # 输入行是不可变的元组
    case = f"{name} 输入 {original!r}，附加参数 {args!r} {kwargs!r}"
    try:
        actual = function(rows, *args, **kwargs)
    except ValueError:
        if expected is not ValueError:
            raise SystemExit(f"{case} 不应抛出 ValueError。")
    except Exception as error:
        raise SystemExit(f"{case} 意外抛出 {type(error).__name__}：{error}")
    else:
        if expected is ValueError:
            raise SystemExit(f"{case} 应抛出 ValueError。")
        if not same(actual, expected):
            raise SystemExit(f"{case} 应返回 {expected!r}，实际为 {actual!r}。")
    if not same(rows, original):
        raise SystemExit(f"{case} 修改了原输入。")


def grade(path):
    functions = runpy.run_path(str(path))
    count = 0
    for size in range(5):
        for splits in product(("train", "valid", "test"), repeat=size):
            rows = list(zip("ABBA", "XXXX", splits))
            for key, kwargs in [(0, {}), (1, {"household": True})]:
                expected = next(((i, j) for i, j in combinations(range(size), 2)
                                 if rows[i][key] == rows[j][key]
                                 and rows[i][2] != rows[j][2]), None)
                check(functions, "witness", rows, expected, **kwargs)
                count += 1
    separate = [("A", "X", "train"), ("B", "Y", "test")]
    check(functions, "witness", separate, None, household=True)
    print(f"PASS M05 · {count + 1} 组分组检查")

    for name in ("baseline", "worst"):
        count = 0
        # 顺序有意与编号字典序不同。朴素逆向搜索最后一次出现。
        for size in range(5):
            for values in product((0, 2, 5), repeat=size):
                updates = [(record, 2, actual) for record, actual in zip("ZABZ", values)]
                ids = list(dict.fromkeys(row[0] for row in updates))
                for kwargs in ({}, {"under_only": True}):
                    pairs = []
                    for record in ids:
                        delta = next(a - p for r, p, a in reversed(updates) if r == record)
                        if not kwargs or delta > 0:
                            pairs.append((record, abs(delta)))
                    pairs.sort(key=lambda pair: -pair[1])
                    for k in (0, 1, 2, 5):
                        check(functions, name, updates, pairs[:k], k, **kwargs)
                        count += 1
        check(functions, name, [], ValueError, -1)
        check(functions, name, [("B", 0, 8)], ValueError, -2, under_only=True)
        sample = [("Z", 10, 20), ("A", 8, 5), ("Z", 10, 13)]
        check(functions, name, sample, [("Z", 3), ("A", 3)], 2)
        check(functions, name, sample + [("Z", 10, 6)], [], 3, under_only=True)
        print(f"PASS M02 · {name} {count + 4} 组排名检查")
    print("请另交最小性证明、复杂度与自拟测试。")


def run(path, capture=False):
    try:
        return subprocess.run(
            [sys.executable, "-I", "-X", "utf8", "-B", __file__, "--worker", str(path)],
            stdin=subprocess.DEVNULL, capture_output=capture, encoding="utf-8", timeout=8,
        )
    except subprocess.TimeoutExpired:
        raise SystemExit("检查超时，请检查循环和终止条件。")


def self_test():
    answer = Path(__file__).resolve().parents[1] / "answers" / "P2-keys.md"
    blocks = re.findall(r"^```python\n(.*?)^```", answer.read_text(encoding="utf-8"), re.S | re.M)
    if len(blocks) != 1:
        raise SystemExit("答案页应恰含一个 Python 代码块。")
    source = blocks[0]
    errors = [
        ("witness", "if household else reader", "if False else reader"),
        ("witness", "best = (i, j)", "return i, j"),
        ("baseline", "delta > 0", "delta >= 0"),
        ("worst", "final[record][0] if record in final else i", "i"),
        ("worst", "final[record] = (position, actual - prediction)",
         "final.setdefault(record, (position, actual - prediction))"),
    ]
    with TemporaryDirectory() as folder:
        path = Path(folder) / "keys.py"
        path.write_text(source, encoding="utf-8")
        result = run(path, capture=True)
        if result.returncode or "PASS M02 · worst" not in result.stdout:
            raise SystemExit(f"参考实现检查失败。{result.stdout}{result.stderr}")
        print(result.stdout, end="")
        for name, before, after in errors:
            path.write_text(source.replace(before, after, 1), encoding="utf-8")
            result = run(path, capture=True)
            if result.returncode == 0 or f"{name} 输入" not in result.stderr:
                raise SystemExit(f"{name} 未按预期识别错例 {after}。{result.stderr}")
    print(f"PASS P2-keys 参考实现通过并识别 {len(errors)} 个错例。")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("practice", nargs="?", type=Path, help="例如 keys.py")
    group.add_argument("--self-test", action="store_true", help="核对答案与错误版本")
    parser.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.self_test:
        self_test()
    elif not args.practice.is_file():
        parser.error(f"找不到 {args.practice}。")
    elif args.worker:
        try:
            grade(args.practice)
        except SystemExit as error:
            if error.code in (None, 0):
                raise SystemExit("作答提前退出，请直接返回函数结果。")
            raise
    else:
        return run(args.practice).returncode


if __name__ == "__main__":
    sys.exit(main())
