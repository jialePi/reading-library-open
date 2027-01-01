"""检查 P1 分帧和重试练习。会执行给定的本地文件，请只检查可信代码。"""

import argparse
from pathlib import Path
import re
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory

ANSWER = Path(__file__).resolve().parents[1] / "answers" / "P1-wire.md"
BOOK = b"BOOK K1 2\n"
CANCEL = b"CANCEL K2 K1\n"
STATUS = b"STATUS K1\n"


def expect(label, action, expected):
    try:
        actual = action()
    except Exception as error:
        if isinstance(expected, type) and isinstance(error, expected):
            return
        raise SystemExit(f"{label} 意外抛出 {type(error).__name__}（{error}）。")
    if type(actual) is not type(expected) or actual != expected:
        raise SystemExit(f"{label} 预期 {expected!r}，得到 {actual!r}。")


def invalid_frames():
    return [
        b"\n", b"BOOK K1 2", b"BOOK K1 2\r\n", b"BOOK  K1 2\n",
        b"BOOK K1 02\n", b"BOOK K1 0\n", b"BOOK K1 10\n", b"BOOK K1 2 \n",
        b"STATUS 1A\n", b"STATUS k1\n", b"STATUS A12345678\n",
        b"STATUS A\xff\n", b"CANCEL K2\n", b"CANCEL K2 K_\n", b"OTHER K1\n",
    ]


def one_block(chunk):
    yield chunk
    raise AssertionError("本次读入就应交付或拒绝，不应继续读取")


def check_frames(frames):
    if not callable(frames):
        raise SystemExit("请定义 frames(chunks)。")
    data = BOOK + STATUS
    examples = [BOOK, STATUS, CANCEL, b"BOOK A 9\n", b"CANCEL A1234567 B1234567\n"]
    tests = [([], []), ([b"".join(examples)], examples),
             ([bytes([x]) for x in data], [BOOK, STATUS])]
    tests.extend(([data[:i], data[i:]], [BOOK, STATUS]) for i in range(1, len(data)))
    for chunks, expected in tests:
        actual = list(frames(iter(chunks)))
        if actual != expected or not all(type(item) is bytes for item in actual):
            raise SystemExit(f"分块 {chunks!r} 应交付 {expected!r}，得到 {actual!r}。")
    stream = iter(frames(one_block(BOOK)))
    expect("完整帧立即交付", lambda: next(stream), BOOK)
    expect("长度超限", lambda: next(iter(frames(one_block(b"A" * 32)))), ValueError)
    for invalid in invalid_frames():
        stream = iter(frames([BOOK + invalid]))
        expect("保留前帧", lambda: next(stream), BOOK)
        expect(f"拒绝 {invalid!r}", lambda: next(stream), ValueError)
    print(f"PASS M15 分块 {len(tests)} 组、即时交付与超限、非法尾部 {len(invalid_frames())} 组")


def check_delivery(deliver):
    if not callable(deliver):
        raise SystemExit("请定义 deliver(send, request, budget)。")
    timeout = TimeoutError
    cases = [
        ("零预算", BOOK, 0, [], "UNKNOWN"),
        ("立即确认", BOOK, 3, ["BOOKED"], "BOOKED"),
        ("满员终态", BOOK, 2, ["FULL"], "FULL"),
        ("同号异参", BOOK, 2, ["CONFLICT"], "CONFLICT"),
        ("取消重试", CANCEL, 3, [timeout, "CANCELLED"], "CANCELLED"),
        ("取消拒绝", CANCEL, 2, ["NOT_ACTIVE"], "NOT_ACTIVE"),
        ("末次成功", BOOK, 3, [timeout, timeout, "BOOKED"], "BOOKED"),
        ("预算耗尽", BOOK, 2, [timeout, timeout], "UNKNOWN"),
        ("其他异常", BOOK, 4, [OSError], OSError),
        ("负预算", BOOK, -1, [], ValueError),
    ]
    for request in [b"", STATUS, BOOK + BOOK, *invalid_frames()]:
        cases.append((f"拒绝写入 {request!r}", request, 1, [], ValueError))
    for label, request, budget, events, result in cases:
        calls = []

        def send(frame):
            calls.append(frame)
            if len(calls) > len(events):
                raise AssertionError("多发送了一次")
            reply = events[len(calls) - 1]
            if isinstance(reply, type):
                raise reply()
            return reply

        expect(label, lambda: deliver(send, request, budget), result)
        if calls != [request] * len(events) or any(type(x) is not bytes for x in calls):
            raise SystemExit(f"{label} 应原样发送 {len(events)} 次，实际为 {calls!r}。")

    for lose_after_commit in (False, True):
        ledger = {}
        calls = []

        def reserve(frame):
            calls.append(frame)
            if len(calls) == 1 and not lose_after_commit:
                raise TimeoutError()
            _, key, qty = frame.split()
            if key in ledger and ledger[key] != int(qty):
                return "CONFLICT"
            ledger[key] = int(qty)
            if len(calls) == 1:
                raise TimeoutError()
            return "BOOKED"

        expect("超时后恢复", lambda: deliver(reserve, BOOK, 2), "BOOKED")
        if calls != [BOOK, BOOK] or ledger != {b"K1": 2}:
            raise SystemExit(f"重放必须使用同一请求并只扣一次，实际 {calls!r}，账本 {ledger!r}。")
    print(f"PASS M20 发送契约 {len(cases)} 组、提交前与提交后超时各 1 组")


def run(path):
    command = [sys.executable, "-I", "-X", "utf8", __file__, "--worker", str(path)]
    try:
        return subprocess.run(command, stdin=subprocess.DEVNULL, capture_output=True,
                              timeout=5, encoding="utf-8")
    except subprocess.TimeoutExpired:
        raise SystemExit("自测超时，请检查分帧循环和重试预算。")


def self_test():
    blocks = re.findall(r"^```python\n(.*?)^```", ANSWER.read_text(encoding="utf-8"),
                        re.MULTILINE | re.DOTALL)
    if len(blocks) != 1:
        raise SystemExit("答案页应包含一个完整的参考实现。")
    with TemporaryDirectory() as folder:
        path = Path(folder) / "wire_ref.py"
        path.write_text(blocks[0], encoding="utf-8")
        result = run(path)
        if result.returncode or "PASS M15" not in result.stdout or "PASS M20" not in result.stdout:
            raise SystemExit(f"参考实现未通过：{result.stderr}")
        print(result.stdout, end="")
        mistakes = [
            ("len(pending) >= 32", "len(pending) > 32", "长度超限"),
            ("if pending:", "if False:", "拒绝 b'BOOK K1 2"),
            ("range(budget)", "range(budget + 1)", "零预算"),
            ("except TimeoutError:", "except OSError:", "其他异常"),
            ("return send(request)", "return send(request if _ == 0 else request.replace(b'K2', b'K9'))",
             "取消重试"),
            ('return "UNKNOWN"', 'return "FULL"', "零预算"),
        ]
        for old, new, label in mistakes:
            path.write_text(blocks[0].replace(old, new), encoding="utf-8")
            result = run(path)
            if not result.returncode or label not in result.stderr:
                raise SystemExit(f"未按预期识别错例 {label}：{result.stderr}")
    print(f"PASS P1 发现 {len(mistakes)} 个故意错误版本。")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path, nargs="?")
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.self_test:
        if args.file is not None:
            parser.error("--self-test 不接受作答文件。")
        return self_test()
    if args.file is None or not args.file.is_file():
        parser.error("请指定作答文件，例如 wire.py。")
    if not args.worker:
        result = run(args.file)
        print(result.stdout, end="")
        if result.returncode:
            raise SystemExit(result.stderr or "检查未完成。")
        return
    try:
        functions = runpy.run_path(str(args.file))
        check_frames(functions.get("frames"))
        check_delivery(functions.get("deliver"))
    except SystemExit as exc:
        if exc.code in (None, 0):
            raise SystemExit("作答文件提前退出，请让函数返回结果。")
        raise
    except EOFError:
        raise SystemExit("请从函数参数读取输入，不在顶层调用 input()。")


if __name__ == "__main__":
    main()
