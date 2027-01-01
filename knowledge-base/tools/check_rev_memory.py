"""Compile/run only self-authored ASan cases; expected bad paths fail."""

import pathlib
import subprocess
import tempfile


src = pathlib.Path(__file__).with_name("rev_memory_sample.c")
with tempfile.TemporaryDirectory(prefix="rev-memory-") as td:
    exe = pathlib.Path(td) / "sample"
    subprocess.run(["clang", "-O0", "-g", "-fsanitize=address", "-fno-omit-frame-pointer", str(src), "-o", str(exe)], check=True, capture_output=True, text=True)
    safe = subprocess.run([str(exe), "safe"], capture_output=True, text=True)
    assert safe.returncode == 0 and safe.stdout.strip() == "3 -1 7", (safe.returncode, safe.stdout, safe.stderr[:200])
    for mode, expected in (("overflow", "stack-buffer-overflow"), ("uaf", "heap-use-after-free")):
        run = subprocess.run([str(exe), mode], capture_output=True, text=True)
        assert run.returncode != 0 and expected in run.stderr, (mode, run.returncode, run.stderr[:250])
print("REV-MEMORY: ASan detected owned stack OOB and UAF; fixed boundary/lifetime cases passed")
