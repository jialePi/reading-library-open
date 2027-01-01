#!/usr/bin/env python3
"""Opt-in isolated local sandbox for Python, NumPy/pandas, C11, C++17 and Rust 2021.

Only executes explicitly submitted local practice code when invoked directly
or via the loopback, origin-checked, token-authenticated --serve mode.
"""

import argparse
import ast
from dataclasses import dataclass
import functools
import hmac
import http.server
import json
import os
from pathlib import Path
import re
import resource
import secrets
import selectors
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
import urllib.parse

MAX_CODE_BYTES = 32 * 1024
MAX_INPUT_CHARS = 2048
MAX_REQUEST_BYTES = 64 * 1024
MAX_DIAGNOSTICS_CHARS = 4000
MAX_USER_STDOUT_CHARS = 4096
DEFAULT_ALLOW_ORIGINS = ("http://127.0.0.1:8765", "http://localhost:8765")

PYTHON_TASKS = {
    "summarize", "first_peak",
    "snapshot", "counts",
    "brute_nonempty", "max_nonempty",
    "equal_range", "batch",
    "parse_minutes", "parse_peaks",
    "brute_routes", "shortest_routes",
    "summarize_activity", "m26_pandas",
}
NATIVE_TASKS = {"p1_c", "p3_cpp", "p3_rust"}
ALL_TASKS = PYTHON_TASKS | NATIVE_TASKS

C_FLAGS = ("-std=c11", "-Wall", "-Wextra", "-Werror", "-pedantic")
CPP_FLAGS = ("-std=c++17", "-Wall", "-Wextra", "-Werror", "-pedantic")
RUST_FLAGS = ("--edition=2021", "-D", "warnings")

TASK_SIGNATURES = {
    "summarize": "summarize(raw)",
    "first_peak": "first_peak(raw)",
    "snapshot": "snapshot(rows)",
    "counts": "counts(n)",
    "brute_nonempty": "brute_nonempty(values)",
    "max_nonempty": "max_nonempty(values)",
    "equal_range": "equal_range(a, x)",
    "batch": "batch(initial, arrivals, capacity, quota)",
    "parse_minutes": "parse_minutes(text)",
    "parse_peaks": "parse_peaks(text)",
    "brute_routes": "brute_routes(graph)",
    "shortest_routes": "shortest_routes(graph)",
    "summarize_activity": "summarize_activity(text)",
    "m26_pandas": "summarize_with_pandas(text)",
}

# Exact P1-c M01 / M13 test contract matching knowledge-base/tools/check_p1_c.py.
P1_GOOD = b"BOOK K1 2\n"
P1_LONG = b"BOOK A1234567 9\n"
P1_RULE = re.compile(rb"BOOK ([A-Z][A-Z0-9]{0,7}) ([1-9])\n")

P1_DRIVER = r"""
#include <stdio.h>
#include <string.h>

struct sample {
    unsigned char data[32];
    size_t n;
    char name[9];
    int seats;
};
static const struct sample cases[] = {
CASES
};

int main(void)
{
    for (size_t i = 0; i < sizeof cases / sizeof cases[0]; ++i) {
        const struct sample *p = &cases[i];
        char id[9];
        memset(id, '#', sizeof id);
        int seats = -1;
        int ok = parse_book(p->data, p->n, id, &seats);
        int valid = p->seats != 0;
        if (ok != valid || seats != (valid ? p->seats : -1)
                || (valid ? memcmp(id, p->name, strlen(p->name) + 1) != 0
                          : memcmp(id, "#########", 9) != 0)) {
            fprintf(stderr, "%zu", i);
            return 1;
        }
    }
    return 0;
}
"""


@dataclass(frozen=True)
class Policy:
    cpu_seconds: int = 3
    wall_seconds: float = 3.0
    memory_mb: int | None = 256
    fsize_mb: int = 1
    nofile: int = 64
    max_stdout: int = 16 * 1024
    max_stderr: int = 16 * 1024
    netns: bool = False


@dataclass
class RunResult:
    returncode: int | None
    stdout: bytes
    stderr: bytes
    timed_out: bool = False
    output_exceeded: bool = False
    signal_num: int | None = None


@functools.lru_cache(maxsize=1)
def _has_netns() -> bool:
    if not shutil.which("unshare"):
        return False
    try:
        res = subprocess.run(
            ["unshare", "-Urn", "true"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=2,
        )
        return res.returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


@functools.lru_cache(maxsize=1)
def _toolchain() -> dict[str, str | None]:
    return {
        "python": sys.executable,
        "cc": shutil.which("cc") or shutil.which("gcc") or shutil.which("clang"),
        "cpp": shutil.which("c++") or shutil.which("g++") or shutil.which("clang++"),
        "rustc": shutil.which("rustc"),
    }


@functools.lru_cache(maxsize=1)
def _has_data_libs() -> bool:
    try:
        res = subprocess.run(
            [sys.executable, "-I", "-c", "import numpy, pandas"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=5,
        )
        return res.returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def capabilities() -> dict:
    tools = _toolchain()
    return {
        "python": True,
        "numpy_pandas": _has_data_libs(),
        "c11": bool(tools["cc"]),
        "cpp17": bool(tools["cpp"]),
        "rust2021": bool(tools["rustc"]),
        "isolation": {
            "netns": _has_netns(),
            "rlimit": hasattr(resource, "setrlimit"),
            "audit": True,
        },
        "tasks": sorted(ALL_TASKS),
    }


def _clean_env(tmp_dir: Path) -> dict[str, str]:
    dirs = ["/usr/local/bin", "/usr/bin", "/bin"]
    for tool in _toolchain().values():
        if tool:
            parent = str(Path(tool).resolve().parent)
            if parent not in dirs:
                dirs.append(parent)
            raw_parent = str(Path(tool).parent)
            if raw_parent not in dirs:
                dirs.append(raw_parent)
    return {
        "PATH": os.pathsep.join(dirs),
        "HOME": str(tmp_dir),
        "TMPDIR": str(tmp_dir),
        "LANG": "C.UTF-8",
        "LC_ALL": "C.UTF-8",
        "OPENBLAS_NUM_THREADS": "1",
        "OMP_NUM_THREADS": "1",
        "NUMEXPR_NUM_THREADS": "1",
        "MKL_NUM_THREADS": "1",
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONNOUSERSITE": "1",
    }


def _set_limit(name: str, value: int, hard_value: int | None = None) -> None:
    lim = getattr(resource, name, None)
    if lim is None:
        return
    try:
        _, hard = resource.getrlimit(lim)
        soft_target = value if hard == resource.RLIM_INFINITY else min(value, hard)
        hv = value if hard_value is None else hard_value
        hard_target = hv if hard == resource.RLIM_INFINITY else min(hv, hard)
        resource.setrlimit(lim, (soft_target, max(soft_target, hard_target)))
    except (ValueError, OSError):
        pass


def _make_preexec(policy: Policy):
    def _apply():
        _set_limit("RLIMIT_CORE", 0)
        _set_limit("RLIMIT_CPU", policy.cpu_seconds, policy.cpu_seconds + 1)
        _set_limit("RLIMIT_FSIZE", policy.fsize_mb * 1024 * 1024)
        _set_limit("RLIMIT_NOFILE", policy.nofile)
        if policy.memory_mb is not None:
            _set_limit("RLIMIT_AS", policy.memory_mb * 1024 * 1024)

    return _apply


def _kill_group(proc: subprocess.Popen) -> None:
    try:
        os.killpg(proc.pid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError, OSError):
        try:
            proc.kill()
        except OSError:
            pass
    try:
        proc.wait(timeout=1.0)
    except subprocess.TimeoutExpired:
        pass


def run_bounded(
    cmd: list[str],
    cwd: Path,
    env: dict[str, str],
    policy: Policy,
    stdin_bytes: bytes = b"",
    fail_on_output_cap: bool = True,
) -> RunResult:
    full_cmd = ["unshare", "-Urn", "--", *cmd] if policy.netns and _has_netns() else cmd
    proc = subprocess.Popen(
        full_cmd,
        cwd=str(cwd),
        env=env,
        stdin=subprocess.PIPE if stdin_bytes else subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        start_new_session=True,
        preexec_fn=_make_preexec(policy),
    )
    deadline = time.monotonic() + policy.wall_seconds
    sel = selectors.DefaultSelector()
    out_buf = bytearray()
    err_buf = bytearray()
    timed_out = False
    output_exceeded = False
    stdin_view = memoryview(stdin_bytes)
    stdin_pos = 0

    try:
        assert proc.stdout is not None and proc.stderr is not None
        os.set_blocking(proc.stdout.fileno(), False)
        os.set_blocking(proc.stderr.fileno(), False)
        sel.register(proc.stdout, selectors.EVENT_READ, "stdout")
        sel.register(proc.stderr, selectors.EVENT_READ, "stderr")
        if proc.stdin is not None:
            os.set_blocking(proc.stdin.fileno(), False)
            sel.register(proc.stdin, selectors.EVENT_WRITE, "stdin")

        while sel.get_map():
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                timed_out = True
                _kill_group(proc)
                break
            events = sel.select(timeout=min(remaining, 0.1))
            for key, _ in events:
                tag = key.data
                if tag == "stdin":
                    try:
                        if stdin_pos >= len(stdin_view):
                            sel.unregister(key.fileobj)
                            key.fileobj.close()
                            continue
                        written = os.write(key.fd, stdin_view[stdin_pos:stdin_pos + 16384])
                        stdin_pos += written
                        if stdin_pos >= len(stdin_view):
                            sel.unregister(key.fileobj)
                            key.fileobj.close()
                    except BlockingIOError:
                        continue
                    except OSError:
                        sel.unregister(key.fileobj)
                        try:
                            key.fileobj.close()
                        except OSError:
                            pass
                else:
                    try:
                        chunk = os.read(key.fd, 8192)
                    except BlockingIOError:
                        continue
                    except OSError:
                        chunk = b""
                    if not chunk:
                        sel.unregister(key.fileobj)
                        continue
                    if tag == "stdout":
                        if len(out_buf) + len(chunk) > policy.max_stdout:
                            out_buf.extend(chunk[:max(0, policy.max_stdout - len(out_buf))])
                            if fail_on_output_cap:
                                output_exceeded = True
                                _kill_group(proc)
                                break
                        else:
                            out_buf.extend(chunk)
                    else:
                        if len(err_buf) + len(chunk) > policy.max_stderr:
                            err_buf.extend(chunk[:max(0, policy.max_stderr - len(err_buf))])
                            if fail_on_output_cap:
                                output_exceeded = True
                                _kill_group(proc)
                                break
                        else:
                            err_buf.extend(chunk)
            if output_exceeded:
                break
        if not timed_out and not output_exceeded:
            try:
                proc.wait(timeout=max(0.05, deadline - time.monotonic()))
            except subprocess.TimeoutExpired:
                timed_out = True
                _kill_group(proc)
    finally:
        sel.close()
        for stream in (proc.stdin, proc.stdout, proc.stderr):
            if stream is not None:
                try:
                    stream.close()
                except OSError:
                    pass
        if proc.poll() is None:
            _kill_group(proc)

    rc = proc.returncode
    sig = -rc if (rc is not None and rc < 0) else None
    return RunResult(
        returncode=rc,
        stdout=bytes(out_buf),
        stderr=bytes(err_buf),
        timed_out=timed_out,
        output_exceeded=output_exceeded,
        signal_num=sig,
    )


def _isolation_info(netns: bool, audit: bool) -> dict:
    return {
        "netns": bool(netns and _has_netns()),
        "rlimit": hasattr(resource, "setrlimit"),
        "audit": audit,
        "tmpdir_cleaned": True,
    }


def _failure(reason: str, actual: str, message: str, *, expected: str = "", line: int = 0,
               stdout: str = "", diagnostics: str = "", input_text: str = "",
               running: bool = False, passed_count: int = 0, total: int = 1,
               isolation: dict | None = None) -> dict:
    return {
        "passed": False,
        "reason": reason,
        "actual": actual,
        "expected": expected,
        "line": line,
        "stdout": stdout,
        "diagnostics": diagnostics,
        "message": message,
        "input": input_text,
        "running": running,
        "passedCount": passed_count,
        "total": total,
        "isolation": isolation or _isolation_info(True, False),
    }


def _success(actual: str, expected: str, *, mode: str, stdout: str = "",
             input_text: str = "", total: int = 1, isolation: dict | None = None) -> dict:
    return {
        "passed": True,
        "reason": "ok",
        "actual": actual,
        "expected": expected,
        "line": 0,
        "stdout": stdout,
        "diagnostics": "",
        "message": "",
        "input": input_text,
        "running": mode == "run",
        "passedCount": total if mode == "test" else 1,
        "total": total,
        "isolation": isolation or _isolation_info(True, False),
    }


# Embedded CPython harness executed inside TemporaryDirectory with -I and audit hook.
PYTHON_HARNESS = r'''
import ast
import bisect
import collections
import contextlib
import copy
import csv
import dataclasses
import datetime
import decimal
import enum
import fractions
import functools
import heapq
import io
import itertools
import json
import math
import operator
import os
import posixpath
import random
import re
import string
import sys
import time
import traceback
import typing

job = json.loads(sys.stdin.read())
TASK = job["task"]
CODE = job["code"]
RAW_INPUT = job["input"]
MODE = job["mode"]
ALLOW_DATA = job["allow_data"]
RESULT_PATH = job["result_path"]
SANDBOX_REAL = os.path.realpath(job["sandbox_dir"])
MAX_STDOUT = 4096

# Pre-import optional data libraries and warm lazy submodules before arming the hook.
if ALLOW_DATA:
    import numpy as np
    import pandas as pd
    _warm = pd.read_csv(
        io.StringIO("reader\tday\tdone\n01\t1\t0\n01\t2\t?\n"),
        sep="\t", encoding="utf-8", dtype=str, keep_default_na=False, na_filter=False,
    ).drop_duplicates().copy()
    _warm.duplicated(["reader", "day"]).any()
    _warm["done"] = _warm["done"].replace("?", pd.NA).astype("Int64")
    for _, _s in _warm.groupby("reader", sort=True)["done"]:
        int(_s.size); int(_s.count()); int(_s.sum()); float(_s.mean()) if _s.count() else None
    _grid = _warm.pivot(index="reader", columns="day", values="done")
    _grid = _grid.reindex(index=["01"], columns=["1", "2", "3"])
    _vals = _grid.to_numpy(dtype=float, na_value=np.nan)
    _goals = np.array([[[2, 10, 8]], [[5, 12, 6]]])
    np.where(np.isnan(_vals), None, (_vals >= _goals).astype(int)).tolist()
    del _warm, _grid, _vals, _goals, _s

sys.setrecursionlimit(500)
sys.set_int_max_str_digits(4300)

VALID_W1 = [
    ("0", (1, 0, 0), 1),
    ("1,\t2", (2, 3, 2), 2),
    ("\u300003\t,2\u00a0,3", (3, 8, 3), 1),
    ("0, 0", (2, 0, 0), 1),
    ("10, 0, 25", (3, 35, 25), 3),
    (" 02, 7,7,1 ", (4, 17, 7), 2),
    ("999999999,000000001", (2, 1000000000, 999999999), 1),
]
INVALID_W1 = [
    "", "  ", ",1", "1,", "1,,2", "1, ,2", "2,5,bad", "1 2", "1\t2", "1,\t,2", "-1",
    "+3", "1.5", "1_0", "\uff12", "0000000000", "1000000000",
]
TASK_EXAMPLES = {
    "summarize": "10, 0, 25",
    "first_peak": "2, 9, 9",
    "snapshot": "[[1], [2, 3]]",
    "counts": "5",
    "brute_nonempty": "[2, -5, 4, 3]",
    "max_nonempty": "[-3, -1, -2]",
    "equal_range": "[1, 2, 2, 2, 5], 2",
    "batch": '["A", "B"], ["C", "D"], 2, 1',
    "parse_minutes": "'subject\\tminutes\\nMath\\t20\\n'",
    "parse_peaks": "'subject\\tminutes\\nMath\\t20\\nMath\\t5\\n'",
    "brute_routes": "[[1, 2], [3], [3], []]",
    "shortest_routes": "[[2, 1], [4], [3, 4], [4], []]",
    "summarize_activity": "'reader\\tday\\tdone\\n01\\t1\\t0\\n'",
    "m26_pandas": "'reader\\tday\\tdone\\n01\\t1\\t0\\n'",
}
TASK_FUNC = {
    "m26_pandas": "summarize_with_pandas",
}


class OutputLimitError(Exception):
    pass


class InputError(Exception):
    pass


class CappedWriter(io.TextIOBase):
    def __init__(self, limit):
        self.limit = limit
        self.chunks = []
        self.size = 0

    def writable(self):
        return True

    def write(self, s):
        if not isinstance(s, str):
            s = str(s)
        if self.size + len(s) > self.limit:
            raise OutputLimitError(f"打印输出超过 {self.limit} 个字符")
        self.chunks.append(s)
        self.size += len(s)
        return len(s)

    def getvalue(self):
        return "".join(self.chunks)


def _inside_sandbox(raw_path):
    if isinstance(raw_path, int):
        return False
    try:
        if isinstance(raw_path, bytes):
            raw_path = raw_path.decode("utf-8", errors="surrogateescape")
        elif not isinstance(raw_path, str):
            raw_path = os.fspath(raw_path)
            if isinstance(raw_path, bytes):
                raw_path = raw_path.decode("utf-8", errors="surrogateescape")
    except Exception:
        return False
    if "\x00" in raw_path:
        return False
    if posixpath.isabs(raw_path):
        candidate = raw_path
    else:
        candidate = os.path.join(SANDBOX_REAL, raw_path)
    try:
        resolved = os.path.realpath(candidate)
    except Exception:
        return False
    return resolved == SANDBOX_REAL or resolved.startswith(SANDBOX_REAL + "/")


def _make_guard():
    state = {"armed": False, "in_hook": False, "blocked": None}
    net_prefixes = (
        "socket.", "urllib.", "http.client.", "ftplib.",
        "smtplib.", "imaplib.", "poplib.", "telnetlib.",
    )
    proc_events = {
        "subprocess.Popen", "os.system", "os.posix_spawn", "os.fork",
        "os.exec", "os.kill", "os.killpg", "ctypes.dlopen", "ctypes.dlsym",
        "webbrowser.open", "sys.addaudithook",
    }
    link_events = {"os.symlink", "os.link"}
    fs_single = {
        "open", "os.listdir", "os.scandir", "os.stat", "os.lstat",
        "os.remove", "os.unlink", "os.rmdir", "os.mkdir",
        "os.chmod", "os.chown", "os.truncate", "os.chdir",
    }
    fs_pair = {"os.rename", "os.replace"}

    def hook(event, args):
        if not state["armed"] or state["in_hook"]:
            return
        state["in_hook"] = True
        try:
            if event.startswith(net_prefixes):
                msg = "沙箱已禁止网络访问"
                state["blocked"] = msg
                raise PermissionError(msg)
            if event in proc_events:
                msg = "沙箱已禁止启动子进程或加载动态库"
                state["blocked"] = msg
                raise PermissionError(msg)
            if event in link_events:
                msg = "沙箱已禁止创建符号链接或硬链接"
                state["blocked"] = msg
                raise PermissionError(msg)
            if event in fs_single:
                if not args or not _inside_sandbox(args[0]):
                    msg = "沙箱已禁止访问工作目录外的文件"
                    state["blocked"] = msg
                    raise PermissionError(msg)
            elif event in fs_pair:
                if len(args) < 2 or not _inside_sandbox(args[0]) or not _inside_sandbox(args[1]):
                    msg = "沙箱已禁止访问工作目录外的文件"
                    state["blocked"] = msg
                    raise PermissionError(msg)
        finally:
            state["in_hook"] = False

    sys.addaudithook(hook)
    return state


GUARD = _make_guard()


def is_strict_int(v):
    return type(v) is int


def is_int_list(v):
    return type(v) is list and all(type(x) is int for x in v)


def is_str_list(v):
    return type(v) is list and all(type(x) is str for x in v)


def is_forward_dag(g):
    if type(g) is not list or not g:
        return False
    n = len(g)
    for u, nbrs in enumerate(g):
        if type(nbrs) is not list:
            return False
        seen = set()
        for v in nbrs:
            if type(v) is not int or v <= u or v >= n or v in seen:
                return False
            seen.add(v)
    return True


def expected_w1(raw, task):
    parts = raw.split(",")
    vals = []
    for p in parts:
        t = p.strip()
        if not (1 <= len(t) <= 9 and t.isascii() and t.isdecimal()):
            return "ValueError"
        vals.append(int(t))
    if task == "summarize":
        return (len(vals), sum(vals), max(vals))
    best = max(vals)
    return vals.index(best) + 1


def expected_g1(text, peaks):
    if not text:
        return ("ValueError", 1)
    lines = text.replace("\r\n", "\n").split("\n")
    if text.endswith("\n"):
        lines.pop()
    if lines[0] != "subject\tminutes":
        return ("ValueError", 1)
    if len(lines) == 1:
        return ("ValueError", 2)
    count = total = 0
    groups = {}
    for idx, raw in enumerate(lines[1:], start=2):
        if "\r" in raw:
            return ("ValueError", idx)
        fields = raw.split("\t")
        if len(fields) != 2:
            return ("ValueError", idx)
        name, token = fields[0].strip(), fields[1].strip()
        if not name or not (1 <= len(token) <= 9 and token.isascii() and token.isdecimal()):
            return ("ValueError", idx)
        minutes = int(token)
        count += 1
        total += minutes
        prev = groups.get(name, 0)
        groups[name] = max(prev, minutes) if peaks else prev + minutes
    return (count, total, groups)


def expected_g3(graph):
    n = len(graph)
    dist = [n] * n
    ways = [0] * n
    dist[0] = 0
    ways[0] = 1
    for u in range(n):
        if dist[u] == n:
            continue
        for v in graph[u]:
            cand = dist[u] + 1
            if cand < dist[v]:
                dist[v] = cand
                ways[v] = ways[u]
            elif cand == dist[v]:
                ways[v] += ways[u]
    return (-1, 0) if dist[-1] == n else (dist[-1], ways[-1])


def expected_m26(text):
    normalized = text.replace("\r\n", "\n")
    if "\r" in normalized:
        return "ValueError"
    body = normalized[:-1] if normalized.endswith("\n") else normalized
    lines = body.split("\n")
    if lines[0] != "reader\tday\tdone" or len(lines) == 1:
        return "ValueError"
    pat = re.compile(r"^([0-9]{1,3})\t([123])\t(0|[1-9][0-9]?|\?)$")
    records = {}
    readers = set()
    for line in lines[1:]:
        m = pat.match(line)
        if not m:
            return "ValueError"
        reader, day, val_raw = m.group(1), int(m.group(2)), m.group(3)
        value = None if val_raw == "?" else int(val_raw)
        key = (reader, day)
        if key in records and records[key] != value:
            return "ValueError"
        records[key] = value
        readers.add(reader)

    def stats(values):
        known = [v for v in values if v is not None]
        total = sum(known)
        return {"seen": len(values), "known": len(known), "total": total,
                "mean": float(total / len(known)) if known else None}

    rows, grid = [], []
    for reader in sorted(readers):
        present, row_vals = [], []
        for day in (1, 2, 3):
            key = (reader, day)
            if key in records:
                present.append(records[key])
                row_vals.append(records[key])
            else:
                row_vals.append(None)
        rows.append({"reader": reader, **stats(present)})
        grid.append(row_vals)
    goals = ((2, 10, 8), (5, 12, 6))
    passed = [
        [[None if v is None else (1 if v >= target else 0)
          for v, target in zip(row, g)] for row in grid]
        for g in goals
    ]
    return {"rows": rows, "overall": stats(list(records.values())), "passed": passed}


def expected_for(task, args):
    if task in ("summarize", "first_peak"):
        return expected_w1(args[0], task)
    if task == "snapshot":
        return [row[:] for row in args[0]]
    if task == "counts":
        n = args[0]
        cap = 1
        moved = 0
        while cap < n:
            moved += cap
            cap *= 2
        return (n, n * n, moved)
    if task in ("brute_nonempty", "max_nonempty"):
        vals = args[0]
        if not vals:
            return "ValueError"
        best = cur = vals[0]
        for v in vals[1:]:
            cur = max(v, cur + v)
            best = max(best, cur)
        return best
    if task == "equal_range":
        return (bisect.bisect_left(args[0], args[1]), bisect.bisect_right(args[0], args[1]))
    if task == "batch":
        initial, arrivals, capacity, quota = args
        if capacity < 1 or quota < 0 or len(initial) > capacity:
            return "ValueError"
        free = capacity - max(0, len(initial) - quota)
        return (initial + arrivals[:free], arrivals[free:])
    if task in ("parse_minutes", "parse_peaks"):
        return expected_g1(args[0], task == "parse_peaks")
    if task in ("brute_routes", "shortest_routes"):
        return expected_g3(args[0])
    if task in ("summarize_activity", "m26_pandas"):
        return expected_m26(args[0])


def strict_matches(actual, expected, field=None):
    if expected is None:
        return actual is None
    if type(expected) is int:
        return type(actual) is int and actual == expected
    if type(expected) is float:
        if field == "mean" and type(actual) in (int, float) and math.isfinite(float(actual)):
            return math.isclose(float(actual), expected, rel_tol=1e-12, abs_tol=1e-12)
        return type(actual) is float and actual == expected
    if type(expected) is str:
        return type(actual) is str and actual == expected
    if type(expected) is list:
        return (type(actual) is list and len(actual) == len(expected)
                and all(strict_matches(a, b) for a, b in zip(actual, expected)))
    if type(expected) is tuple:
        return (type(actual) is tuple and len(actual) == len(expected)
                and all(strict_matches(a, b) for a, b in zip(actual, expected)))
    if type(expected) is dict:
        if type(actual) is not dict or actual.keys() != expected.keys():
            return False
        if not all(type(k) is str for k in actual.keys()):
            return False
        return all(strict_matches(actual[k], expected[k], k) for k in expected)
    return False


def format_expected(expected):
    if expected == "ValueError":
        return "ValueError"
    if type(expected) is tuple and len(expected) == 2 and expected[0] == "ValueError":
        return f"ValueError (line {expected[1]})"
    return repr(expected)


def parse_args(task, raw):
    if task in ("summarize", "first_peak"):
        return [raw], json.dumps(raw, ensure_ascii=False)
    if not raw.strip():
        raise InputError(f"请输入测试参数。例如 {TASK_EXAMPLES[task]}。")
    try:
        node = ast.parse(raw.strip(), mode="eval").body
        # Support Python literal multiplication for W2 snapshot e.g. [[4]] * 2
        if (task == "snapshot" and isinstance(node, ast.BinOp)
                and isinstance(node.op, ast.Mult)):
            left = ast.literal_eval(node.left)
            right = ast.literal_eval(node.right)
            if type(left) is list and type(right) is int and 0 <= right <= 10:
                value = left * right
            else:
                raise ValueError("bad mult")
        elif task in ("equal_range", "batch"):
            if isinstance(node, ast.Tuple):
                value = tuple(ast.literal_eval(e) for e in node.elts)
            else:
                value = ast.literal_eval(node)
        else:
            value = ast.literal_eval(node)
    except Exception:
        raise InputError(f"测试输入格式不对。例如 {TASK_EXAMPLES[task]}。")
    single = task not in ("equal_range", "batch")
    if single:
        if type(value) is tuple:
            raise InputError(f"{task} 只需输入 1 个参数。例如 {TASK_EXAMPLES[task]}。")
        args = [value]
    else:
        args = list(value) if type(value) is tuple else [value]
        need_count = 2 if task == "equal_range" else 4
        if len(args) != need_count:
            raise InputError(f"{task} 需要 {need_count} 个参数。例如 {TASK_EXAMPLES[task]}。")
    if task == "snapshot":
        if type(args[0]) is not list or not all(is_int_list(r) for r in args[0]):
            raise InputError("snapshot 需要整数列表组成的列表。")
    elif task == "counts":
        if not is_strict_int(args[0]) or not (0 <= args[0] <= 1000000):
            raise InputError("counts 需要 0 到 1000000 的整数。")
    elif task in ("brute_nonempty", "max_nonempty"):
        if not is_int_list(args[0]):
            raise InputError(f"{task} 需要整数列表。")
    elif task == "equal_range":
        a, x = args
        if not is_int_list(a) or any(a[i - 1] > a[i] for i in range(1, len(a))) or not is_strict_int(x):
            raise InputError("equal_range 需要非降序整数列表和整数目标。")
    elif task == "batch":
        initial, arrivals, cap, quota = args
        if not is_str_list(initial) or not is_str_list(arrivals) or not is_strict_int(cap) or not is_strict_int(quota):
            raise InputError("batch 需要两个字符串列表和两个整数。")
    elif task in ("parse_minutes", "parse_peaks", "summarize_activity", "m26_pandas"):
        if type(args[0]) is not str:
            raise InputError(f"{task} 需要带引号的表格文本。")
    elif task in ("brute_routes", "shortest_routes"):
        if not is_forward_dag(args[0]):
            raise InputError(f"{task} 需要编号严格递增的邻接表。")
    return args, raw.strip()


def suite_cases(task):
    if task in ("summarize", "first_peak"):
        return [([r[0]], json.dumps(r[0], ensure_ascii=False)) for r in VALID_W1] + [
            ([raw], json.dumps(raw, ensure_ascii=False)) for raw in INVALID_W1
        ]
    if task == "snapshot":
        return snapshot_cases()
    if task == "counts":
        return [([n], str(n)) for n in (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 16, 17, 33)]
    if task in ("brute_nonempty", "max_nonempty"):
        out = [([[]], "[]")]
        for size in range(1, 6):
            for tup in itertools.product((-3, 0, 2), repeat=size):
                lst = list(tup)
                out.append(([lst], repr(lst)))
        for lst in ([-3, -1, -2], [2, -5, 4, 3]):
            out.append(([lst], repr(lst)))
        return out
    if task == "equal_range":
        out = []
        pool = (-1, 0, 2)
        targets = (-2, -1, 0, 1, 2, 3)
        for size in range(0, 6):
            for tup in itertools.combinations_with_replacement(pool, size):
                lst = list(tup)
                for x in targets:
                    out.append(([lst, x], f"{lst!r}, {x}"))
        return out
    if task == "batch":
        out = []
        initials = ([], ["A"], ["A", "B"], ["B", "A", "B"])
        arrivals_list = ([], ["D"], ["C", "D", "C", "E"])
        for cap in (1, 2, 3):
            for quota in (0, 1, 2, 3, 4):
                for init in initials:
                    for arr in arrivals_list:
                        args = [init[:], arr[:], cap, quota]
                        out.append((args, ", ".join(repr(a) for a in args)))
        for cap, quota in ((0, 1), (-1, 0), (2, -1)):
            args = [[], [], cap, quota]
            out.append((args, ", ".join(repr(a) for a in args)))
        return out
    if task in ("parse_minutes", "parse_peaks"):
        header = "subject\tminutes\n"
        sample = header + "Z\t05\nA\t0\n Z \t 3 \nz\t1"
        raws = [
            sample, "subject\tminutes\r\n数学\t0\r\n", header + "A\t999999999\nA\t1\n",
            header + "Math\t20\nMath\t5\n", "subject\tminutes\r\nMath\t20\r\nMath\t5\r\n",
            header + "Math\t20\nMath\t5", "subject\tminutes\rMath\t20\rMath\t5",
            header + "Math\t20\nMath\t5\r", header + "Math\t20\rMath\t5\n",
            "", "name\tminutes\nA\t7", header,
        ]
        for bad in ("", "A", "A\t3\t", " \t5", "A\t", "A\t-1", "A\t1.0",
                    "A\t1_0", "A\t+3", "A\t\uff19", "A\t0000000000"):
            raws.append(header + "B\t7\n" + bad + "\n")
        if task == "parse_peaks":
            raws.extend([header + "A\t1\nA\t2\nA\t2", header + "A\t1\nA\t2\nB\t-1"])
        return [([r], repr(r)) for r in raws]
    if task in ("brute_routes", "shortest_routes"):
        out = [([[[]]], "[[]]")]
        for n in range(2, 6):
            edges = [(u, v) for u in range(n) for v in range(u + 1, n)]
            for mask in range(1 << len(edges)):
                g = [[] for _ in range(n)]
                for bit, (u, v) in enumerate(edges):
                    if mask & (1 << bit):
                        g[u].append(v)
                out.append(([g], repr(g)))
        extra = [[2, 1], [3], [3], [5, 4], [6], [6], []]
        out.append(([extra], repr(extra)))
        return out
    if task in ("summarize_activity", "m26_pandas"):
        header = "reader\tday\tdone\n"
        sample = header + "01\t1\t0\n1\t1\t4\n01\t2\t12\n1\t2\t?\n01\t3\t6\n01\t2\t12\n1\t3\t12\n02\t1\t?\n"
        lines = sample[:-1].split("\n")
        reversed_s = "\r\n".join([lines[0], *reversed(lines[1:])])
        raws = [
            sample, reversed_s, header + "002\t3\t?\n002\t3\t?",
            header + "0\t3\t0\n0\t1\t5\n0\t2\t99\n", "", header,
            sample.replace("reader", "id"), sample.replace("\n", "\r"),
        ]
        for tail in ("01\t2\t0", "1\t2\t0", "01\t2", "", "7\t1\t100",
                     "7\t1\t-1", "7\t1\t2 ", "7\t1\t01", "7\t4\t1", "\uff17\t1\t2"):
            raws.append(sample + tail + "\n")
        return [([r], repr(r)) for r in raws]
    return []


def snapshot_cases():
    e, f = [], [4]
    return [
        ([[]], "[]"), ([[[]]], "[[]]"), ([[[1], [2, 3]]], "[[1], [2, 3]]"),
        ([[e, e, e]], "[[]] * 3"), ([[f, f]], "[[4]] * 2"), ([[[0], [0]]], "[[0], [0]]"),
    ]


def user_line(tb, fallback=0):
    line = fallback
    for frame in traceback.extract_tb(tb):
        if frame.filename == "<practice>":
            line = frame.lineno or line
    return line


def safe_repr(v):
    try:
        text = repr(v)
    except Exception:
        return type(v).__name__
    return text if len(text) <= 400 else text[:400] + "…"


def run_job():
    writer = CappedWriter(MAX_STDOUT)
    result = {
        "passed": False, "reason": "runtime", "actual": "", "expected": "",
        "line": 0, "stdout": "", "diagnostics": "", "message": "",
        "input": RAW_INPUT, "running": False, "passedCount": 0, "total": 1,
    }
    try:
        if MODE == "test":
            cases = snapshot_cases() if TASK == "snapshot" else suite_cases(TASK)
        else:
            try:
                cases = [parse_args(TASK, RAW_INPUT)]
            except InputError as err:
                result.update(reason="syntax", actual="InputError", line=0, message=str(err))
                return result
        result["total"] = len(cases)

        try:
            compiled = compile(CODE, "<practice>", "exec")
        except SyntaxError as err:
            result.update(
                reason="syntax",
                actual="SyntaxError",
                line=err.lineno or 0,
                message=f"语法错误：{err.msg}",
            )
            return result

        ns = {"__name__": "practice"}
        GUARD["armed"] = True
        with contextlib.redirect_stdout(writer):
            exec(compiled, ns)
            func_name = TASK_FUNC.get(TASK, TASK)
            func = ns.get(func_name)
            if not callable(func):
                result.update(
                    reason="missing",
                    actual="MissingFunction",
                    message=f"没有找到函数 {TASK_SIGNATURES[TASK]}。",
                )
                return result

            passed_count = 0
            for args, label in cases:
                exp = expected_for(TASK, args)
                call_args = copy.deepcopy(args)
                before = copy.deepcopy(call_args)
                result["input"] = label
                result["expected"] = format_expected(exp)
                result["running"] = True
                try:
                    actual = func(*call_args)
                except OutputLimitError:
                    raise
                except PermissionError:
                    if GUARD["blocked"]:
                        raise
                    actual_exc = sys.exc_info()[1]
                    if exp == "ValueError" or (type(exp) is tuple and exp[0] == "ValueError"):
                        result.update(
                            reason="wrong", actual=type(actual_exc).__name__,
                            line=user_line(actual_exc.__traceback__),
                            message=f"应抛出 ValueError，实际抛出 {type(actual_exc).__name__}。",
                            passedCount=passed_count,
                        )
                        return result
                    raise
                except Exception as exc:
                    if exp == "ValueError":
                        if isinstance(exc, ValueError):
                            if call_args != before:
                                result.update(
                                    reason="wrong", actual="MutatedInput",
                                    message="函数修改了传入的参数。",
                                    passedCount=passed_count,
                                )
                                return result
                            passed_count += 1
                            continue
                        result.update(
                            reason="wrong", actual=type(exc).__name__,
                            line=user_line(exc.__traceback__),
                            message=f"应抛出 ValueError，实际抛出 {type(exc).__name__}。",
                            passedCount=passed_count,
                        )
                        return result
                    if type(exp) is tuple and exp[0] == "ValueError":
                        if isinstance(exc, ValueError):
                            msg = str(exc)
                            if not re.search(rf"\bline {exp[1]}\b", msg):
                                result.update(
                                    reason="wrong", actual=f"ValueError({msg!r})",
                                    line=user_line(exc.__traceback__),
                                    message=f"ValueError 缺少准确行号 line {exp[1]}。",
                                    passedCount=passed_count,
                                )
                                return result
                            passed_count += 1
                            continue
                        result.update(
                            reason="wrong", actual=type(exc).__name__,
                            line=user_line(exc.__traceback__),
                            message=f"应抛出 ValueError (line {exp[1]})，实际抛出 {type(exc).__name__}。",
                            passedCount=passed_count,
                        )
                        return result
                    result.update(
                        reason="runtime", actual=type(exc).__name__,
                        line=user_line(exc.__traceback__),
                        message=f"{type(exc).__name__}: {exc}",
                        passedCount=passed_count,
                    )
                    return result

                # No exception raised
                if exp == "ValueError" or (type(exp) is tuple and exp[0] == "ValueError"):
                    result.update(
                        reason="wrong", actual=safe_repr(actual),
                        message="应抛出 ValueError，但程序正常返回了。",
                        passedCount=passed_count,
                    )
                    return result
                if call_args != before:
                    result.update(
                        reason="wrong", actual=safe_repr(actual),
                        message="函数修改了传入的参数，请先复制再处理。",
                        passedCount=passed_count,
                    )
                    return result
                if TASK == "snapshot":
                    if type(actual) is not list or any(type(r) is not list for r in actual):
                        result.update(
                            reason="wrong", actual=safe_repr(actual),
                            message="snapshot 应返回由列表组成的新列表。",
                            passedCount=passed_count,
                        )
                        return result
                    if actual is call_args[0]:
                        result.update(
                            reason="wrong", actual=safe_repr(actual),
                            message="返回结果直接替换了原列表，请新建外层列表。",
                            passedCount=passed_count,
                        )
                        return result
                    src_ids = {id(r) for r in call_args[0]}
                    out_ids = [id(r) for r in actual]
                    if any(oid in src_ids for oid in out_ids) or len(set(out_ids)) != len(out_ids):
                        result.update(
                            reason="wrong", actual=safe_repr(actual),
                            message="结果中仍存在共享列表引用，请逐行复制。",
                            passedCount=passed_count,
                        )
                        return result
                if not strict_matches(actual, exp):
                    result.update(
                        reason="wrong", actual=safe_repr(actual),
                        message="返回值与预期不同。",
                        passedCount=passed_count,
                    )
                    return result
                result["actual"] = safe_repr(actual)
                passed_count += 1

            result.update(
                passed=True, reason="ok", message="", passedCount=passed_count,
                running=(MODE == "run"),
            )
            return result
    except OutputLimitError as err:
        result.update(reason="output", actual="OutputLimit", message=str(err))
        return result
    except MemoryError:
        result.update(reason="limit", actual="MemoryError", message="达到沙箱内存上限，已停止。")
        return result
    except PermissionError as err:
        result.update(
            reason="security", actual="SecurityError",
            message=GUARD["blocked"] or str(err),
        )
        return result
    except RecursionError:
        result.update(reason="limit", actual="RecursionError", message="递归深度超过上限，已停止。")
        return result
    except BaseException as exc:
        if GUARD["blocked"]:
            result.update(reason="security", actual="SecurityError", message=GUARD["blocked"])
            return result
        result.update(
            reason="runtime", actual=type(exc).__name__,
            line=user_line(exc.__traceback__),
            message=f"{type(exc).__name__}: {exc}",
        )
        return result
    finally:
        GUARD["armed"] = False
        result["stdout"] = writer.getvalue()


res = run_job()
with open(RESULT_PATH, "w", encoding="utf-8") as handle:
    json.dump(res, handle, ensure_ascii=False)
'''


def grade_python(task: str, code: str, raw_input: str = "", mode: str = "test") -> dict:
    allow_data = task == "m26_pandas"
    iso = _isolation_info(True, True)
    if allow_data and not _has_data_libs():
        return _failure(
            "unavailable", "MissingLibrary",
            "本机 Python 缺少 NumPy 或 pandas，请先安装或使用标准库练习。",
            isolation=iso,
        )
    if len(code.encode("utf-8")) > MAX_CODE_BYTES:
        return _failure("limit", "CodeTooLarge", f"代码超过 {MAX_CODE_BYTES} 字节上限。", isolation=iso)
    if len(raw_input) > MAX_INPUT_CHARS:
        return _failure("limit", "InputTooLarge", f"输入超过 {MAX_INPUT_CHARS} 字符上限。", isolation=iso)

    with tempfile.TemporaryDirectory(prefix="rl-sandbox-") as tmp:
        folder = Path(tmp)
        work_dir = folder / "work"
        work_dir.mkdir()
        result_path = folder / "_result.json"
        harness_path = folder / "_harness.py"
        harness_path.write_text(PYTHON_HARNESS, encoding="utf-8")
        payload = json.dumps({
            "task": task, "code": code, "input": raw_input, "mode": mode,
            "allow_data": allow_data, "result_path": str(result_path),
            "sandbox_dir": str(work_dir),
        }, ensure_ascii=False).encode("utf-8")

        policy = Policy(
            cpu_seconds=5 if allow_data else 3,
            wall_seconds=8.0 if allow_data else 3.5,
            memory_mb=512 if allow_data else 256,
            fsize_mb=1,
            nofile=64,
            max_stdout=16 * 1024,
            max_stderr=16 * 1024,
            netns=True,
        )
        res = run_bounded([sys.executable, "-I", str(harness_path)], work_dir, _clean_env(work_dir), policy, stdin_bytes=payload)
        if res.timed_out:
            return _failure("timeout", "Timeout", "运行超过时限，已强制终止。", isolation=iso)
        if res.output_exceeded:
            return _failure("output", "OutputLimit", "程序输出超出沙箱字节上限，已停止。", isolation=iso)
        if not result_path.is_file():
            stderr_text = res.stderr.decode("utf-8", errors="replace").strip()
            if res.signal_num == signal.SIGXCPU:
                return _failure("timeout", "Timeout", "CPU 时间超过上限，已停止。", isolation=iso)
            if res.signal_num in (signal.SIGKILL, signal.SIGABRT, signal.SIGSEGV):
                return _failure(
                    "limit", f"Signal({res.signal_num})",
                    "达到沙箱资源上限或进程异常中止。",
                    diagnostics=stderr_text[:MAX_DIAGNOSTICS_CHARS],
                    isolation=iso,
                )
            return _failure(
                "limit" if "MemoryError" in stderr_text else "runtime",
                "SandboxExit",
                "沙箱进程提前退出。",
                diagnostics=stderr_text[:MAX_DIAGNOSTICS_CHARS],
                isolation=iso,
            )
        data = json.loads(result_path.read_text(encoding="utf-8"))
        data["isolation"] = iso
        return data


def _extract_diag_line(stderr_text: str, lang: str) -> int:
    if lang == "rust":
        m = re.search(r"-->\s*[^:\n]+:(\d+):", stderr_text)
        return int(m.group(1)) if m else 0
    m = re.search(r":(\d+):(?:\d+:)?\s*(?:fatal\s+)?error:", stderr_text)
    if m:
        return int(m.group(1))
    m = re.search(r":(\d+):", stderr_text)
    return int(m.group(1)) if m else 0


def _compile_native(cmd: list[str], cwd: Path, lang: str, iso: dict) -> dict | None:
    policy = Policy(
        cpu_seconds=20, wall_seconds=20.0, memory_mb=None,
        fsize_mb=32, nofile=256, max_stdout=64 * 1024, max_stderr=256 * 1024,
        netns=False,
    )
    env = _clean_env(cwd)
    if lang == "rust":
        for var in ("RUSTUP_HOME", "CARGO_HOME"):
            if os.environ.get(var):
                env[var] = os.environ[var]
        if not env.get("RUSTUP_HOME"):
            env["HOME"] = os.environ.get("HOME", env["HOME"])
    res = run_bounded(cmd, cwd, env, policy, fail_on_output_cap=False)
    if res.timed_out:
        return _failure("timeout", "CompileTimeout", "编译超过 20 秒，已停止。", isolation=iso)
    if res.returncode != 0:
        diag = (res.stderr or res.stdout).decode("utf-8", errors="replace").strip()
        diag = diag[:MAX_DIAGNOSTICS_CHARS]
        return _failure(
            "compile", "CompileError", "严格编译失败，请查看编译诊断。",
            line=_extract_diag_line(diag, lang), diagnostics=diag, isolation=iso,
        )
    return None


def _native_failure(res: RunResult, *, label: str, expected: str, iso: dict,
                    passed_count: int = 0, total: int = 1, input_text: str = "") -> dict:
    stderr_text = res.stderr.decode("utf-8", errors="replace")[:MAX_DIAGNOSTICS_CHARS]
    stdout_text = res.stdout.decode("utf-8", errors="replace")[:MAX_USER_STDOUT_CHARS]
    if res.timed_out:
        return _failure("timeout", "Timeout", f"{label} 运行超时，已强制终止。",
                        expected=expected, input_text=input_text, running=True,
                        passed_count=passed_count, total=total, isolation=iso)
    if res.output_exceeded:
        return _failure("output", "OutputLimit", f"{label} 输出超过上限，已强制终止。",
                        expected=expected, input_text=input_text, running=True,
                        passed_count=passed_count, total=total, isolation=iso)
    if res.signal_num == signal.SIGXCPU:
        return _failure("timeout", "SIGXCPU", f"{label} CPU 时间超限。",
                        expected=expected, input_text=input_text, running=True,
                        passed_count=passed_count, total=total, isolation=iso)
    if res.signal_num in (signal.SIGKILL, signal.SIGABRT):
        return _failure("limit", f"Signal({res.signal_num})",
                        f"{label} 触发内存上限或中止信号。",
                        expected=expected, stdout=stdout_text, diagnostics=stderr_text,
                        input_text=input_text, running=True,
                        passed_count=passed_count, total=total, isolation=iso)
    if res.signal_num is not None:
        return _failure("runtime", f"Signal({res.signal_num})",
                        f"{label} 异常崩溃（信号 {res.signal_num}）。",
                        expected=expected, stdout=stdout_text, diagnostics=stderr_text,
                        input_text=input_text, running=True,
                        passed_count=passed_count, total=total, isolation=iso)
    actual_desc = f"exit {res.returncode}, stdout {res.stdout[:80]!r}"
    return _failure("wrong", actual_desc, f"{label} 退出码或输出与预期不符。",
                    expected=expected, stdout=stdout_text, diagnostics=stderr_text,
                    input_text=input_text, running=True,
                    passed_count=passed_count, total=total, isolation=iso)


def _p1_records() -> list[bytes]:
    cases = [
        P1_GOOD, P1_LONG, b"BOOK Z 1\n", b"BOOK AZ09 8\n", b"BOOK A12345678 9\n",
        b"BOOK  2\n", b"BOOK 0 1\n", b"BOOK A 10\n", b"BOOK A 1\r\n",
        b"BOOK  K1 2\n", b"BOOK K1  2\n", P1_GOOD + P1_GOOD, P1_GOOD + b"X",
    ]
    cases.extend(P1_GOOD[:n] for n in range(len(P1_GOOD)))
    for i in range(len(P1_GOOD)):
        for byte in b" A0a9\t\n\0\xff":
            cases.append(P1_GOOD[:i] + bytes([byte]) + P1_GOOD[i + 1:])
    return list(dict.fromkeys(cases))


def _p1_harness(cases: list[bytes]) -> str:
    entries = []
    for data in cases:
        match = P1_RULE.fullmatch(data)
        name, seats = (match[1].decode(), int(match[2])) if match else ("", 0)
        raw = ", ".join(str(byte) for byte in data + b"X")
        entries.append(f'    {{{{{raw}}}, {len(data)}, "{name}", {seats}}},')
    return P1_DRIVER.replace("CASES", "\n".join(entries))


def _p1_streams() -> list[tuple[str, bytes, bytes | None]]:
    items: list[tuple[str, bytes, bytes | None]] = [
        ("单条", P1_GOOD, b"OK 1 2\n"),
        ("最长行与重复编号", P1_LONG + P1_GOOD * 2, b"OK 3 13\n"),
        ("恰好 1000 条", P1_LONG * 1000, b"OK 1000 9000\n"),
    ]
    for label, data in [
        ("空输入", b""), ("空行", b"\n"), ("半行", P1_GOOD[:-1]),
        ("坏尾行", P1_GOOD + b"BOOK A 0\n"), ("截断的尾行", P1_GOOD + b"BOOK A 1"),
        ("多余空行", P1_GOOD + b"\n"), ("CRLF", b"BOOK A 1\r\n"),
        ("NUL", P1_GOOD + b"\0\n"), ("非 ASCII 字节", P1_GOOD + b"\xff"),
        ("超长行", b"BOOK " + b"X" * 4096 + b" 1\n"),
        ("第 1001 条", P1_GOOD * 1001), ("接近上限时失败", P1_GOOD * 999 + b"BOOK K 0\n"),
    ]:
        items.append((label, data, None))
    return items


def expected_p1_c_stream(payload: bytes) -> tuple[int, bytes]:
    if not payload or payload.count(b"\n") > 1000 or not payload.endswith(b"\n"):
        return (2, b"")
    lines = payload.split(b"\n")[:-1]
    total = 0
    for line in lines:
        m = P1_RULE.fullmatch(line + b"\n")
        if not m or len(line) + 1 > 16:
            return (2, b"")
        total += int(m[2])
    return (0, f"OK {len(lines)} {total}\n".encode("ascii"))


# Fast single-netns batch driver so 15–80 native subprocess invocations run cleanly.
NATIVE_BATCH_DRIVER = r"""
import json, os, resource, selectors, signal, subprocess, sys, time

spec = json.loads(sys.stdin.read())
binary = spec["binary"]
cwd = spec["cwd"]
mem_bytes = spec["mem_mb"] * 1024 * 1024
max_out = spec["max_out"]
timeout_s = spec["timeout_s"]

def _lim():
    for name, val, hval in (("RLIMIT_CORE", 0, 0), ("RLIMIT_CPU", 2, 3),
                            ("RLIMIT_FSIZE", 1024 * 1024, 1024 * 1024),
                            ("RLIMIT_NOFILE", 64, 64),
                            ("RLIMIT_AS", mem_bytes, mem_bytes)):
        lid = getattr(resource, name, None)
        if lid is None:
            continue
        try:
            _, hard = resource.getrlimit(lid)
            st = val if hard == resource.RLIM_INFINITY else min(val, hard)
            ht = hval if hard == resource.RLIM_INFINITY else min(hval, hard)
            resource.setrlimit(lid, (st, max(st, ht)))
        except Exception:
            pass

def run_one(args, payload):
    p = subprocess.Popen(
        [binary, *args], cwd=cwd,
        stdin=subprocess.PIPE if payload else subprocess.DEVNULL,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        start_new_session=True, preexec_fn=_lim,
    )
    sel = selectors.DefaultSelector()
    out, err = bytearray(), bytearray()
    view, pos = memoryview(payload), 0
    timed_out = over = False
    deadline = time.monotonic() + timeout_s
    try:
        os.set_blocking(p.stdout.fileno(), False)
        os.set_blocking(p.stderr.fileno(), False)
        sel.register(p.stdout, selectors.EVENT_READ, "out")
        sel.register(p.stderr, selectors.EVENT_READ, "err")
        if p.stdin is not None:
            os.set_blocking(p.stdin.fileno(), False)
            sel.register(p.stdin, selectors.EVENT_WRITE, "in")
        while sel.get_map():
            rem = deadline - time.monotonic()
            if rem <= 0:
                timed_out = True
                try: os.killpg(p.pid, signal.SIGKILL)
                except OSError: pass
                break
            for key, _ in sel.select(timeout=min(rem, 0.05)):
                if key.data == "in":
                    try:
                        if pos >= len(view):
                            sel.unregister(key.fileobj); key.fileobj.close(); continue
                        pos += os.write(key.fd, view[pos:pos + 16384])
                        if pos >= len(view):
                            sel.unregister(key.fileobj); key.fileobj.close()
                    except BlockingIOError:
                        continue
                    except OSError:
                        sel.unregister(key.fileobj)
                        try: key.fileobj.close()
                        except OSError: pass
                else:
                    try: chunk = os.read(key.fd, 8192)
                    except BlockingIOError: continue
                    except OSError: chunk = b""
                    if not chunk:
                        sel.unregister(key.fileobj); continue
                    buf = out if key.data == "out" else err
                    if len(buf) + len(chunk) > max_out:
                        buf.extend(chunk[:max(0, max_out - len(buf))])
                        over = True
                        try: os.killpg(p.pid, signal.SIGKILL)
                        except OSError: pass
                        break
                    buf.extend(chunk)
            if over:
                break
        if not timed_out and not over:
            try: p.wait(timeout=max(0.05, deadline - time.monotonic()))
            except subprocess.TimeoutExpired:
                timed_out = True
                try: os.killpg(p.pid, signal.SIGKILL)
                except OSError: pass
    finally:
        sel.close()
        for s in (p.stdin, p.stdout, p.stderr):
            if s is not None:
                try: s.close()
                except OSError: pass
        if p.poll() is None:
            try: os.killpg(p.pid, signal.SIGKILL)
            except OSError: pass
            try: p.wait(timeout=0.5)
            except subprocess.TimeoutExpired: pass
    return p.returncode, bytes(out), bytes(err), timed_out, over

if spec.get("probe"):
    rc, out, err, to, ov = run_one([], b"")
    json.dump({"rc": rc, "out": out.decode("latin1"), "err": err.decode("latin1"),
               "timed_out": to, "over": ov}, open(spec["result_path"], "w"))
    sys.exit(0)

passed = 0
fail = None
for case in spec["cases"]:
    payload = case["payload"].encode("latin1") if "payload" in case else b""
    rc, out, err, to, ov = run_one(case.get("args", []), payload)
    exp_rc = case["exp_rc"]
    exp_out = case["exp_out"].encode("latin1")
    check_empty_err = case.get("check_empty_err", False)
    if to or ov or rc != exp_rc or out != exp_out or (check_empty_err and err):
        fail = {"label": case["label"], "rc": rc, "out": out[:200].decode("latin1"),
                "err": err[:500].decode("latin1"), "timed_out": to, "over": ov,
                "exp_rc": exp_rc, "exp_out": exp_out.decode("latin1")}
        break
    passed += 1
json.dump({"passed": passed, "fail": fail}, open(spec["result_path"], "w"))
"""


def _parse_text_payload(raw: str) -> bytes:
    stripped = raw.strip()
    if stripped and stripped[0] in ("'", '"', "b"):
        try:
            val = ast.literal_eval(stripped)
            if isinstance(val, bytes):
                return val
            if isinstance(val, str):
                return val.encode("utf-8")
        except Exception:
            pass
    return raw.encode("utf-8")


def _batch_result_to_failure(fail: dict, *, iso: dict, passed_count: int, total: int,
                             input_text: str = "") -> dict:
    label = fail["label"]
    exp_text = f"exit {fail['exp_rc']}, stdout {fail['exp_out'].encode('latin1')!r}"
    rc = fail["rc"]
    sig = -rc if (rc is not None and rc < 0) else None
    fake = RunResult(
        returncode=rc,
        stdout=fail["out"].encode("latin1"),
        stderr=fail["err"].encode("latin1"),
        timed_out=fail["timed_out"],
        output_exceeded=fail["over"],
        signal_num=sig,
    )
    return _native_failure(fake, label=label, expected=exp_text, iso=iso,
                           passed_count=passed_count, total=total, input_text=input_text)


def grade_c11(code: str, raw_input: str = "", mode: str = "test") -> dict:
    cc = _toolchain()["cc"]
    iso = _isolation_info(True, False)
    if not cc:
        return _failure("unavailable", "MissingCompiler", "未找到 C11 编译器 (cc)。", isolation=iso)
    if len(code.encode("utf-8")) > MAX_CODE_BYTES:
        return _failure("limit", "CodeTooLarge", f"代码超过 {MAX_CODE_BYTES} 字节上限。", isolation=iso)

    with tempfile.TemporaryDirectory(prefix="rl-sandbox-") as tmp:
        folder = Path(tmp)
        src = folder / "parser.c"
        src.write_bytes(code.encode("utf-8"))
        err = _compile_native([cc, *C_FLAGS, str(src), "-o", str(folder / "book")], folder, "c", iso)
        if err:
            return err

        env = _clean_env(folder)
        if mode == "run":
            payload = _parse_text_payload(raw_input)
            exp_rc, exp_out = expected_p1_c_stream(payload)
            run_pol = Policy(cpu_seconds=2, wall_seconds=2.0, memory_mb=128,
                             fsize_mb=1, nofile=64, max_stdout=8192, max_stderr=8192, netns=True)
            res = run_bounded([str(folder / "book")], folder, env, run_pol, stdin_bytes=payload)
            exp_text = f"exit {exp_rc}, stdout {exp_out!r}"
            if res.timed_out or res.output_exceeded or res.signal_num is not None or res.returncode != exp_rc or res.stdout != exp_out:
                return _native_failure(res, label="M13 单测", expected=exp_text, iso=iso, input_text=raw_input)
            return _success(
                f"exit {res.returncode}, stdout {res.stdout!r}", exp_text,
                mode="run", stdout=res.stdout.decode("utf-8", errors="replace"),
                input_text=raw_input, isolation=iso,
            )

        cases = _p1_records()
        streams = _p1_streams()
        total = len(cases) + len(streams)
        probe_src = folder / "probe.c"
        probe_src.write_text(
            '#define main book_main\n#include "parser.c"\n#undef main\n' + _p1_harness(cases),
            encoding="utf-8",
        )
        err = _compile_native([cc, *C_FLAGS, str(probe_src), "-o", str(folder / "probe")], folder, "c", iso)
        if err:
            return err

        driver_path = folder / "_driver.py"
        driver_path.write_text(NATIVE_BATCH_DRIVER, encoding="utf-8")
        driver_pol = Policy(cpu_seconds=10, wall_seconds=15.0, memory_mb=None,
                            fsize_mb=2, nofile=128, max_stdout=16 * 1024, max_stderr=16 * 1024, netns=True)

        # Phase 1: M01 byte-span probe (110 cases)
        res_file = folder / "_probe.json"
        spec = json.dumps({
            "binary": str(folder / "probe"), "cwd": str(folder),
            "mem_mb": 128, "max_out": 8192, "timeout_s": 2.0,
            "probe": True, "result_path": str(res_file),
        }).encode("utf-8")
        dres = run_bounded([sys.executable, "-I", str(driver_path)], folder, env, driver_pol, stdin_bytes=spec)
        if dres.timed_out or not res_file.is_file():
            return _failure("timeout", "Timeout", "M01 字节区间检查超时。", total=total, isolation=iso)
        pr = json.loads(res_file.read_text(encoding="utf-8"))
        if pr["timed_out"] or pr["over"] or pr["rc"] != 0 or pr["out"] or pr["err"]:
            err_s = pr["err"]
            if err_s.isdigit() and len(err_s) < 5 and int(err_s) < len(cases):
                bad = cases[int(err_s)]
                return _failure(
                    "wrong", f"M01 failed on {bad!r}",
                    f"M01 输入 {bad!r} (n={len(bad)})：请检查返回值、编号、数量和失败时保留旧输出。",
                    input_text=repr(bad), running=True, expected="parse_book 按契约返回",
                    passed_count=int(err_s), total=total, isolation=iso,
                )
            return _batch_result_to_failure(
                {"label": "M01 parse_book", "rc": pr["rc"], "out": pr["out"], "err": pr["err"],
                 "timed_out": pr["timed_out"], "over": pr["over"], "exp_rc": 0, "exp_out": ""},
                iso=iso, passed_count=0, total=total,
            )

        # Phase 2: M13 stream cases (15 cases)
        res_file2 = folder / "_streams.json"
        stream_specs = [
            {
                "label": f"M13 {label}",
                "payload": data.decode("latin1"),
                "exp_rc": 2 if out is None else 0,
                "exp_out": (out or b"").decode("latin1"),
                "check_empty_err": out is not None,
            }
            for label, data, out in streams
        ]
        spec2 = json.dumps({
            "binary": str(folder / "book"), "cwd": str(folder),
            "mem_mb": 128, "max_out": 8192, "timeout_s": 2.0,
            "cases": stream_specs, "result_path": str(res_file2),
        }).encode("utf-8")
        dres2 = run_bounded([sys.executable, "-I", str(driver_path)], folder, env, driver_pol, stdin_bytes=spec2)
        if dres2.timed_out or not res_file2.is_file():
            return _failure("timeout", "Timeout", "M13 管道检查超时。", passed_count=len(cases), total=total, isolation=iso)
        sr = json.loads(res_file2.read_text(encoding="utf-8"))
        if sr["fail"]:
            return _batch_result_to_failure(
                sr["fail"], iso=iso, passed_count=len(cases) + sr["passed"], total=total,
                input_text=sr["fail"]["label"],
            )
        return _success(f"{total}/{total}", f"{total}/{total}", mode="test", total=total, isolation=iso)


def _p3_cases() -> list[tuple[list[str], int | None]]:
    cases: list[tuple[list[str], int | None]] = [
        ([], None), (["1", "2"], None), (["9\v4\r1 - -"], 6), (["9 4 - 1 -"], 4),
        (["\t0\n1 -"], -1), (["1 " * 8 + "+ " * 7], 8), (["1 " * 9 + "+ " * 8], None),
        (["0 " + "1 + " * 31], 31), (["0 " + "1 + " * 32], None),
    ]
    cases.extend(([s], None) for s in ("", "3 +", "1 2", "12", "\uff11", "+", "1 1 + ?"))
    cases.extend(([f"{a} {b} - {c} +"], a - b + c) for a in range(4) for b in range(4) for c in range(4))
    return cases


def expected_p3_stack(argv: list[str]) -> tuple[int, bytes]:
    if len(argv) != 1:
        return (2, b"")
    words = [w for w in re.split(r"[ \t\n\r\v\f]+", argv[0]) if w]
    if not words or len(words) > 64:
        return (2, b"")
    stack: list[int] = []
    for w in words:
        if w in ("+", "-"):
            if len(stack) < 2:
                return (2, b"")
            b = stack.pop()
            a = stack.pop()
            stack.append(a + b if w == "+" else a - b)
        elif len(w) == 1 and "0" <= w <= "9":
            if len(stack) == 8:
                return (2, b"")
            stack.append(ord(w) - 48)
        else:
            return (2, b"")
    if len(stack) != 1:
        return (2, b"")
    return (0, f"{stack[0]}\n".encode("ascii"))


def _parse_argv_input(raw: str) -> list[str]:
    stripped = raw.strip()
    if stripped.startswith("["):
        val = ast.literal_eval(stripped)
        if type(val) is list and all(type(x) is str for x in val):
            return val
    if stripped and stripped[0] in ("'", '"'):
        try:
            val = ast.literal_eval(stripped)
            if type(val) is str:
                return [val]
        except Exception:
            pass
    return [raw]


def _grade_p3(lang: str, code: str, raw_input: str = "", mode: str = "test") -> dict:
    tools = _toolchain()
    compiler = tools["rustc"] if lang == "rust" else tools["cpp"]
    iso = _isolation_info(True, False)
    if not compiler:
        name = "rustc" if lang == "rust" else "c++"
        return _failure("unavailable", "MissingCompiler", f"未找到 {name} 编译器。", isolation=iso)
    if len(code.encode("utf-8")) > MAX_CODE_BYTES:
        return _failure("limit", "CodeTooLarge", f"代码超过 {MAX_CODE_BYTES} 字节上限。", isolation=iso)

    with tempfile.TemporaryDirectory(prefix="rl-sandbox-") as tmp:
        folder = Path(tmp)
        ext = ".rs" if lang == "rust" else ".cpp"
        src = folder / f"stack{ext}"
        binary = folder / "machine"
        src.write_bytes(code.encode("utf-8"))
        flags = RUST_FLAGS if lang == "rust" else CPP_FLAGS
        err = _compile_native([compiler, *flags, str(src), "-o", str(binary)], folder, lang, iso)
        if err:
            return err

        env = _clean_env(folder)
        if mode == "run":
            try:
                argv = _parse_argv_input(raw_input)
            except Exception:
                return _failure("syntax", "InputError", '输入格式不对。例如 "9 4 1 - -" 或 ["1", "2"]。', isolation=iso)
            exp_rc, exp_out = expected_p3_stack(argv)
            run_pol = Policy(cpu_seconds=2, wall_seconds=2.0, memory_mb=128,
                             fsize_mb=1, nofile=64, max_stdout=8192, max_stderr=8192, netns=True)
            res = run_bounded([str(binary), *argv], folder, env, run_pol)
            exp_text = f"exit {exp_rc}, stdout {exp_out!r}"
            if res.timed_out or res.output_exceeded or res.signal_num is not None or res.returncode != exp_rc or res.stdout != exp_out:
                return _native_failure(res, label=f"P3 {lang} 单测", expected=exp_text, iso=iso, input_text=raw_input)
            return _success(
                f"exit {res.returncode}, stdout {res.stdout!r}", exp_text,
                mode="run", stdout=res.stdout.decode("utf-8", errors="replace"),
                input_text=raw_input, isolation=iso,
            )

        cases = _p3_cases()
        total = len(cases)
        driver_path = folder / "_driver.py"
        driver_path.write_text(NATIVE_BATCH_DRIVER, encoding="utf-8")
        driver_pol = Policy(cpu_seconds=15, wall_seconds=20.0, memory_mb=None,
                            fsize_mb=2, nofile=128, max_stdout=16 * 1024, max_stderr=16 * 1024, netns=True)
        res_file = folder / "_p3.json"
        spec_cases = [
            {
                "label": repr(argv),
                "args": argv,
                "exp_rc": 2 if val is None else 0,
                "exp_out": "" if val is None else f"{val}\n",
            }
            for argv, val in cases
        ]
        spec = json.dumps({
            "binary": str(binary), "cwd": str(folder),
            "mem_mb": 128, "max_out": 8192, "timeout_s": 2.0,
            "cases": spec_cases, "result_path": str(res_file),
        }).encode("utf-8")
        dres = run_bounded([sys.executable, "-I", str(driver_path)], folder, env, driver_pol, stdin_bytes=spec)
        if dres.timed_out or not res_file.is_file():
            return _failure("timeout", "Timeout", f"P3 {lang} 批量检查超时。", total=total, isolation=iso)
        sr = json.loads(res_file.read_text(encoding="utf-8"))
        if sr["fail"]:
            return _batch_result_to_failure(
                sr["fail"], iso=iso, passed_count=sr["passed"], total=total,
                input_text=sr["fail"]["label"],
            )
        return _success(f"{total}/{total}", f"{total}/{total}", mode="test", total=total, isolation=iso)


def grade_cpp17(code: str, raw_input: str = "", mode: str = "test") -> dict:
    return _grade_p3("cpp", code, raw_input, mode)


def grade_rust2021(code: str, raw_input: str = "", mode: str = "test") -> dict:
    return _grade_p3("rust", code, raw_input, mode)


def grade(task: str, code: str, raw_input: str = "", mode: str = "test") -> dict:
    if task not in ALL_TASKS or mode not in ("run", "test"):
        return _failure("unavailable", "BadRequest", f"未知题目或模式：{task} / {mode}")
    if task in PYTHON_TASKS:
        return grade_python(task, code, raw_input, mode)
    if task == "p1_c":
        return grade_c11(code, raw_input, mode)
    if task == "p3_cpp":
        return grade_cpp17(code, raw_input, mode)
    return grade_rust2021(code, raw_input, mode)


class SandboxServer(http.server.ThreadingHTTPServer):
    allow_reuse_address = True

    def __init__(self, server_address, token: str, allow_origins: tuple[str, ...]):
        self.token = token
        self.allow_origins = frozenset(allow_origins)
        self.allowed_hosts = frozenset({
            f"127.0.0.1:{server_address[1]}",
            f"localhost:{server_address[1]}",
        })
        self.slots = threading.Semaphore(2)
        super().__init__(server_address, _SandboxHandler)
        self.allowed_hosts = frozenset({
            f"127.0.0.1:{self.server_port}",
            f"localhost:{self.server_port}",
        })


class _SandboxHandler(http.server.BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

    def _check_origin_host(self) -> str | None:
        host = (self.headers.get("Host") or "").strip()
        if host not in self.server.allowed_hosts:
            return None
        origin = (self.headers.get("Origin") or "").strip()
        if not origin or origin not in self.server.allow_origins:
            return None
        return origin

    def _send_json(self, code: int, obj: dict, origin: str | None = None) -> None:
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        if origin:
            self.send_header("Access-Control-Allow-Origin", origin)
            self.send_header("Vary", "Origin")
            self.send_header("Access-Control-Allow-Headers", "Content-Type, X-Lab-Token")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.end_headers()
        self.wfile.write(body)

    def _check_token(self) -> bool:
        given = self.headers.get("X-Lab-Token") or ""
        return bool(given) and hmac.compare_digest(given, self.server.token)

    def do_OPTIONS(self):
        origin = self._check_origin_host()
        if not origin:
            return self._send_json(403, {"error": "Origin 或 Host 未获授权。"})
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", origin)
        self.send_header("Vary", "Origin")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, X-Lab-Token")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Max-Age", "300")
        self.end_headers()

    def do_GET(self):
        origin = self._check_origin_host()
        if not origin:
            return self._send_json(403, {"error": "Origin 或 Host 未获授权。"})
        if not self._check_token():
            return self._send_json(403, {"error": "缺少或无效的 X-Lab-Token。"}, origin)
        if urllib.parse.urlsplit(self.path).path != "/api/capabilities":
            return self._send_json(404, {"error": "未找到接口。"}, origin)
        return self._send_json(200, capabilities(), origin)

    def do_POST(self):
        origin = self._check_origin_host()
        if not origin:
            return self._send_json(403, {"error": "Origin 或 Host 未获授权。"})
        if not self._check_token():
            return self._send_json(403, {"error": "缺少或无效的 X-Lab-Token。"}, origin)
        if urllib.parse.urlsplit(self.path).path != "/api/grade":
            return self._send_json(404, {"error": "未找到接口。"}, origin)
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            return self._send_json(400, {"error": "无效的 Content-Length。"}, origin)
        if length < 0 or length > MAX_REQUEST_BYTES:
            return self._send_json(413, {"error": "请求体超过 64 KiB 上限。"}, origin)
        raw = self.rfile.read(length)
        try:
            data = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            return self._send_json(400, {"error": "请求体必须是合法 JSON。"}, origin)
        if (not isinstance(data, dict) or not isinstance(data.get("task"), str)
                or not isinstance(data.get("code"), str)
                or not isinstance(data.get("input", ""), str)
                or not isinstance(data.get("mode", "test"), str)):
            return self._send_json(400, {"error": "参数字段类型不正确。"}, origin)
        if not self.server.slots.acquire(timeout=1.0):
            return self._send_json(429, {"error": "沙箱正忙，请稍后重试。"}, origin)
        try:
            result = grade(data["task"], data["code"], data.get("input", ""), data.get("mode", "test"))
        finally:
            self.server.slots.release()
        return self._send_json(200, result, origin)


def _self_test() -> None:
    caps = capabilities()
    res = grade_python(
        "summarize",
        "def summarize(raw):\n"
        "    nums = [int(x.strip()) for x in raw.split(',') if x.strip().isascii() and x.strip().isdecimal() and 1 <= len(x.strip()) <= 9]\n"
        "    if len(nums) != len(raw.split(',')): raise ValueError('bad')\n"
        "    return len(nums), sum(nums), max(nums)\n",
    )
    assert res["passed"] and res["passedCount"] == 24, res
    sec = grade_python("summarize", "def summarize(raw):\n    return open('/etc/passwd').read()\n", "1", "run")
    assert sec["reason"] == "security", sec
    print(f"PASS lab_sandbox self-test: caps={caps['isolation']}, py=24/24, fs-block=ok")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--serve", action="store_true", help="启动本机沙箱 HTTP 服务（仅限 127.0.0.1）")
    parser.add_argument("--bind", default="127.0.0.1", help="仅允许 127.0.0.1")
    parser.add_argument("--port", type=int, default=8766, help="监听端口")
    parser.add_argument("--allow-origin", action="append", default=[], help="允许的阅读器 Origin，可重复指定")
    parser.add_argument("--self-test", action="store_true", help="运行基础自检")
    args = parser.parse_args()
    if args.self_test:
        _self_test()
        return
    if not args.serve:
        parser.print_help()
        return
    if args.bind != "127.0.0.1":
        parser.error("出于安全考虑，--bind 只允许 127.0.0.1。")
    origins = tuple(args.allow_origin) if args.allow_origin else DEFAULT_ALLOW_ORIGINS
    token = secrets.token_urlsafe(32)
    server = SandboxServer((args.bind, args.port), token, origins)
    print(f"Reading Library sandbox listening at http://{args.bind}:{server.server_port}", flush=True)
    print(f"Allowed origins: {', '.join(origins)}", flush=True)
    print(f"Session token (paste into browser lab panel): {token}", flush=True)
    print(f"Capabilities: {json.dumps(capabilities(), ensure_ascii=False)}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
