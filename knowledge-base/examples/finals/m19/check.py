"""比较可信作答、原版 Tiny 和 P3 栈机。默认检查同目录的参考实现。"""
import argparse
from itertools import product
from pathlib import Path
import runpy
import subprocess
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import tiny_language as old
import tiny_vm


LEGACY = [
    "print 1+2*3; print 7/-3;",
    "let k=4; { let k=k+1; print k==5; } print k;",
    "print if false then 2/0 else 9;",
    "let and=true; print and;",
    "print 9; print 1/0;",
    "print true+1;",
    "print 1==1==1;",
    "print 1-;",
    "print 0@1;",
]
PROBES = {
    "print true & false;": ("lex", 11),
    "print true && ;": ("parse", 14),
    "print false && 2;": ("type", 12),
    "print false && gone;": ("type", 15),
    "print 8; print false && 6/0==2;": [8, False],
    "print 8; print true && 6/0==2;": ("runtime", 24),
    "print 8/0; print false && gone;": ("type", 26),
    "print 4/0==1 && false;": ("runtime", 7),
}
MORE = {
    "print 2+3==5&&9/3==3;": [True],
    "print true && false && true;": [False],
    "print 1 && true;": ("type", 8),
    "print true&&&false;": ("lex", 12),
    "let ok=true; { let ok=ok && false; print ok; } print ok;": [False, True],
    "print if false&&1/0==1 then 0 else 6;": [6],
    "print 1/0==0&&false;": ("runtime", 7),
    "print false&&1/0==0;": [False],
    "print true&&(false&&1/0==0);": [False],
    "print false&&(1/0==0&&true);": [False],
    "print 1+(if false&&1/0==0 then 6 else 8);": [9],
}


def require(condition, hint):
    if not condition:
        raise AssertionError(hint)


def tagged(outcome):
    # Python 的 False 和 0 比较相等，Tiny 的 Bool 和 Num 必须区分。
    if isinstance(outcome, list):
        return [(type(x).__name__, x) for x in outcome]
    return outcome


def check(path, front, trace):
    work = runpy.run_path(str(path))
    names = ["scan", "parse", "check_types", "run", "LanguageError"]
    if not front:
        names.append("compile_tree")
    for name in names:
        require(name in work, f"缺少 {name}。只核对解释器时可加 --front")

    tokens = work["scan"]("a&&b")
    require([(t.kind, t.position) for t in tokens[:3]] ==
            [("NAME", 0), ("&&", 1), ("NAME", 3)], "把连续两个 & 读成一个词，保留起点")
    root = work["parse"]("print 2+3==5&&9/3==3;")[0][1]
    require((root[0], root[1][0], root[2][0], root[3]) == ("&&", "==", "==", 12),
            "先做相等比较，再合并两个条件。检查绑定力和字符偏移")
    chain = work["parse"]("print true && false && true;")[0][1]
    require(chain[0] == chain[1][0] == "&&" and chain[3] == 20,
            "连续 && 按左结合解析，根是第二个 &&")

    def observe(call):
        try:
            return call()
        except (work["LanguageError"], old.LanguageError) as exc:
            return exc.phase, exc.position

    def machine(source):
        tree = work["parse"](source)
        work["check_types"](tree)
        return tiny_vm.execute(work["compile_tree"](tree))

    def compare(source, expected):
        for label, evaluate in [("解释器", work["run"]), ("栈机", machine)]:
            if front and label == "栈机":
                continue
            actual = observe(lambda: evaluate(source))
            require(tagged(actual) == tagged(expected),
                    f"{label} {source} 期望 {tagged(expected)}，实际 {tagged(actual)}")

    for source in LEGACY:
        compare(source, observe(lambda: old.run(source)))
    for source, result in {**PROBES, **MORE}.items():
        compare(source, result)

    # 两个独立的布尔条件，覆盖有值、除零、左右同时出错。
    for a, b in product(range(-2, 3), repeat=2):
        source = f"print 4/{a}==2 && 8/{b}==4;"
        if a == 0:
            expected = ("runtime", source.index("/"))
        elif a != 2:
            expected = [False]
        elif b == 0:
            expected = ("runtime", source.rindex("/"))
        else:
            expected = [b == 2]
        compare(source, expected)

    for source, result in PROBES.items():
        p = subprocess.run([sys.executable, "-B", path, source], text=True,
                           capture_output=True, timeout=5)
        if isinstance(result, list):
            output = "".join(f"{str(x).lower()}\n" for x in result)
            ok = p.returncode == 0 and p.stdout == output and not p.stderr
        else:
            phase, position = result
            ok = p.returncode == 2 and not p.stdout and p.stderr.startswith(
                f"{phase} at character {position}:")
        require(ok, f"检查命令行的退出码、错误位置和部分输出 {source} {p}")

    if not front:
        tree = work["parse"]("print false&&1/0==0;")
        work["check_types"](tree)
        code = work["compile_tree"](tree)
        steps = []
        tiny_vm.execute(code, steps)
        require(("/", 14) in code and all(op != "/" for _, op, _, _ in steps),
                "保留右边的除法和源位置，用跳转绕开它")
        if trace:
            print("全部指令", list(enumerate(code)))
            print("实际执行的 PC、操作、参数、执行前的栈")
            for step in steps:
                print(*step)
    target = "解释器" if front else "解释器与栈机"
    print(f"PASS {target}，旧程序 {len(LEGACY)}，新案例 {len(PROBES)+len(MORE)}，"
          f"除数组合 25，命令行 {len(PROBES)}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", nargs="?", type=Path, default=Path(__file__).with_name("tiny_and.py"))
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--front", action="store_true", help="只检查前端、解释器与命令行")
    mode.add_argument("--trace", action="store_true", help="同时打印短路执行轨迹")
    args = parser.parse_args()
    check(args.path, args.front, args.trace)
