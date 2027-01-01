"""Build the three-file program and exercise its command line and API."""
import argparse
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
CC = ["cc", "-std=c11", "-Wall", "-Wextra", "-Werror", "-pedantic"]


def run(src, tmp, strict):
    impl = src / "score_summary.c"
    program = tmp / "score"
    api = tmp / "check_api"
    subprocess.run([*CC, src / "main.c", impl, "-o", program], check=True, cwd=tmp)
    # Copy only this probe. Its #include must use the student's header.
    probe = tmp / "check_api.c"
    probe.write_bytes((HERE / "check_api.c").read_bytes())
    subprocess.run([*CC, "-I", src, probe, impl, "-o", api], check=True, cwd=tmp)
    subprocess.run([api], check=True, timeout=5, cwd=tmp)
    print("API checks passed")
    tests = [
        (b"", ["1", "60"], 0, "count=0 total=0 median=none passed=0"),
        (b"60\n59\n91\n60", ["4", "060"], 0, "count=4 total=270 median=60 passed=" + ("1" if strict else "3")),
        (b"90\n7x", ["2", "60"], 1, ""),
        (b"0\n1000\n", ["2", "0"], 0, "count=2 total=1000 median=0 passed=" + ("1" if strict else "2")),
        (b"1000", ["1", "1000"], 0, "count=1 total=1000 median=1000 passed=" + ("0" if strict else "1")),
        (b"10\n10", ["1", "10"], 1, ""),
        (b"7\n\n", ["2", "6"], 1, ""),
        (b"0000000000000007\n", ["1", "6"], 0, "count=1 total=7 median=7 passed=1"),
        (b"0" * 17, ["1", "6"], 1, ""),
        (b"1001\n", ["1", "1"], 1, ""),
        (b"60\r\n", ["1", "1"], 1, ""),
    ]
    for args in (["1"], ["0", "7"], ["10001", "7"], ["1", "1001"],
                 ["1", "-1"], ["1", ""], ["1", "1x"], ["1", "9" * 40]):
        tests.append((b"7", args, 2, ""))
    tests.append((None, ["1", "7"], 1, ""))
    for data, args, status, text in tests:
        input_path = tmp / ("missing" if data is None else "input")
        if data is not None:
            input_path.write_bytes(data)
        result = subprocess.run([program, input_path, *args], cwd=tmp,
                                capture_output=True, timeout=5)
        stdout = (text + "\n").encode() if text else b""
        print(f"{data!r} {args!r} -> {result.returncode} {result.stdout!r} {result.stderr!r}")
        if (result.returncode != status or result.stdout != stdout
                or bool(result.stderr) != bool(status)):
            raise SystemExit(f"Expected status {status}, stdout {stdout!r}, stderr nonempty iff error")
    print(f"{len(tests)} CLI checks passed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("src", nargs="?", type=Path, default=HERE)
    parser.add_argument("--strict", action="store_true", help="expect > instead of >=")
    args = parser.parse_args()
    with TemporaryDirectory() as folder:
        run(args.src.resolve(), Path(folder), args.strict)
