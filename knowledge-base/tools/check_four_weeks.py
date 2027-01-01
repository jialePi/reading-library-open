"""Run the four answer pages through the learner checks in a temporary directory."""

from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

TOOLS = Path(__file__).resolve().parent
ANSWERS = TOOLS.parent / "answers"


def run(week, path, error=None):
    args = (["check_week1_practice.py", path, "--peak"] if week == 1 else
            ["check_practice.py", str(week), path])
    # -I ignores PYTHONUTF8, so both launchers explicitly set their worker encoding.
    try:
        result = subprocess.run([sys.executable, "-X", "utf8", *args], cwd=TOOLS,
                                encoding="utf-8", errors="replace", capture_output=True,
                                stdin=subprocess.DEVNULL, timeout=10)
    except subprocess.TimeoutExpired:
        raise SystemExit(f"第 {week} 周自检超时（10 秒）") from None
    details = f"第 {week} 周（退出码 {result.returncode}）{result.stdout}{result.stderr}"
    if error is None:
        if result.returncode or "PASS" not in result.stdout:
            raise SystemExit(f"参考实现未通过：{details}")
    elif result.returncode != 1 or error not in result.stderr:
        raise SystemExit(f"未识别错例 {error}：{details}")


# Redefine one function at a time, so a failing example must reach the checker.
MISTAKES = {
    1: [("first_peak", "raw", "return 1")],
    2: [("snapshot", "rows", "return rows.copy()"),
        ("counts", "n", "return n, n*n, 0")],
    3: [("brute_nonempty", "values", "return 0"),
        ("max_nonempty", "values", "return max(0, brute_nonempty(values))")],
    4: [("equal_range", "a, x", "return 0, 0"),
        ("batch", "initial, arrivals, capacity, quota", "return initial + arrivals, []")],
}


def main():
    with TemporaryDirectory() as folder:
        for week, mistakes in MISTAKES.items():
            name = "study_minutes.md" if week == 1 else f"week{week}.md"
            text = (ANSWERS / name).read_text(encoding="utf-8")
            blocks = re.findall(r"^```python\n(.*?)^```", text, re.MULTILINE | re.DOTALL)
            if len(blocks) != 1:
                raise SystemExit(f"{name} 应有一个可独立运行的 Python 参考实现")
            source = blocks[0]
            path = Path(folder) / f"week{week}.py"
            path.write_text(source, encoding="utf-8")
            run(week, path)
            for func, params, body in mistakes:
                path.write_text(source + f"\ndef {func}({params}):\n    {body}\n", encoding="utf-8")
                run(week, path, error=func)
            count = len(mistakes)
            if week == 1:
                # The checker stops on the first failure. Test each entry separately.
                for func in ("summarize", "first_peak"):
                    mistake = f"""
correct = {func}
def {func}(raw):
    if any(not field.strip(" ").isdecimal() for field in raw.split(",")):
        raise ValueError
    return correct(raw)
"""
                    path.write_text(source + mistake, encoding="utf-8")
                    run(week, path, error=f"{func}('1,\\t2')")
                    count += 1
            print(f"PASS 第 {week} 周参考实现通过，识别 {count} 个错例")


if __name__ == "__main__":
    if not sys.stdout.isatty():
        sys.stdout.reconfigure(encoding="utf-8")
    main()
