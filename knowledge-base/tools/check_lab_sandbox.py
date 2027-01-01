#!/usr/bin/env python3
"""Verify isolated local sandbox runner (Python, NumPy/pandas, C11, C++17, Rust 2021)
and optionally end-to-end browser UI integration when passed --browser.
"""

import argparse
import http.client
import json
from pathlib import Path
import re
import runpy
import shutil
import socket
import sys
import tempfile
from threading import Thread
import time
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parents[2]
KB = ROOT / "knowledge-base"
sys.path.insert(0, str(ROOT))

import lab_sandbox  # noqa: E402


def need(cond, msg):
    if not cond:
        raise AssertionError(msg)


def _extract_block(rel_path, lang):
    text = (KB / rel_path).read_text(encoding="utf-8")
    m = re.search(rf"```{lang}\n(.*?)\n```", text, re.S)
    need(m is not None, f"missing {lang} block in {rel_path}")
    return m[1]


def check_python_suite():
    w1_ref = _extract_block("answers/study_minutes.md", "python")
    w2_ref = _extract_block("answers/week2.md", "python")
    w3_ref = _extract_block("answers/week3.md", "python")
    w4_ref = _extract_block("answers/week4.md", "python")
    g3_ref = _extract_block("answers/G3.md", "python")

    g1_ref = """def parse_table(text, peaks):
    groups = {}
    count = total = 0
    lines = text.replace("\\r\\n", "\\n").removesuffix("\\n").split("\\n")
    if not lines or lines[0] != "subject\\tminutes":
        raise ValueError("line 1: invalid header")
    for number, raw in enumerate(lines[1:], start=2):
        if "\\r" in raw:
            raise ValueError(f"line {number}: bare CR")
        fields = raw.split("\\t")
        if len(fields) != 2:
            raise ValueError(f"line {number}: expected two fields")
        name, token = fields[0].strip(), fields[1].strip()
        if not name:
            raise ValueError(f"line {number}: missing subject")
        if not (1 <= len(token) <= 9 and token.isascii() and token.isdecimal()):
            raise ValueError(f"line {number}: invalid minutes")
        minutes = int(token)
        count += 1
        total += minutes
        prev = groups.get(name, 0)
        groups[name] = max(prev, minutes) if peaks else prev + minutes
    if count == 0:
        raise ValueError("line 2: no records")
    return count, total, groups

def parse_minutes(text):
    return parse_table(text, False)

def parse_peaks(text):
    return parse_table(text, True)"""

    m26_ref = """GOALS = ((2, 10, 8), (5, 12, 6))

def _parse_activity(text):
    normalized = text.replace("\\r\\n", "\\n")
    if "\\r" in normalized:
        raise ValueError("lone cr")
    lines = normalized.removesuffix("\\n").split("\\n")
    if lines[0] != "reader\\tday\\tdone" or len(lines) == 1:
        raise ValueError("bad header or empty")
    records = {}
    for line in lines[1:]:
        parts = line.split("\\t")
        if len(parts) != 3:
            raise ValueError("bad columns")
        reader, day, count = parts
        if not (1 <= len(reader) <= 3 and reader.isascii() and reader.isdecimal()):
            raise ValueError("bad reader")
        if day not in ("1", "2", "3"):
            raise ValueError("bad day")
        if count == "?":
            value = None
        elif count == "0" or (1 <= len(count) <= 2 and count.isascii() and count.isdecimal() and not count.startswith("0")):
            value = int(count)
        else:
            raise ValueError("bad done")
        key = (reader, int(day))
        if key in records and records[key] != value:
            raise ValueError("conflict")
        records[key] = value
    return records

def _stats(values):
    known = [v for v in values if v is not None]
    total = sum(known)
    return {"seen": len(values), "known": len(known), "total": total,
            "mean": total / len(known) if known else None}

def summarize_activity(text):
    records = _parse_activity(text)
    rows = []
    grid = []
    for reader in sorted({key[0] for key in records}):
        keys = [(reader, day) for day in (1, 2, 3)]
        present = [records[k] for k in keys if k in records]
        rows.append({"reader": reader, **_stats(present)})
        grid.append([records.get(k) for k in keys])
    passed = [
        [[None if v is None else int(v >= target)
          for v, target in zip(row, goals)] for row in grid]
        for goals in GOALS
    ]
    return {"rows": rows, "overall": _stats(list(records.values())), "passed": passed}"""

    for task, code, total in [
        ("summarize", w1_ref, 24),
        ("first_peak", w1_ref, 24),
        ("snapshot", w2_ref, 6),
        ("counts", w2_ref, 13),
        ("brute_nonempty", w3_ref, 366),
        ("max_nonempty", w3_ref, 366),
        ("equal_range", w4_ref, 336),
        ("batch", w4_ref, 183),
        ("parse_minutes", g1_ref, 23),
        ("parse_peaks", g1_ref, 25),
        ("brute_routes", g3_ref, 1100),
        ("shortest_routes", g3_ref, 1100),
        ("summarize_activity", m26_ref, 18),
    ]:
        res = lab_sandbox.grade_python(task, code, mode="test")
        need(res["passed"] and res["passedCount"] == res["total"] == total,
             f"{task} failed in sandbox: {res}")

    # Test snapshot aliasing detection on single run [[4]] * 2
    alias_res = lab_sandbox.grade_python(
        "snapshot", "def snapshot(rows): return rows.copy()", "[[4]] * 2", "run"
    )
    need(not alias_res["passed"] and "共享" in alias_res["message"], f"aliasing missed: {alias_res}")

    # Previously unsupported browser subset constructs must run cleanly in full CPython
    full_py = """import math
from collections import Counter

def summarize(raw):
    items = []
    for field in raw.split(","):
        token = field.strip()
        try:
            if not (1 <= len(token) <= 9 and token.isascii() and token.isdecimal()):
                raise ValueError("bad")
            items.append(int(token))
        except ValueError as err:
            raise ValueError(str(err).upper())
        finally:
            _ = math.isfinite(1.0)
    first, *rest = items
    _ = Counter(items)
    return len(items), first + sum(rest), max(items)
"""
    res_full = lab_sandbox.grade_python("summarize", full_py, mode="test")
    need(res_full["passed"] and res_full["passedCount"] == 24, f"full CPython failed: {res_full}")

    # Check G1 missing line N
    bad_g1 = lab_sandbox.grade_python(
        "parse_minutes", g1_ref.replace('f"line {number}: invalid minutes"', '"bad"'), mode="test"
    )
    need(not bad_g1["passed"] and "line " in bad_g1["message"], f"G1 missing line N not caught: {bad_g1}")
    print("PASS sandbox full CPython: 13 tasks (W1-W4/G1/G3/M26) + unsupported subset syntax")


def pandas_reference_code():
    return """import io
import re
import numpy as np
import pandas as pd

GOALS = np.array([[[2, 10, 8]], [[5, 12, 6]]])
ROW_RE = re.compile(r"^[0-9]{1,3}\\t[123]\\t(0|[1-9][0-9]?|\\?)$")

def summarize_with_pandas(text):
    normalized = text.replace("\\r\\n", "\\n")
    if "\\r" in normalized:
        raise ValueError("lone cr")
    body = normalized.removesuffix("\\n")
    lines = body.split("\\n")
    if lines[0] != "reader\\tday\\tdone" or len(lines) == 1:
        raise ValueError("bad header or empty")
    for line in lines[1:]:
        if not ROW_RE.match(line):
            raise ValueError("bad row")
    table = pd.read_csv(
        io.BytesIO(normalized.encode("utf-8")), sep="\\t", encoding="utf-8",
        dtype=str, keep_default_na=False, na_filter=False,
    )
    table = table.drop_duplicates().copy()
    if table.duplicated(["reader", "day"]).any():
        raise ValueError("conflict")
    table["done"] = table["done"].replace("?", pd.NA).astype("Int64")

    def stats(s):
        return {
            "seen": int(s.size),
            "known": int(s.count()),
            "total": int(s.sum()),
            "mean": float(s.mean()) if s.count() else None,
        }

    rows = [{"reader": reader, **stats(s)}
            for reader, s in table.groupby("reader", sort=True)["done"]]
    grid = table.pivot(index="reader", columns="day", values="done")
    grid = grid.reindex(index=[r["reader"] for r in rows], columns=["1", "2", "3"])
    values = grid.to_numpy(dtype=float, na_value=np.nan)
    passed = np.where(np.isnan(values), None, (values >= GOALS).astype(int)).tolist()
    return {"rows": rows, "overall": stats(table["done"]), "passed": passed}"""


def check_pandas_suite():
    ref = pandas_reference_code()
    res = lab_sandbox.grade_python("m26_pandas", ref, mode="test")
    need(res["passed"] and res["passedCount"] == res["total"] == 18, f"m26_pandas failed: {res}")

    # Cross-check against finals/m26/report.py on activity.tsv
    raw_activity = (KB / "examples/finals/m26/activity.tsv").read_bytes()
    ref_mod = runpy.run_path(str(KB / "examples/finals/m26/report.py"))
    expected = ref_mod["build"](ref_mod["parse"](raw_activity))
    single = lab_sandbox.grade_python("m26_pandas", ref, repr(raw_activity.decode("utf-8")), "run")
    need(single["passed"], f"m26_pandas single run failed: {single}")
    got = eval(single["actual"], {"__builtins__": {}}, {"None": None})
    need(json.dumps(got, sort_keys=True) == json.dumps(expected, sort_keys=True),
         f"m26_pandas mismatch vs report.py: {got} vs {expected}")

    # 4 intentional mistakes
    mistakes = [
        ("missing dtype=str", ref.replace("dtype=str, ", "")),
        ("ignore conflict", ref.replace('if table.duplicated(["reader", "day"]).any():\n        raise ValueError("conflict")',
                                        'table = table.drop_duplicates(["reader", "day"])')),
        ("bool in passed", ref.replace("(values >= GOALS).astype(int)", "(values >= GOALS)")),
        ("missing lone cr", ref.replace('if "\\r" in normalized:\n        raise ValueError("lone cr")',
                                        'normalized = normalized.replace("\\r", "\\n")')),
    ]
    for label, code in mistakes:
        bad = lab_sandbox.grade_python("m26_pandas", code, mode="test")
        need(not bad["passed"] and bad["reason"] in ("wrong", "runtime"),
             f"m26_pandas mistake '{label}' not caught: {bad}")
    print("PASS sandbox NumPy/pandas: 18/18, report.py parity, 4 mistakes caught")


def check_native_suites():
    c_ref = _extract_block("answers/P1-c.md", "c")
    cpp_ref = _extract_block("answers/P3-native.md", "cpp")
    rs_ref = _extract_block("answers/P3-native.md", "rust")

    r_c = lab_sandbox.grade_c11(c_ref, mode="test")
    need(r_c["passed"] and r_c["passedCount"] == r_c["total"] == 125, f"C11 failed: {r_c}")
    r_c_single = lab_sandbox.grade_c11(c_ref, "'BOOK K1 2\\nBOOK A 1\\n'", "run")
    need(r_c_single["passed"] and "OK 2 3" in r_c_single["actual"], f"C11 run failed: {r_c_single}")

    r_cpp = lab_sandbox.grade_cpp17(cpp_ref, mode="test")
    need(r_cpp["passed"] and r_cpp["passedCount"] == r_cpp["total"] == 80, f"C++17 failed: {r_cpp}")
    r_cpp_single = lab_sandbox.grade_cpp17(cpp_ref, '"9 4 - 1 -"', "run")
    need(r_cpp_single["passed"] and "4" in r_cpp_single["actual"], f"C++17 run failed: {r_cpp_single}")

    r_rs = lab_sandbox.grade_rust2021(rs_ref, mode="test")
    need(r_rs["passed"] and r_rs["passedCount"] == r_rs["total"] == 80, f"Rust failed: {r_rs}")
    r_rs_single = lab_sandbox.grade_rust2021(rs_ref, '"9 4 1 - -"', "run")
    need(r_rs_single["passed"] and "6" in r_rs_single["actual"], f"Rust run failed: {r_rs_single}")

    # Compile diagnostics with line numbers (syntax & warnings-as-errors)
    for fn, bad_code, desc in [
        (lab_sandbox.grade_c11, "int main(void) {\n  int unused = 1;\n  return 0;\n}\n", "C11 -Werror"),
        (lab_sandbox.grade_cpp17, "int main() {\n  int unused = 1;\n  return 0;\n}\n", "C++17 -Werror"),
        (lab_sandbox.grade_rust2021, "fn main() {\n    let unused = 1;\n}\n", "Rust -D warnings"),
    ]:
        res = fn(bad_code, mode="test")
        need(res["reason"] == "compile" and res["line"] == 2 and res["diagnostics"],
             f"{desc} compile diag failed: {res}")

    # Boundary mistakes: C11 (4), C++17 (3), Rust 2021 (3)
    for before, after in [
        ("i == 5 || !digit", "!digit"),
        ("n > 16", "n >= 16"),
        ("used != 0 || ", ""),
        ("count == 1000", "count == 1001"),
    ]:
        res = lab_sandbox.grade_c11(c_ref.replace(before, after, 1), mode="test")
        need(not res["passed"] and res["reason"] == "wrong", f"C11 mistake {after} missed: {res}")

    for before, after in [
        ('word == "+" ? right : -right', "right"),
        ("stack.size()==8", "stack.size()==9"),
        ("++count > 64", "++count > 65"),
    ]:
        res = lab_sandbox.grade_cpp17(cpp_ref.replace(before, after, 1), mode="test")
        need(not res["passed"] and res["reason"] == "wrong", f"C++17 mistake {after} missed: {res}")

    for before, after in [
        ("a - b", "b - a"),
        ("stack.len() == 8", "stack.len() == 9"),
        ("i >= 64", "i > 64"),
    ]:
        res = lab_sandbox.grade_rust2021(rs_ref.replace(before, after, 1), mode="test")
        need(not res["passed"] and res["reason"] == "wrong", f"Rust mistake {after} missed: {res}")

    print("PASS sandbox native: C11 125/125, C++17 80/80, Rust 2021 80/80, diagnostics & 10 mistakes")


def check_isolation():
    before_dirs = set(Path(tempfile.gettempdir()).glob("rl-sandbox-*"))

    # Infinite loops across all 4 languages
    t_py = lab_sandbox.grade_python("summarize", "def summarize(r):\n while True: pass\n", "1", "run")
    t_c = lab_sandbox.grade_c11("int main(void) { for (;;) {} }\n", "1", "run")
    t_cpp = lab_sandbox.grade_cpp17("int main() { for (;;) {} }\n", "1", "run")
    t_rs = lab_sandbox.grade_rust2021("fn main() { loop {} }\n", "1", "run")
    for label, res in (("py", t_py), ("c", t_c), ("cpp", t_cpp), ("rust", t_rs)):
        need(res["reason"] == "timeout", f"{label} loop did not timeout: {res}")

    # Output floods in Python & C11
    o_py = lab_sandbox.grade_python("summarize", "def summarize(r):\n print('x' * 5000)\n", "1", "run")
    o_c = lab_sandbox.grade_c11(
        '#include <stdio.h>\nint main(void) { for (int i = 0; i < 50000; ++i) putchar(\'x\'); return 0; }\n',
        "1", "run",
    )
    need(o_py["reason"] == "output", f"py flood failed: {o_py}")
    need(o_c["reason"] == "output", f"c flood failed: {o_c}")

    # Memory bombs in Python & C11
    m_py = lab_sandbox.grade_python("summarize", "def summarize(r):\n return bytearray(400 * 1024 * 1024)\n", "1", "run")
    m_c = lab_sandbox.grade_c11(
        "#include <stdlib.h>\n#include <string.h>\n"
        "int main(void) { size_t n = 200u * 1024u * 1024u; char *p = malloc(n); if (!p) return 9; memset(p, 1, n); return 0; }\n",
        "1", "run",
    )
    need(not m_py["passed"] and m_py["reason"] in ("limit", "runtime"), f"py OOM failed: {m_py}")
    need(not m_c["passed"] and m_c["reason"] in ("limit", "runtime", "wrong"), f"c OOM failed: {m_c}")

    # Network isolation against a dummy local listener
    accepted = []
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.bind(("127.0.0.1", 0))
    srv.listen(4)
    srv.settimeout(0.2)
    port = srv.getsockname()[1]
    stop = False

    def accept_loop():
        while not stop:
            try:
                conn, _ = srv.accept()
                accepted.append(conn)
                conn.close()
            except socket.timeout:
                continue
            except OSError:
                break

    th = Thread(target=accept_loop, daemon=True)
    th.start()
    try:
        net_py = lab_sandbox.grade_python(
            "summarize",
            f"import socket\ndef summarize(r):\n s = socket.socket()\n s.connect(('127.0.0.1', {port}))\n return 1,1,1\n",
            "1", "run",
        )
        need(not net_py["passed"], f"py network not blocked: {net_py}")
        need(not accepted, f"py audit hook let a connection through: {len(accepted)}")
        net_c = lab_sandbox.grade_c11(
            f"#include <arpa/inet.h>\n#include <sys/socket.h>\n#include <unistd.h>\n"
            f"int main(void) {{\n"
            f"  int fd = socket(AF_INET, SOCK_STREAM, 0);\n"
            f"  if (fd < 0) return 3;\n"
            f"  struct sockaddr_in a = {{0}}; a.sin_family = AF_INET; a.sin_port = htons({port});\n"
            f"  inet_pton(AF_INET, \"127.0.0.1\", &a.sin_addr);\n"
            f"  return connect(fd, (struct sockaddr *)&a, sizeof a) == 0 ? 0 : 4;\n"
            f"}}\n",
            "1", "run",
        )
        # Native code is only network-isolated where unprivileged user namespaces exist
        # (documented in 阅读器指南.md); CI containers often lack them.
        if lab_sandbox._has_netns():
            need(not net_c["passed"] and "exit 0" not in net_c["actual"], f"c network not blocked: {net_c}")
            need(not accepted, f"listener received unexpected connections: {len(accepted)}")
    finally:
        stop = True
        srv.close()
        th.join(timeout=1.0)

    # Filesystem isolation in Python (including symlinks and parent harness/result files)
    for target in ("/etc/passwd", "../README.md", "../_harness.py"):
        fs = lab_sandbox.grade_python("summarize", f"def summarize(r):\n return open({target!r}).read()\n", "1", "run")
        need(fs["reason"] == "security", f"py fs read {target} not blocked: {fs}")
    fs_write = lab_sandbox.grade_python(
        "summarize", "def summarize(r):\n open('../_result.json', 'w').write('x')\n return 1,1,1\n", "1", "run"
    )
    need(fs_write["reason"] == "security", f"py result tamper not blocked: {fs_write}")
    fs_link = lab_sandbox.grade_python(
        "summarize", "import os\ndef summarize(r):\n os.symlink('/etc/passwd', 'leak')\n return 1,1,1\n", "1", "run"
    )
    need(fs_link["reason"] == "security", f"py symlink not blocked: {fs_link}")

    # Native mode="test" infinite loops must deliver SIGXCPU -> timeout (not SIGKILL -> limit)
    t_c_test = lab_sandbox.grade_c11(
        "#include <stddef.h>\n"
        "int parse_book(const unsigned char *d, size_t n, char id[9], int *s) { (void)d;(void)n;(void)id;(void)s; for(;;){} }\n"
        "int main(void) { for (;;) {} }\n",
        mode="test",
    )
    t_cpp_test = lab_sandbox.grade_cpp17("int main() { for (;;) {} }\n", mode="test")
    need(t_c_test["reason"] == "timeout", f"c mode=test loop did not timeout: {t_c_test}")
    need(t_cpp_test["reason"] == "timeout", f"cpp mode=test loop did not timeout: {t_cpp_test}")

    after_dirs = set(Path(tempfile.gettempdir()).glob("rl-sandbox-*"))
    need(after_dirs == before_dirs, f"leftover tempdirs: {after_dirs - before_dirs}")
    print(f"PASS sandbox isolation: timeouts (4 langs), floods, OOM, netns={lab_sandbox._has_netns()}, fs-block, cleanup")


def check_http_security():
    token = "test-secret-token-for-sandbox-only"
    allowed_origin = "http://127.0.0.1:8765"
    srv = lab_sandbox.SandboxServer(("127.0.0.1", 0), token, (allowed_origin,))
    port = srv.server_port
    th = Thread(target=srv.serve_forever, daemon=True)
    th.start()
    try:
        def req(method, path, headers=None, body=None):
            conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
            conn.request(method, path, body=body, headers=headers or {})
            resp = conn.getresponse()
            data = resp.read()
            conn.close()
            return resp.status, data

        # Rejected cases
        need(req("GET", "/api/capabilities", {"X-Lab-Token": token})[0] == 403, "missing Origin allowed")
        need(req("GET", "/api/capabilities", {"Origin": "http://evil.example", "X-Lab-Token": token})[0] == 403, "evil Origin allowed")
        need(req("GET", "/api/capabilities", {"Origin": "null", "X-Lab-Token": token})[0] == 403, "null Origin allowed")
        need(req("GET", "/api/capabilities", {"Host": "evil.example", "Origin": allowed_origin, "X-Lab-Token": token})[0] == 403, "bad Host allowed")
        need(req("GET", "/api/capabilities", {"Origin": allowed_origin})[0] == 403, "missing token allowed")
        need(req("GET", "/api/capabilities", {"Origin": allowed_origin, "X-Lab-Token": "wrong"})[0] == 403, "wrong token allowed")
        need(req("POST", "/api/grade", {"Origin": allowed_origin, "X-Lab-Token": token, "Content-Type": "application/json"},
                 b"x" * (65 * 1024))[0] == 413, "oversized body allowed")

        # Allowed cases
        status, _ = req("OPTIONS", "/api/grade", {"Origin": allowed_origin})
        need(status == 204, f"OPTIONS failed: {status}")
        status, raw = req("GET", "/api/capabilities", {"Origin": allowed_origin, "X-Lab-Token": token})
        need(status == 200 and json.loads(raw)["python"] is True, f"capabilities failed: {status} {raw}")
        payload = json.dumps({
            "task": "p3_rust",
            "code": _extract_block("answers/P3-native.md", "rust"),
            "input": "",
            "mode": "test",
        }).encode("utf-8")
        status, raw = req("POST", "/api/grade", {
            "Origin": allowed_origin, "X-Lab-Token": token, "Content-Type": "application/json",
        }, payload)
        data = json.loads(raw)
        need(status == 200 and data["passed"] and data["passedCount"] == 80, f"POST grade failed: {status} {data}")
    finally:
        srv.shutdown()
        srv.server_close()
        th.join(timeout=1.0)
    print("PASS sandbox HTTP security: Origin/Host/Token/413/OPTIONS/POST")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--browser", action="store_true", help="Also run Playwright UI checks")
    args = parser.parse_args()
    check_python_suite()
    check_pandas_suite()
    check_native_suites()
    check_isolation()
    check_http_security()
    if args.browser:
        check_browser_ui()


def check_browser_ui():
    from http.server import ThreadingHTTPServer
    from unittest.mock import patch
    from playwright.sync_api import sync_playwright

    sys.path.insert(0, str(ROOT))
    import reader
    import reader_assets
    import study

    assets = reader_assets.load(ROOT / ".reader-cache")
    need(assets, "请先运行 python3 reader.py --prepare-offline")
    token = "browser-test-sandbox-token-only"
    with tempfile.TemporaryDirectory() as folder, \
            ThreadingHTTPServer(("127.0.0.1", 0), reader.Handler) as r_srv, \
            patch.object(reader.Handler, "vendor", assets), \
            patch.object(study, "LOG", Path(folder) / "test.jsonl"):
        base = f"http://localhost:{r_srv.server_port}/"
        origin = f"http://localhost:{r_srv.server_port}"
        s_srv = lab_sandbox.SandboxServer(("127.0.0.1", 0), token, (origin,))
        s_port = s_srv.server_port
        t_r = Thread(target=r_srv.serve_forever, daemon=True)
        t_s = Thread(target=s_srv.serve_forever, daemon=True)
        t_r.start()
        t_s.start()
        try:
            with sync_playwright() as driver:
                browser = driver.chromium.launch(executable_path=shutil.which("chromium"))
                ctx = browser.new_context(service_workers="block")
                ctx.set_default_timeout(15000)
                page = ctx.new_page()
                errors = []
                page.on("pageerror", lambda e: errors.append(str(e)))
                page.goto(base)
                page.wait_for_function("() => Boolean(treeData)")

                # Verify launch buttons from P1-c.md, P3-native.md, M26.md
                for doc, label, wk, task in (
                    ("知识体系补全/P1-c.md", "在这里写 C11 解析程序并自测", "P1C", "p1_c"),
                    ("知识体系补全/P3-native.md", "在这里写 Rust 栈机并自测", "P3RS", "p3_rust"),
                    ("知识体系补全/P3-native.md", "在这里写 C++17 栈机并自测", "P3CPP", "p3_cpp"),
                    ("知识体系补全/M26.md", "用 NumPy / pandas 在沙箱复算", "DATA", "m26_pandas"),
                ):
                    page.evaluate("p => loadDoc(p)", doc)
                    page.get_by_role("button", name=label).click()
                    page.wait_for_selector(f'.lab-weeks [data-week="{wk}"][aria-pressed="true"]')
                    need(page.locator(f'.lab-tabs [data-method="{task}"][aria-pressed="true"]').count() == 1,
                         f"{label} did not open {task}")

                # Disconnected fallback must not write reviewBook
                page.evaluate("() => localStorage.removeItem('reading-library.review.v1')")
                page.locator("#lab-test").click()
                page.wait_for_function("() => document.querySelector('#lab-result').textContent.includes('未连接')")
                need(page.evaluate("() => reviewBook.collect(new Map(), [], reviewBook.today()).length") == 0,
                     "disconnected sandbox attempt polluted reviewBook")

                # Connect sandbox with session token; ensure token is never persisted in localStorage
                page.locator(".lab-sandbox summary").click()
                page.locator("#lab-sandbox-port").fill(str(s_port))
                page.locator("#lab-sandbox-token").fill(token)
                page.get_by_role("button", name="连接本机沙箱").click()
                page.wait_for_function("() => document.querySelector('#lab-sandbox-status').textContent.includes('已连接')")
                ls_dump = page.evaluate("() => JSON.stringify(localStorage)")
                need(token not in ls_dump, "sandbox token leaked to localStorage")

                # Run C11, C++17, Rust 2021, and NumPy/pandas tests
                page.evaluate("() => { window.attempts = []; window.addEventListener('lab-attempt', e => attempts.push(e.detail)); }")

                def run_test(wk, code, total):
                    page.locator(f'.lab-weeks [data-week="{wk}"]').click()
                    page.locator("#lab-code").fill(code)
                    cnt = page.evaluate("attempts.length")
                    page.locator("#lab-test").click()
                    page.wait_for_function("n => attempts.length > n", arg=cnt)
                    data = page.evaluate("attempts.at(-1)")
                    need(data["passed"] and data["passedCount"] == data["total"] == total, f"{wk} failed: {data}")
                    need(f"{total} 组全部通过" in page.locator("#lab-result").text_content(), f"{wk} UI text mismatch")

                run_test("DATA", pandas_reference_code(), 18)
                run_test("P1C", _extract_block("answers/P1-c.md", "c"), 125)
                run_test("P3CPP", _extract_block("answers/P3-native.md", "cpp"), 80)
                run_test("P3RS", _extract_block("answers/P3-native.md", "rust"), 80)

                # Compile diagnostics + line jump on C11
                page.locator('.lab-weeks [data-week="P1C"]').click()
                page.locator("#lab-code").fill("int main(void) {\n  int bad = 1;\n  return 0;\n}\n")
                cnt = page.evaluate("attempts.length")
                page.locator("#lab-test").click()
                page.wait_for_function("n => attempts.length > n", arg=cnt)
                need("编译失败" in page.locator("#lab-result").text_content(), "compile error label missing")
                need("查看编译诊断" in page.locator("#lab-result").text_content(), "compile diagnostics missing")
                page.get_by_role("button", name="查看第 2 行").click()

                # Full CPython mode on W1 with import math & except ... as
                page.locator("#lab-sandbox-prefer-py").check()
                page.locator('.lab-weeks [data-week="W1"]').click()
                page.locator("#lab-code").fill(
                    "import math\n"
                    "def summarize(raw):\n"
                    "    vals = []\n"
                    "    for s in raw.split(','):\n"
                    "        t = s.strip()\n"
                    "        try:\n"
                    "            if not (1 <= len(t) <= 9 and t.isascii() and t.isdecimal()): raise ValueError('bad')\n"
                    "            vals.append(int(t))\n"
                    "        except ValueError as e:\n"
                    "            raise ValueError(str(e).upper())\n"
                    "        finally:\n"
                    "            _ = math.isfinite(1.0)\n"
                    "    return len(vals), sum(vals), max(vals)\n"
                )
                cnt = page.evaluate("attempts.length")
                page.locator("#lab-test").click()
                page.wait_for_function("n => attempts.length > n", arg=cnt)
                w1_data = page.evaluate("attempts.at(-1)")
                need(w1_data["passed"] and w1_data["passedCount"] == 24, f"W1 full CPython failed: {w1_data}")

                # Narrow viewports with all 11 pills
                need(page.locator(".lab-weeks [data-week]").count() == 11, "expected 11 lab track pills")
                for width in (320, 390):
                    page.set_viewport_size({"width": width, "height": 860})
                    need(page.locator("main").evaluate("el => el.scrollWidth <= el.clientWidth + 1"),
                         f"overflow at width {width}")
                page.set_viewport_size({"width": 1280, "height": 860})

                # Disconnect cleanly
                page.get_by_role("button", name="断开连接").click()
                need("已断开" in page.locator("#lab-sandbox-status").text_content(), "disconnect status missing")
                need(page.locator("#lab-sandbox-disconnect").is_hidden(), "disconnect button still visible")
                need(not errors, f"page errors: {errors}")
                need(not study.LOG.exists(), "sandbox test touched study log")
                browser.close()
        finally:
            s_srv.shutdown()
            s_srv.server_close()
            r_srv.shutdown()
            t_s.join(timeout=1.0)
            t_r.join(timeout=1.0)
    print("PASS sandbox browser UI: P1-c/P3-native/M26 pandas launch, token safety, 125/80/80/18, full CPython, compile diag, narrow")


if __name__ == "__main__":
    main()
