"""Static-check / runtime agreement for the same tiny-language AST."""

from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "examples"))
import tiny_language as lang


PROGRAM = Path(lang.__file__).resolve()


def cli(source):
    return subprocess.run([sys.executable, str(PROGRAM), source],
                          capture_output=True, text=True, check=False)


def rejected(source, phase, position=None):
    try:
        lang.run(source)
    except lang.LanguageError as exc:
        assert exc.phase == phase, (source, exc)
        if position is not None:
            assert exc.position == position, (source, exc)
    else:
        raise AssertionError(f"accepted: {source}")
    result = cli(source)
    assert result.returncode == 2 and result.stdout == ""
    assert result.stderr.startswith(f"{phase} at character ")


def main():
    example = "let x=true; print if x then 2+3*4 else 0; { let x=if x then false else true; print x; } print x;"
    assert lang.run(example) == [14, False, True]
    result = cli(example)
    assert (result.returncode, result.stdout, result.stderr) == (0, "14\nfalse\ntrue\n", "")
    assert lang.type_of(lang.parse("print if true then 1 else 2;")[0][1], [{}]) == "Num"
    assert lang.type_of(lang.parse("print if true then false else true;")[0][1], [{}]) == "Bool"

    # Hand-calculated expression family: checked branches and selected value agree.
    checked = 0
    for condition in ("true", "false"):
        for a in range(-3, 4):
            for b in range(-3, 4):
                source = f"let a={a}; let b={b}; print if {condition} then a+b else a-b;"
                assert lang.run(source) == [a + b if condition == "true" else a - b]
                checked += 1

    # The RHS reads the outer binding; the new inner name then shadows it.
    assert lang.run("let x=true; { let x=if x then 2 else 3; print x+1; } print x;") == [3, True]
    assert lang.run("print if true then 1 else 2;") == [1]
    assert lang.run("print if false then 1 else 2;") == [2]

    static_errors = [
        "print true+1;", "print -false;", "print if 1 then 2 else 3;",
        "print if true then 1 else false;", "print if true then 1 else missing;",
        "print 1; print if true then 2 else false;",
        "let x=if true then x else 0;", "let x=true; let x=2;",
        "{ let x=2; } print x;", "let x=false; print x*2;",
    ]
    for source in static_errors:
        rejected(source, "type")
    rejected("print 1+;", "parse")
    rejected("print é;", "lex", 6)
    rejected("print 1; print false@;", "lex")

    print(f"PASS: {checked} typed conditional calculations, scoped binding, "
          f"{len(static_errors)} static rejections, lex/parse errors, no partial CLI output")


if __name__ == "__main__":
    main()
