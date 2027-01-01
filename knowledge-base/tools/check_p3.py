"""Compare Tiny's typed interpreter with the submitted bytecode compiler."""
from functools import lru_cache
from itertools import product
import subprocess
import sys

from project_checks import KB, need, run
import tiny_language as lang
from tiny_vm import execute

SAMPLE = "let x=3; { let x=x+1; print if x==4 then x*2 else 1/0; } print x;"


def typed(source):
    tree = lang.parse(source)
    lang.check_types(tree)
    return tree


def outcome(call):
    try:
        return [(type(x), x) for x in call()]
    except lang.LanguageError as exc:
        return exc.phase, exc.position


@lru_cache(None)
def shapes(n):
    if n == 1:
        return (0,)
    return tuple((a, b) for i in range(1, n) for a in shapes(i) for b in shapes(n-i))


def orders(t):
    if type(t) is int:
        yield 1
        return
    for a, b in product(orders(t[0]), orders(t[1])):
        yield max(a, 1+b)
        yield max(b, 1+a)


def check(work):
    emit = work["compile_tree"]
    tokens = lang.scan("x==3")
    need([(t.kind,t.position) for t in tokens[:3]] == [("NAME",0),("==",1),("NUMBER",3)], "== 应为一个词")
    need(typed("print 1+2==3;")[0][1][0] == "==", "相等运算优先级")
    for text, phase in [("1@2", "lex"), ("1==", "parse"), ("1==2==3", "type"),
                        ("true==false", "type"), ("if true then 1 else false", "type"),
                        ("1/0", "runtime")]:
        p = subprocess.run([sys.executable, KB / "examples/tiny_language.py", f"print 9; print {text};"],
                           capture_output=True, text=True, timeout=5)
        need(p.returncode == 2 and not p.stdout and p.stderr.startswith(phase + " "), text)
    programs = [SAMPLE, "print 3; print 2/0;", "print true; print -7/3; print 7/-3;",
                "let y=true; { let y=if y then false else true; print y; } print y;",
                "print 9-(4-1); print 4*3/2; print -(-2);", "{}", "print 2==1;"]
    for a, b, c in product(range(-2,3), repeat=3):
        programs.append(f"let x={a}; print if x+{b}=={c} then 1 else if x==0 then 2 else {c}/x;")
    for text in programs:
        code = emit(typed(text))
        need(outcome(lambda: execute(code)) == outcome(lambda: lang.run(text)), f"解释结果或异常不一致 {text}")
    need(execute(emit(typed(SAMPLE))) == [8,3], "作用域或分支错误")
    need(execute(emit(typed("print -7/3;"))) == [-3], "除法向下取整")
    sample = {op for op, _ in emit(typed(SAMPLE))}
    need({"LOAD","LET","ENTER","LEAVE","JFALSE","JUMP","/","=="} <= sample, "保留完整分支和作用域指令")
    cases = [t for n in range(1,8) for t in shapes(n)]
    for t in cases:
        need(work["pressure"](t) == min(orders(t)), f"峰值不符 {t}")
    return f"{len(programs)} 个程序，6 个命令行错误，{len(cases)} 种树形"


def demo(work):
    code = work["compile_tree"](typed(SAMPLE))
    trace = []
    values = execute(code, trace)
    print(SAMPLE)
    print("PC  指令   参数  执行前的栈")
    for row in trace:
        print(*row)
    print("输出", values)


if __name__ == "__main__":
    run("P3", check, demo, [
        ("return min(max(a, 1+b), max(b, 1+a))", "return max(a, 1+b)"),
        ('emit("LEAVE")', 'emit("LEAVE")\n                emit("ENTER")'),
        ('emit(kind, e[3])', 'emit(kind, 0)'),
    ])
