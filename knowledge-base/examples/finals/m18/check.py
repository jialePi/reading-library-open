"""从临时目录编译独立测试和实际命令。"""
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory


def check(tmp):
    root = Path(__file__).resolve().parent
    flags = ["c++", "-std=c++20", "-Wall", "-Wextra", "-Werror", "-pedantic"]
    for name in ("tests", "main"):
        run([*flags, root / "invoice.cpp", root / f"{name}.cpp", "-o", tmp / name],
            cwd=tmp, check=True)
    run([tmp / "tests"], cwd=tmp, check=True)
    path = tmp / "trial.txt"

    def invoice(text, code, expected):
        path.write_bytes(text)
        result = run([tmp / "main", path], cwd=tmp, capture_output=True)
        if (result.returncode != code or result.stdout != expected
                or bool(result.stderr) != bool(code)):
            raise AssertionError((text[:60], result))

    invoice(b"1:499\n2:200\n11:51\n4:125\n9:55", 0,
            b"lines=5 total_cents=2398 max_line_cents=504 discounted_lines=1 "
            b"eligible_lines=2 eligible_cents=1004\n")
    invoice(b"10:55\n1:8\n", 0,
            b"lines=2 total_cents=503 max_line_cents=495 discounted_lines=1 "
            b"eligible_lines=0 eligible_cents=0\n")
    invoice(b"1:500\n1:501\n", 0,
            b"lines=2 total_cents=1001 max_line_cents=501 discounted_lines=0 "
            b"eligible_lines=2 eligible_cents=1001\n")
    for bad in (b"", b"2:200\n3:4x\n", b"0:3", b"3:4\r\n", b"1:5\n" * 101, b"1:" + b"1" * 31):
        invoice(bad, 1, b"")
    print("PASS: CLI")


if __name__ == "__main__":
    with TemporaryDirectory() as directory:
        check(Path(directory))
