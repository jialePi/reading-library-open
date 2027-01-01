"""M21 行为回归练习。会执行指定的 Python 文件，只检查自己信任的代码。"""

import argparse
from pathlib import Path
import re
import runpy
from subprocess import DEVNULL, TimeoutExpired, run
import sys
from tempfile import TemporaryDirectory

KEY = r"[A-Z][A-Z0-9]{0,7}"
REQUEST = re.compile(rf"BOOK {KEY} [1-9]|CANCEL {KEY} {KEY}|STATUS {KEY}")
FAULTS = {
    "legacy": "新版查询旧回执时强制要求新增字段",
    "full": "升级后忘记 FULL 回执",
    "inactive": "新版未保存 NOT_ACTIVE 回执",
    "conflict": "同键异参时直接重放旧结果",
    "current": "取消后 STATUS 返回当前预约状态",
    "rebook": "重放已取消的 BOOK 时再次扣座",
    "refund": "同键重放成功的 CANCEL 时多退一次座",
    "rollback": "回滚后旧版查询不到新版写入的回执",
}


def replies(case, fault=None):
    """One sequential, in-memory simulation. Switch the reader and writer, not the data."""
    receipts, active = {}, {}
    left = 3
    v2 = False
    for command, _ in case:
        if command in ("UPGRADE", "ROLLBACK"):
            v2 = command == "UPGRADE"
            if v2 and fault == "full":
                receipts = {k: v for k, v in receipts.items() if v["result"] != "FULL"}
            yield "OK"
            continue

        verb, key, *args = command.split()
        old = receipts.get(key)
        if verb == "STATUS":
            if (not old or (fault == "legacy" and v2 and "batch" not in old)
                    or (fault == "rollback" and not v2 and "batch" in old)):
                yield "ABSENT"
            elif fault == "current" and old["result"] == "BOOKED" and key not in active:
                yield "CANCELLED"
            else:
                yield old["result"]
            continue
        if old:
            if old["command"] != command:
                yield old["result"] if fault == "conflict" else "CONFLICT"
                continue
            if fault == "rebook" and old["result"] == "BOOKED" and key not in active:
                left -= int(args[0])
            if fault == "refund" and old["result"] == "CANCELLED":
                left += int(receipts[args[0]]["command"].split()[-1])
            yield old["result"]
            continue

        if verb == "BOOK":
            quantity = int(args[0])
            result = "FULL"
            if left >= quantity:
                left -= quantity
                active[key] = quantity
                result = "BOOKED"
        elif args[0] in active:
            left += active.pop(args[0])
            result = "CANCELLED"
        else:
            result = "NOT_ACTIVE"
        if not (fault == "inactive" and v2 and result == "NOT_ACTIVE"):
            receipts[key] = {"command": command, "result": result}
            if v2:
                receipts[key]["batch"] = 2
        yield result


def detected(suite, fault):
    for i, case in enumerate(suite, 1):
        for j, ((_, expected), actual) in enumerate(zip(case, replies(case, fault), strict=True), 1):
            if actual != expected:
                print(f"检出「{FAULTS[fault]}」第 {i} 组第 {j} 步，预期 {expected}，实际 {actual}。")
                return True
    return False


def grade(path):
    cases = runpy.run_path(str(path)).get("cases")
    if not callable(cases):
        raise SystemExit("请定义 cases() 返回测试表。")
    suite = cases()
    if not isinstance(suite, list) or not suite:
        raise SystemExit("测试表应为非空列表。")
    for i, case in enumerate(suite, 1):
        if not isinstance(case, list) or not case:
            raise SystemExit(f"第 {i} 组应为非空列表。")
        controls = []
        for j, step in enumerate(case, 1):
            if not isinstance(step, tuple) or len(step) != 2 or not all(type(s) is str for s in step):
                raise SystemExit(f"第 {i} 组第 {j} 步应是两个字符串组成的元组。")
            command, _ = step
            if command in ("UPGRADE", "ROLLBACK"):
                controls.append(command)
            elif not REQUEST.fullmatch(command):
                raise SystemExit(f"第 {i} 组第 {j} 步请求格式错误，检查空格、编号与数量。")
        if controls not in ([], ["UPGRADE", "ROLLBACK"]):
            raise SystemExit(f"第 {i} 组请按顺序升级、回滚各一次，或都不用。")
        for j, ((command, expected), actual) in enumerate(zip(case, replies(case), strict=True), 1):
            if actual != expected:
                raise SystemExit(f"误报。第 {i} 组第 {j} 步 {command} 预期写成 {expected}，正确结果为 {actual}。")

    missed = [label for fault, label in FAULTS.items() if not detected(suite, fault)]
    if missed:
        raise SystemExit("漏检。请增加能区分以下行为的用例。\n" + "\n".join(missed))
    if len(suite) < 3:
        raise SystemExit("请把场景分成至少三组，每组从空账本开始。")
    print(f"PASS M21 正确版本无误报，检出 {len(FAULTS)} 个单独引入的错误。")


def check(path, *, capture=False):
    try:
        return run([sys.executable, "-I", "-X", "utf8", "-B", __file__, "--worker", str(path)],
                   timeout=5, stdin=DEVNULL, encoding="utf-8", capture_output=capture)
    except TimeoutExpired:
        raise SystemExit("自测超时，请检查顶层代码和循环。")


def self_test():
    answer = Path(__file__).resolve().parents[1] / "answers" / "P1-release.md"
    blocks = re.findall(r"^```python\n(.*?)^```", answer.read_text(encoding="utf-8"), re.M | re.S)
    if len(blocks) != 1:
        raise SystemExit("答案页应包含一个独立的 Python 代码块。")
    with TemporaryDirectory() as folder:
        path = Path(folder) / "release.py"
        path.write_text(blocks[0], encoding="utf-8")
        result = check(path, capture=True)
        if result.returncode or "PASS M21" not in result.stdout or result.stdout.count("检出「") != len(FAULTS):
            raise SystemExit(f"参考测试未通过。{result.stdout}{result.stderr}")
        for suite, clue in [
            ([[("BOOK A 3", "BOOKED")]], "漏检"),
            ([[("BOOK A 3", "FULL")]], "误报"),
            ([[("BOOK A 0", "FULL")]], "请求格式错误"),
            ([[("ROLLBACK", "OK")]], "按顺序"),
        ]:
            path.write_text(f"def cases():\n    return {suite!r}\n", encoding="utf-8")
            result = check(path, capture=True)
            if not result.returncode or clue not in result.stderr:
                raise SystemExit(f"自测未拦住{clue}。{result.stdout}{result.stderr}")
    print(f"PASS M21 参考测试检出 {len(FAULTS)} 个错误，另拒绝 4 份不合格测试表。")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("practice", type=Path, nargs="?", help="例如 release.py")
    group.add_argument("--self-test", action="store_true", help="检查参考测试与故意写错的版本")
    parser.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.self_test:
        self_test()
    elif not args.practice.is_file():
        parser.error(f"找不到 {args.practice}，请检查路径。")
    elif args.worker:
        try:
            grade(args.practice)
        except EOFError:
            raise SystemExit("请直接返回测试表，不要使用 input()。")
        except SystemExit as error:
            if error.code in (None, 0):
                raise SystemExit("作答提前退出，请用 return 返回测试表。")
            raise
    else:
        return check(args.practice).returncode


if __name__ == "__main__":
    sys.exit(main())
