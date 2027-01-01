"""用边界输入和典型错解复核启蒙 01–09。只在可信仓库运行，不读取学习记录。"""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import re


ANSWERS = Path(__file__).resolve().parents[1] / "answers" / "启蒙.md"


def answer(unit):
    text = ANSWERS.read_text(encoding="utf-8")
    section = text.split(f'<a id="u{unit}"></a>', 1)[1].split('<a id="', 1)[0]
    code, = re.findall(r"^```python\n(.*?)^```$", section, re.M | re.S)
    return code


def run(code):
    output = StringIO()
    with redirect_stdout(output):
        exec(code, {})
    return output.getvalue().strip()


def basics():
    # 单独检查每道题的错解，避免另一题的断言掩盖漏检。
    for unit, old, new, expected, right, wrong in [
        ("01", '"绿"', '""', '红\n\n黄', 'print("")', ''),
        ("02", '"007"', '"000"', '000 0', 'print(room,', 'print(int(room),'),
        ("03", '"12"', '"00"', '0800 8', 'a + b', 'int(a) + int(b)'),
        ("04", 't = 0', 't = 0', '冰点', 't < 0', 't <= 0'),
        ("05", '[2, 0, 4]', '[0, 0]', '1 0\n2 0', 'n + 1', 'n + (x > 0)'),
        ("06", 'A//C/', '//', "['', '', '']", '.split', '.rstrip("/").split'),
        ("07", '["语文", 2]', '["语文", 0]', "{'数学': 0, '语文': 3} True False",
         's.get(key, 0) + ', ''),
    ]:
        code = answer(unit).replace(old, new)
        assert run(code) == expected, unit
        assert run(code.replace(right, wrong)) != expected, unit
    for t, expected in [(-1, '冰点下'), (1, '冰点上')]:
        assert run(answer("04").replace('t = 0', f't = {t}')) == expected
    print("01–07 七组边界和七个错解通过，另核对冰点两侧。")


def fees():
    code = answer("08")
    call = "print(fee(4) + 1, x)"
    wrong = [
        code.replace(call, "print(x, fee(4) + 1)"),
        code.replace(call, "print(x, x)"),
        code.replace(call, "x = fee(4) + 1\nprint(x, x)"),
        code.replace("return x * 2", "return 8"),
    ]
    try:
        run(code.replace("return x * 2", "print(x * 2)"))
    except TypeError:
        pass
    else:
        raise AssertionError("把 return 换成 print 后，加法应失败")
    for stock, quantity, expected, detected in [
        (9, 4, "9 9", 0), (7, 4, "9 7", 3), (7, 5, "11 7", 4)
    ]:
        def trial(source):
            return run(source.replace("x = 9", f"x = {stock}").replace("fee(4)", f"fee({quantity})"))

        assert trial(code) == expected
        count = sum(trial(m) != expected for m in wrong)
        assert count == detected
        print(f"08 库存 {stock}，购买 {quantity}，输出 {expected}，识别错解 {count}/4")


def tickets():
    code = answer("09")
    check = "assert bad_positions == [2]"
    for values, expected in [
        (["3", "", "0"], [2]), (["", "0", "4"], [1]),
        (["0", "4", ""], [3]), (["3", "0", "4"], []), (["", "0", ""], [1, 3])
    ]:
        trial = code.replace("['3', '', '0']", repr(values))
        trial = trial.replace(check, f"assert bad_positions == {expected!r}")
        assert run(trial) == "\n".join(map(str, expected))

    for start in (-1, 1):
        shifted = code.replace("i = 0", f"i = {start}")
        # 复现旧判据，只检查总数时，错报第 1 或第 3 项也会通过。
        assert run(shifted.replace(check, "assert len(bad_positions) == 1")) == str(2 + start)
        try:
            run(shifted)
        except AssertionError:
            continue
        raise AssertionError("位置断言漏检错报")
    print("09 五组票价通过。只查数量识别错位 0/2，核对位置识别 2/2。")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("请勿用 -O 关闭参考解中的断言。")
    basics()
    fees()
    tickets()
