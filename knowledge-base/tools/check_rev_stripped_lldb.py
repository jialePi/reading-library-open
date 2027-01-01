"""Debug only our owned stripped Mach-O, stopping before its one-byte invalid write."""

from datetime import date
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "tools" / "rev_memory_sample.c"
REPORT = ROOT / "index" / "reverse-stripped-debugger-evidence.json"


def run(args, *, timeout=50, **kwargs):
    return subprocess.run(args, text=True, capture_output=True, timeout=timeout, **kwargs)


def success(args, **kwargs):
    result = run(args, **kwargs)
    assert result.returncode == 0, (args, result.returncode, result.stderr[-500:])
    return result.stdout


with tempfile.TemporaryDirectory(prefix="rev-stripped-lldb-") as directory:
    binary = Path(directory) / "owned-sample"
    asan = Path(directory) / "owned-sample-asan"
    flags = ["clang", "-O0", "-g", "-fno-inline", "-fno-omit-frame-pointer", str(SOURCE)]
    success([*flags, "-o", str(binary)])
    success([*flags, "-fsanitize=address", "-o", str(asan)])
    success(["strip", str(binary)])
    dsym = Path(str(binary) + ".dSYM")
    if dsym.exists():
        shutil.rmtree(dsym)
    normal_hash = sha256(binary.read_bytes()).hexdigest()
    asan_hash = sha256(asan.read_bytes()).hexdigest()
    symbols = success(["nm", str(binary)])
    assert "_main" not in symbols and "_copy_bug" not in symbols
    assert success([str(binary), "safe"]) == "3 -1 7\n"
    # The ordinary build can finish without reporting its undefined write.
    assert run([str(binary), "overflow"]).returncode == 0

    loads = success(["otool", "-l", str(binary)])
    text_segment = re.search(r"segname __TEXT\s+vmaddr (0x[0-9a-fA-F]+).*?fileoff (\d+)", loads, re.S)
    lc_main = re.search(r"cmd LC_MAIN\s+cmdsize \d+\s+entryoff (\d+)", loads)
    assert text_segment and lc_main
    image_base = int(text_segment.group(1), 16)
    file_offset = int(text_segment.group(2))
    entry_address = image_base + int(lc_main.group(1)) - file_offset
    disassembly = success(["otool", "-tvV", str(binary)])
    overflow_region = disassembly.split('literal pool for: "overflow"', 1)[1].split(
        'literal pool for: "uaf"', 1)[0]
    calls = re.findall(r"\bbl\s+(0x[0-9a-fA-F]+)", overflow_region)
    assert len(calls) == 2, calls  # strcmp then the selected unnamed target
    candidate_address = int(calls[1], 16)
    candidate_start = disassembly.find(f"{candidate_address:016x}\t")
    assert candidate_start >= 0
    candidate_code = disassembly[candidate_start:]
    before_write = re.search(r"([0-9a-fA-F]{16})\s+ldursw\s+x9, \[x29, #-0x8\]", candidate_code)
    write = re.search(r"([0-9a-fA-F]{16})\s+strb\s+w8, \[x9\]", candidate_code)
    assert before_write and write
    before_address, write_address = int(before_write.group(1), 16), int(write.group(1), 16)
    assert before_address == candidate_address + 0x54 and write_address == before_address + 0x10
    assert re.search(r"mov\s+w8, #0x4.*?stur\s+w8, \[x29, #-0x8\]", candidate_code, re.S)
    assert re.search(r"sub\s+x8, x29, #0x4.*?add\s+x9, x8, x9.*?strb\s+w8, \[x9\]", candidate_code, re.S)

    commands = [
        f"breakpoint set --shlib {binary.name} --address {entry_address:#x}",
        f"breakpoint set --shlib {binary.name} --address {before_address:#x}",
        "process launch --stop-at-entry -- overflow",
        "image list",
        "process continue",
        "register read pc x0 x1",
        "memory read --format s --count 1 `*((char **)$x1+1)`",
        "process continue",
        "register read pc sp x29",
        "memory read --size 4 --format d --count 1 $x29-8",
        "memory read --size 1 --format x --count 4 $x29-4",
        f"disassemble --start-address {before_address:#x} --count 5",
        *(["thread step-inst"] * 4),
        "register read pc x9 x29 w8",
        "thread backtrace",
    ]
    args = ["lldb", "--no-lldbinit", "--batch", "-f", str(binary)]
    for command in commands:
        args.extend(["-o", command])
    lldb = run(args, timeout=60)
    assert lldb.returncode == 0, (lldb.stdout[-1200:], lldb.stderr[-600:])
    output = lldb.stdout
    assert ".dSYM" not in output and "stop reason = breakpoint 1.1" in output
    assert "stop reason = breakpoint 2.1" in output and '"overflow"' in output
    assert re.search(r"x0 = 0x0+2\b", output)
    assert re.search(r"0x[0-9a-f]+: 4\n", output)
    assert re.search(r"0x[0-9a-f]+: 0x00 0x00 0x00 0x00", output)
    final = output.rsplit("register read pc x9 x29 w8", 1)[1].split("thread backtrace", 1)[0]
    x9 = re.search(r"x9 = (0x[0-9a-f]+)", final)
    frame_pointer = re.search(r"fp = (0x[0-9a-f]+)", final)
    pc = re.search(r"pc = (0x[0-9a-f]+)", final)
    assert x9 and frame_pointer and pc
    assert x9.group(1) == frame_pointer.group(1)
    assert int(pc.group(1), 16) == write_address
    assert re.search(r"w8 = 0x0*78\b", final)
    # LLDB's placeholder for an unnamed frame varies by Xcode release.
    # Both frames must belong to the stripped classroom program, without
    # reinstating either original C function name from a symbol bundle.
    backtrace = output.rsplit("thread backtrace", 1)[-1]
    for number in (0, 1):
        frame = re.search(rf"frame #{number}:.*", backtrace)
        assert frame and binary.name in frame[0], backtrace[-600:]
        assert not re.search(r"\b_?(main|copy_bug)\b", frame[0]), frame[0]

    found = run([str(asan), "overflow"], env=dict(os.environ, REV_TRACE="1"))
    assert found.returncode != 0 and "stack-buffer-overflow" in found.stderr
    assert "copy_bug index=4 capacity=4" in found.stderr

    report = {
        "date": date.today().isoformat(),
        "source": str(SOURCE.relative_to(ROOT)),
        "source_sha256": sha256(SOURCE.read_bytes()).hexdigest(),
        "compiler": success(["clang", "--version"]).splitlines()[0],
        "lldb": success(["lldb", "--version"]).splitlines()[0],
        "stripped_binary_sha256_this_run": normal_hash,
        "asan_binary_sha256_this_run": asan_hash,
        "symbols_absent": ["_main", "_copy_bug"],
        "file_addresses_this_run": {"entry": hex(entry_address), "candidate": hex(candidate_address),
                                    "before_write": hex(before_address), "write": hex(write_address)},
        "observed": {"argv_1": "overflow", "argc_x0": 2, "index_at_fp_minus_8": 4,
                     "four_buffer_bytes_at_fp_minus_4": "00 00 00 00",
                     "effective_write_address_equals_fp": True, "write_value_hex": "78",
                     "ordinary_run_reported_error": False, "asan_class": "stack-buffer-overflow"},
        "lldb_transcript": output,
        "scope": "Own ARM64 Mach-O only. Default strip removed function names and generated dSYM was removed. File addresses and runtime register values are linked only within this run; no invalid write was executed under LLDB. ASan used a different instrumented binary. This is not evidence for unfamiliar third-party binaries, other optimizations, exploitation or all memory bugs.",
    }
    REPORT.parent.mkdir(exist_ok=True)
    REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")

print("PASS: stripped own Mach-O, LC_MAIN/branch target, LLDB two stops, argv/register/memory, "
      "index4 points one past 4-byte buffer, ASan cross-check; evidence saved")
