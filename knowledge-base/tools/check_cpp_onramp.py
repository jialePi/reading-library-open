"""Compile the C++ on-ramp and check whole-program input/output contracts."""

import subprocess
import tempfile
from pathlib import Path


def check():
    source = Path(__file__).resolve().parents[1] / "examples" / "order_totals.cpp"
    with tempfile.TemporaryDirectory() as folder:
        binary = Path(folder) / "order_totals"
        subprocess.run(["c++", "-std=c++20", "-Wall", "-Wextra", "-Werror", "-pedantic",
                        str(source), "-o", str(binary)], check=True, capture_output=True, text=True)

        def run(*args):
            return subprocess.run([str(binary), *args], capture_output=True, text=True)

        for args, expected in [(("9", "10", "11"), "count=3 total_cents=3487 max_cents=1237\n"),
                               (("1",), "count=1 total_cents=125 max_cents=125\n"),
                               (("100",), "count=1 total_cents=11250 max_cents=11250\n"),
                               (("010",), "count=1 total_cents=1125 max_cents=1125\n")]:
            result = run(*args)
            assert (result.returncode, result.stdout, result.stderr) == (0, expected, ""), args

        for args in [(), ("0",), ("101",), ("+10",), (" 10",), ("10x",), ("x",),
                     ("1", "bad", "2"), tuple("1" for _ in range(101))]:
            result = run(*args)
            assert result.returncode == 2 and result.stdout == "" and result.stderr, args

        prices = [q * 125 if q < 10 else (q * 125 * 9 // 10) for q in range(1, 101)]
        result = run(*(str(q) for q in range(1, 101)))
        assert result.stdout == (f"count=100 total_cents={sum(prices)} max_cents={max(prices)}\n")
        assert result.returncode == 0
        print("PASS: C++20 compile, valid/invalid CLI paths, no partial output, 100-quantity independent oracle")


if __name__ == "__main__":
    check()
