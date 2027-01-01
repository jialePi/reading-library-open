"""Compile and inspect only our own tiny teaching sample."""

import pathlib
import re
import subprocess
import sys
import tempfile


src = pathlib.Path(__file__).with_name("rev_self_sample.c")
with tempfile.TemporaryDirectory(prefix="rev-static-") as td:
    exe = pathlib.Path(td) / "sample"
    subprocess.run(["clang", "-O0", "-g", "-fno-inline", str(src), "-o", str(exe)], check=True, capture_output=True, text=True)
    if sys.platform == "linux":
        with exe.open("rb") as stream:
            assert stream.read(4) == b"\x7fELF"
        sections = subprocess.run(["readelf", "-SW", str(exe)], check=True, capture_output=True, text=True).stdout
        symbols = subprocess.run(["nm", str(exe)], check=True, capture_output=True, text=True).stdout
        assert re.search(r"\s\.text\s+PROGBITS\s", sections)
        assert re.search(r"\s[tT] classify$", symbols, re.MULTILINE)
        assert re.search(r"\sT main$", symbols, re.MULTILINE)
        checked = "ELF header/section/symbol"
    elif sys.platform == "darwin":
        head = subprocess.run(["otool", "-hv", str(exe)], check=True, capture_output=True, text=True).stdout
        loads = subprocess.run(["otool", "-l", str(exe)], check=True, capture_output=True, text=True).stdout
        symbols = subprocess.run(["nm", str(exe)], check=True, capture_output=True, text=True).stdout
        disasm = subprocess.run(["otool", "-tvV", str(exe)], check=True, capture_output=True, text=True).stdout
        assert "EXECUTE" in head and "ARM64" in head.upper()
        assert "LC_SEGMENT_64" in loads and "__TEXT" in loads and "__text" in loads
        assert re.search(r"\b_classify\b", symbols)
        assert "_classify:" in disasm and "_main:" in disasm
        assert any(op in disasm for op in ("b.lt", "b.ge", "cbz", "cbnz", "tbz", "b.ne"))
        checked = "Mach-O header/section/symbol/branch"
    else:
        raise SystemExit("This sample check supports Linux and macOS ARM64.")
    for arg, expected in (("-2", "-1"), ("4", "2"), ("5", "16")):
        out = subprocess.run([str(exe), arg], check=True, capture_output=True, text=True).stdout.strip()
        assert out == expected, (arg, out)
print(f"REV-STATIC: self-built {checked} and behavior checks passed")
