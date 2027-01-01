"""Align static, traced, and ASan evidence for our own small C source."""

from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "tools" / "rev_memory_sample.c"
REPORT = ROOT / "index" / "reverse-integrated-evidence.json"


def run(args: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(args, capture_output=True, text=True, check=False, **kwargs)
    return result


def require_success(result: subprocess.CompletedProcess[str]) -> str:
    assert result.returncode == 0, (result.args, result.returncode, result.stderr[:500])
    return result.stdout


source_hash = sha256(SOURCE.read_bytes()).hexdigest()
compiler = require_success(run(["clang", "--version"])).splitlines()[0]
with tempfile.TemporaryDirectory(prefix="rev-integrated-") as directory:
    normal = Path(directory) / "sample-normal"
    instrumented = Path(directory) / "sample-asan"
    common = ["clang", "-O0", "-g", "-fno-inline", "-fno-omit-frame-pointer", str(SOURCE)]
    require_success(run([*common, "-o", str(normal)]))
    require_success(run([*common, "-fsanitize=address", "-o", str(instrumented)]))
    normal_hash = sha256(normal.read_bytes()).hexdigest()
    asan_hash = sha256(instrumented.read_bytes()).hexdigest()

    header = require_success(run(["otool", "-hv", str(normal)]))
    loads = require_success(run(["otool", "-l", str(normal)]))
    symbols = require_success(run(["nm", str(normal)]))
    disassembly = require_success(run(["otool", "-tvV", str(normal)]))
    assert "ARM64" in header.upper() and "EXECUTE" in header
    assert "LC_SEGMENT_64" in loads and "__TEXT" in loads and "__text" in loads
    for symbol in ("_copy_fixed", "_copy_bug", "_lifetime_bug", "_main"):
        assert re.search(rf"\b{symbol}\b", symbols), symbol
        assert f"{symbol}:" in disassembly, symbol

    plain = run([str(normal), "safe"])
    assert plain.returncode == 0 and plain.stdout == "3 -1 7\n" and plain.stderr == ""
    traced = run([str(normal), "safe"], env=dict(os.environ, REV_TRACE="1"))
    assert traced.returncode == 0 and traced.stdout == plain.stdout
    for observation in (
        "copy_fixed length=3 capacity=4",
        "copy_fixed copied=4",
        "copy_fixed length=4 capacity=4",
        "copy_fixed reject",
        "read_fixed before-free value=7",
    ):
        assert observation in traced.stderr, observation

    safe_asan = run([str(instrumented), "safe"])
    assert safe_asan.returncode == 0 and safe_asan.stdout == plain.stdout
    findings = {}
    for mode, trace, diagnostic in (
        ("overflow", "copy_bug index=4 capacity=4", "stack-buffer-overflow"),
        ("uaf", "lifetime_bug freed-before-read", "heap-use-after-free"),
    ):
        observed = run([str(instrumented), mode], env=dict(os.environ, REV_TRACE="1"))
        assert observed.returncode != 0 and observed.stdout == ""
        assert trace in observed.stderr and diagnostic in observed.stderr, (mode, observed.stderr[:500])
        findings[mode] = {"trace": trace, "asan_class": diagnostic, "nonzero_exit": True}

    report = {
        "source": str(SOURCE.relative_to(ROOT)),
        "source_sha256": source_hash,
        "compiler": compiler,
        "normal_build": {"sha256_this_run": normal_hash, "static": ["ARM64 Mach-O executable", "__TEXT,__text", "four expected symbols"], "safe_stdout": plain.stdout.strip(), "trace_markers": ["length=3 copied=4", "length=4 rejected", "read before free"]},
        "asan_build": {"sha256_this_run": asan_hash, "safe_stdout": safe_asan.stdout.strip(), "findings": findings},
        "boundary": "Both binaries derive from one source but have different instrumentation; hashes are only for correlating evidence within this run. Traces come from source instrumentation, not a debugger. ASan detects these cases, not all memory errors or exploitability.",
    }
    REPORT.parent.mkdir(exist_ok=True)
    REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")

print("PASS: one owned source, Mach-O static markers, traced safe path, ASan OOB/UAF; evidence saved")
