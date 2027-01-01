"""Compile and run the beginner C example and two deliberate variants."""

from datetime import date
import json
import subprocess
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "examples/count_threshold.c"
FLAGS = ["cc", "-std=c11", "-Wall", "-Wextra", "-Werror", "-pedantic"]


def build_and_run(source, directory, name, expected):
    c_file = directory / f"{name}.c"
    executable = directory / name
    c_file.write_text(source)
    build = subprocess.run(FLAGS + [str(c_file), "-o", str(executable)], capture_output=True, text=True)
    assert build.returncode == 0, build.stderr
    result = subprocess.run([str(executable)], capture_output=True, text=True)
    assert result.returncode == 0 and result.stdout == expected and result.stderr == "", result


def main():
    if not __debug__:
        raise SystemExit("请关闭 Python 优化选项以启用断言检查")
    original = SOURCE.read_text()
    assert "{10, 20, 25}" in original and "count != 2" in original
    with tempfile.TemporaryDirectory() as temporary:
        directory = Path(temporary)
        build_and_run(original, directory, "baseline", "2\n")
        threshold = original.replace("at_least(scores[i], 20)", "at_least(scores[i], 25)").replace("count != 2", "count != 1")
        build_and_run(threshold, directory, "threshold25", "1\n")
        four = original.replace("{10, 20, 25}", "{20, 20, 19, 21}").replace("count != 2", "count != 3")
        build_and_run(four, directory, "four_values", "3\n")
        broken = directory / "missing_semicolon.c"
        broken.write_text(original.replace("size_t count = 0;", "size_t count = 0"))
        failure = subprocess.run(FLAGS + [str(broken), "-o", str(directory / "broken")], capture_output=True, text=True)
        assert failure.returncode != 0 and failure.stderr
    compiler = subprocess.run(["cc", "--version"], capture_output=True, text=True)
    report = {
        "date": date.today().isoformat(),
        "source": "examples/count_threshold.c",
        "compiler": (compiler.stdout or compiler.stderr).splitlines()[0],
        "successful_variants": 3,
        "intentional_syntax_failure": "rejected",
        "result": "passed",
        "limits": "Fixed-array C11 example only. No file input or cross-platform checks.",
    }
    print(json.dumps(report, ensure_ascii=False))


if __name__ == "__main__":
    main()
