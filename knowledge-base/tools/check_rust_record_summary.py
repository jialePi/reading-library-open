"""Build and exercise the bounded Rust Cargo/CLI/file teaching example."""

from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "examples" / "rust_record_summary"


def command(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(args, cwd=PROJECT, text=True, capture_output=True, check=False)


build = command("cargo", "build", "--offline", "--quiet")
assert build.returncode == 0, build.stderr
binary = PROJECT / "target" / "debug" / "rust_record_summary"

with tempfile.TemporaryDirectory() as directory:
    sample = Path(directory) / "records.txt"

    def check(data: bytes, minimum: int, expected: tuple[int, int] | None, error: str = "") -> None:
        sample.write_bytes(data)
        run = command(str(binary), str(sample), str(minimum))
        if expected is None:
            assert run.returncode == 2, (data, run)
            assert run.stdout == "", (data, run)
            assert error in run.stderr, (data, run)
        else:
            count, total = expected
            assert run.returncode == 0, (data, run)
            assert run.stdout == f"count={count} total={total}\n", (data, run)
            assert run.stderr == "", (data, run)

    # Independent Python arithmetic oracle over a 10 x 10 x 6 input grid.
    for first in range(1, 11):
        for second in range(1, 11):
            data = f"alpha,{first}\nbeta,{second}\n".encode()
            for minimum in (0, 1, 3, 5, 10, 11):
                kept = [amount for amount in (first, second) if amount >= minimum]
                check(data, minimum, (len(kept), sum(kept)))

    check(b"alpha,4\nalpha,9\n", 5, None, "line 2: duplicate id")
    check(b"alpha,4\nbeta,0\n", 5, None, "line 2: expected")
    check(b"alpha,4\nbeta,2,3\n", 5, None, "line 2: expected")
    check(b"", 0, None, "empty file")
    check(f"a,{2**64-1}\nb,1\n".encode(), 0, None, "line 2: total overflow")
    check(b"alpha,4\n\xff", 0, None, "cannot read")

    sample.write_text("a,1\n")
    for args, message in [
        ((), "usage:"),
        ((str(sample),), "usage:"),
        ((str(sample), "bad"), "minimum must"),
        ((str(sample), "1", "extra"), "usage:"),
        ((str(Path(directory) / "missing.txt"), "0"), "cannot read"),
    ]:
        run = command(str(binary), *args)
        assert run.returncode == 2 and run.stdout == "" and message in run.stderr, run

print("PASS: Cargo binary, 600 independent arithmetic cases, file/argument errors, no partial stdout")
