"""Run only our own trace-instrumented sample; no external target or debugger claim."""

import os
import pathlib
import re
import subprocess
import tempfile


src = pathlib.Path(__file__).with_name("rev_self_sample.c")
with tempfile.TemporaryDirectory(prefix="rev-dynamic-") as td:
    exe = pathlib.Path(td) / "sample"
    subprocess.run(["clang", "-O0", "-g", "-fno-inline", str(src), "-o", str(exe)], check=True, capture_output=True, text=True)
    env = dict(os.environ, REV_TRACE="1")
    for arg, branch, result in (("-2", "negative", "-1"), ("4", "even", "2"), ("5", "odd", "16")):
        run = subprocess.run([str(exe), arg], env=env, check=True, capture_output=True, text=True)
        assert run.stdout.strip() == result
        assert f"call main->classify x={arg}" in run.stderr
        assert f"enter classify x={arg}" in run.stderr
        assert re.search(r"addr=0x[0-9a-fA-F]+", run.stderr)
        assert f"branch {branch}" in run.stderr
        assert f"return classify->main y={result}" in run.stderr
    no_trace = subprocess.run([str(exe), "5"], check=True, capture_output=True, text=True)
    assert no_trace.stderr == "" and no_trace.stdout.strip() == "16"
print("REV-DYNAMIC: self-built call/branch/value traces and untraced behavior passed")
