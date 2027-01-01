"""Compile and check the bounded multi-file C score project and its failure contract."""

import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "examples" / "c_score_summary"
FLAGS = ["cc", "-std=c11", "-Wall", "-Wextra", "-Werror", "-pedantic"]

HARNESS = r'''
#include "score_summary.h"
#include <stdio.h>
#include <stdlib.h>

static int allocation_calls, free_calls;
static void *tracked_alloc(size_t n) { ++allocation_calls; return malloc(n); }
static void tracked_free(void *p) { ++free_calls; free(p); }
static void *failed_alloc(size_t n) { (void)n; ++allocation_calls; return NULL; }

static FILE *input(char const *text) {
    FILE *f = tmpfile();
    if (!f || fputs(text, f) == EOF || fflush(f) == EOF || fseek(f, 0, SEEK_SET)) exit(90);
    return f;
}

int main(void) {
    FILE *f = input("9\n4\n2");
    struct score_report report = { 77, 88, 99 };
    if (score_summarize(f, 3, failed_alloc, tracked_free, &report) != SCORE_ALLOC_ERROR ||
        allocation_calls != 1 || free_calls != 0 || report.count != 77 ||
        report.total != 88 || report.median != 99) return 1;
    if (fclose(f) != 0) return 2;

    allocation_calls = free_calls = 0;
    f = input("9\ninvalid\n2\n");
    if (score_summarize(f, 3, tracked_alloc, tracked_free, &report) != SCORE_BAD_RECORD ||
        allocation_calls != 1 || free_calls != 1 || report.count != 77 ||
        report.total != 88 || report.median != 99) return 3;
    if (fclose(f) != 0) return 4;

    allocation_calls = free_calls = 0;
    f = input("9\n4\n2");
    if (score_summarize(f, 3, tracked_alloc, tracked_free, &report) != SCORE_OK ||
        allocation_calls != 1 || free_calls != 1 || report.count != 3 ||
        report.total != 15 || report.median != 4) return 5;
    if (fclose(f) != 0) return 6;

    allocation_calls = free_calls = 0;
    f = input("1\n");
    if (score_summarize(f, 0, tracked_alloc, tracked_free, &report) != SCORE_BAD_ARGUMENT ||
        allocation_calls != 0 || free_calls != 0 || report.count != 3) return 7;
    if (fclose(f) != 0) return 8;
    puts("allocation-failure, bad-record-cleanup, success-cleanup, bad-argument: ok");
    return 0;
}
'''


def run(command):
    return subprocess.run(command, capture_output=True, text=True, timeout=10)


with TemporaryDirectory() as directory:
    temp = Path(directory)
    program = temp / "score_summary"
    built = run(FLAGS + [str(SOURCE / "main.c"), str(SOURCE / "score_summary.c"),
                         "-o", str(program)])
    assert built.returncode == 0, built.stderr

    def case(name, data, cap, expected_code, expected_stdout, error_fragment=""):
        path = temp / name
        path.write_bytes(data)
        result = run([str(program), str(path), str(cap)])
        assert result.returncode == expected_code, (name, result.stderr)
        assert result.stdout == expected_stdout, (name, result.stdout)
        if error_fragment:
            assert error_fragment in result.stderr, (name, result.stderr)

    case("odd", b"10\n20\n25\n", 3, 0, "count=3 total=55 median=20\n")
    case("even", b"9\n4\n2\n8", 4, 0, "count=4 total=23 median=4\n")
    case("empty", b"", 1, 0, "count=0 total=0 median=none\n")
    case("max", b"0" * 16 + b"\n1000", 2, 0, "count=2 total=1000 median=0\n")
    bad = [
        ("blank", b"1\n\n2\n", 3, "invalid score"),
        ("letter", b"1\n2x\n", 3, "invalid score"),
        ("range", b"1\n1001\n", 3, "invalid score"),
        ("sign", b"+2\n", 3, "invalid score"),
        ("space", b"2 \n", 3, "invalid score"),
        ("nul", b"2\x00\n", 3, "invalid score"),
        ("crlf", b"2\r\n", 3, "invalid score"),
        ("length", b"0" * 17 + b"\n", 3, "longer than 16"),
        ("overflow", b"1\n2\n", 1, "exceeds capacity"),
    ]
    for name, data, cap, message in bad:
        case(name, data, cap, 1, "", message)

    missing = run([str(program), str(temp / "missing"), "2"])
    assert missing.returncode == 1 and not missing.stdout and "open input" in missing.stderr
    for bad_cap in ("0", "10001", "-1", "+1", "1x", "999999999999999999999"):
        result = run([str(program), str(temp / "odd"), bad_cap])
        assert result.returncode == 2 and not result.stdout and "usage:" in result.stderr

    harness = temp / "harness.c"
    harness.write_text(HARNESS)
    harness_program = temp / "harness"
    built = run(FLAGS + ["-I", str(SOURCE), str(harness),
                         str(SOURCE / "score_summary.c"), "-o", str(harness_program)])
    assert built.returncode == 0, built.stderr
    harness_result = run([str(harness_program)])
    assert harness_result.returncode == 0, harness_result.stderr
    assert harness_result.stdout.startswith("allocation-failure")
    print(json.dumps({"compiler": "cc -std=c11 -Wall -Wextra -Werror -pedantic",
                      "valid_process_cases": 4, "invalid_file_cases": len(bad),
                      "invalid_capacity_cases": 6, "missing_file": "rejected",
                      "module_failure_and_cleanup": "passed",
                      "sample": "count=3 total=55 median=20"}, sort_keys=True))
