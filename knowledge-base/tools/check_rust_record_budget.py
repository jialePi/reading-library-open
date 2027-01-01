"""Process-level resource and real local I/O failures for the existing Rust CLI."""

import os
from pathlib import Path
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "examples" / "rust_record_summary"
BUILD = subprocess.run(["cargo", "build", "--offline", "--quiet"], cwd=PROJECT,
                       capture_output=True, text=True, timeout=60)
assert BUILD.returncode == 0, BUILD.stderr
BINARY = PROJECT / "target" / "debug" / "rust_record_summary"


def invoke(*args):
    return subprocess.run([str(BINARY), *(str(x) for x in args)],
                          capture_output=True, text=True, timeout=10)


def fails(run, message):
    assert run.returncode == 2, run
    assert run.stdout == "", run
    assert message in run.stderr, run


with tempfile.TemporaryDirectory(prefix="check-rust-budget-") as directory:
    folder = Path(directory)
    sample = folder / "records.txt"
    data = b"a,4\nb,9\nc,5\n"
    sample.write_bytes(data)
    assert invoke(sample, 5).stdout == "count=2 total=14\n"
    assert invoke(sample, 5, "--max-bytes", len(data), "--max-records", 3).stdout == "count=2 total=14\n"
    fails(invoke(sample, 5, "--max-bytes", len(data) - 1), "input exceeds max-bytes 11")
    fails(invoke(sample, 5, "--max-records", 2), "line 3: record limit exceeded")
    # A low-value row still consumes a record budget; the third line is bad too.
    sample.write_bytes(b"a,1\nb,2\nc,0\n")
    fails(invoke(sample, 10, "--max-records", 2), "line 3: record limit exceeded")
    fails(invoke(sample, 10, "--max-records", 3), "line 3: expected")
    sample.write_bytes(b"a,1\n" + b" " * 65_536)
    fails(invoke(sample, 0), "input exceeds max-bytes 65536")

    for options, message in [
        (("--max-bytes", "0"), "--max-bytes must"),
        (("--max-records", "0"), "--max-records must"),
        (("--max-bytes", "16777217"), "--max-bytes must"),
        (("--max-records", "100001"), "--max-records must"),
        (("--max-bytes", "3", "--max-bytes", "4"), "duplicate --max-bytes"),
        (("--max-records",), "usage:"),
        (("--unknown", "2"), "usage:"),
    ]:
        fails(invoke(sample, 0, *options), message)

    sample.write_bytes(b"a,1\n")
    sample.chmod(0)
    try:
        fails(invoke(sample, 0), "Permission denied")
    finally:
        sample.chmod(0o600)
    fails(invoke(folder, 0), "cannot read")

    # The pipe has no reader before the child starts; an actual write returns EPIPE.
    read_fd, write_fd = os.pipe()
    os.close(read_fd)
    try:
        broken = subprocess.run([str(BINARY), str(sample), "0"], stdout=write_fd,
                                stderr=subprocess.PIPE, text=True, timeout=10)
    finally:
        os.close(write_fd)
    assert broken.returncode == 2 and "cannot write stdout" in broken.stderr, broken

    recovered = invoke(sample, 0, "--max-bytes", 4, "--max-records", 1)
    assert recovered.returncode == 0 and recovered.stdout == "count=1 total=1\n" and not recovered.stderr

print("PASS: byte/record exact and overflow limits, argument failures, chmod read denial, "
      "directory read error, closed stdout pipe, and recovery")
