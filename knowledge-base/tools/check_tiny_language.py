"""Check every phase of the tiny-language pipeline and its CLI boundary."""

import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "examples"))
import tiny_language as lang


def error(source, phase):
    try:
        lang.run(source)
    except lang.LanguageError as exc:
        assert exc.phase == phase, (source, exc)
        return exc
    raise AssertionError((source, "was accepted"))


def check():
    tokens = lang.scan("let x=12;")
    assert [(t.kind, t.position) for t in tokens] == [
        ("LET", 0), ("NAME", 4), ("=", 5), ("NUMBER", 6), (";", 8), ("EOF", 9)]
    assert lang.parse("print 2+3*4;") == [("print", ("+", ("num", 2, 6),
                                                ("*", ("num", 3, 8), ("num", 4, 10), 9), 7))]
    assert lang.run("let x=2; print x+3*4; { let x=x+1; print x; } print x;") == [14, 3, 2]
    assert lang.run("print 10-3-2; print -(2+3)*4;") == [5, -20]
    for a in range(-4, 5):
        for b in range(-4, 5):
            for c in range(-4, 5):
                assert lang.run(f"print ({a})+({b})*({c});") == [a + b * c]

    assert error("print 1@2;", "lex").position == 7
    assert error("print (2+3;", "parse").position == 10
    assert error("let x=;", "parse").position == 6
    assert error("let x=2; print z;", "type").position == 15
    error("let x=1; let x=2;", "type")
    error("{let x=2;} print x;", "type")
    error("print 1; print 2", "parse")

    executable = Path(__file__).resolve().parents[1] / "examples" / "tiny_language.py"
    good = subprocess.run([sys.executable, str(executable), "print 2+3*4;"],
                          capture_output=True, text=True)
    assert (good.returncode, good.stdout, good.stderr) == (0, "14\n", "")
    for source, phase in [("print 1; print y;", "type"),
                          ("print 1; print 2", "parse"),
                          ("print 1; @", "lex")]:
        result = subprocess.run([sys.executable, str(executable), source],
                                capture_output=True, text=True)
        assert result.returncode == 2 and result.stdout == "" and result.stderr.startswith(phase), source
    print("PASS: token positions, AST, 729 arithmetic oracles, lexical blocks, lex/parse/type phases, no partial CLI output")


if __name__ == "__main__":
    check()
