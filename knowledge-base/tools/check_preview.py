"""Run without a network connection or any real learning records."""
from itertools import combinations, combinations_with_replacement
import os
from pathlib import Path
import re
import subprocess
import tempfile
import sys
from tempfile import TemporaryDirectory
from urllib.parse import unquote
from unittest.mock import patch

import check_four_weeks

KB = Path(__file__).resolve().parents[1]


def check_topic_paths():
    from check_project_courses import reader

    topics = reader.build_tree()["domains"]
    paths = [item["path"] for group in topics.values() for item in group]
    expected = {p.relative_to(KB).as_posix() for p in (KB / "topics").glob("*/*.md")}
    assert paths and set(paths) == expected, "Topic links must use portable course paths"
    assert all(reader.course_file(path, {".md"}) for path in paths)
    print(f"PASS {len(paths)} portable topic links")


def check_project_sample_endings():
    from check_project_courses import check_local_source, reader
    from project_checks import fails

    page = "知识体系补全/量化研究/01.md"
    text = (KB / page).read_text(encoding="utf-8")
    source = (KB / "examples/project_labs/observations_01.py").read_text(encoding="utf-8")
    args = ("量化研究", 1, page, text)
    for ending in ("\n", "\r\n"):
        with patch.object(reader, "read_sample", return_value=source.replace("\n", ending)):
            check_local_source(*args)
    for changed in (None, source.rstrip("\n"), " " + source, source.replace("\n", " \n", 1),
                    source.replace("\n", "\r", 1)):
        with patch.object(reader, "read_sample", return_value=changed):
            fails(check_local_source, *args)
    print("PASS project preview LF/CRLF, missing source and whitespace mismatches")


def check_lab_workers():
    for name in ("g3", "p1_state", "p2_fit"):
        script = KB / "tools" / f"check_{name}.py"
        for flag in ("0", "1"):
            result = subprocess.run([sys.executable, "-B", str(script), "--self-test"],
                                    env={**os.environ, "PYTHONUTF8": flag, "PYTHONIOENCODING": "utf-8"},
                                    capture_output=True, check=True, timeout=60)
            assert "PASS" in result.stdout.decode("utf-8")
            assert b"UnicodeDecodeError" not in result.stderr


def check_encoding():
    for flag in ("0", "1"):
        worker = KB / "examples" / "finals" / "m26" / "check.py"
        report = subprocess.run([sys.executable, "-B", str(worker)],
                                env={**os.environ, "PYTHONUTF8": flag},
                                capture_output=True, check=True, timeout=30)
        assert "PASS M26 共 34 次检查。" in report.stdout.decode("utf-8")
        result = subprocess.run([sys.executable, str(Path(check_four_weeks.__file__))],
                                env={**os.environ, "PYTHONUTF8": flag},
                                capture_output=True, encoding="utf-8", timeout=90)
        assert result.returncode == 0, result.stderr
        for week, count in enumerate([3, 2, 2, 2], 1):
            assert f"第 {week} 周参考实现通过，识别 {count} 个错例" in result.stdout
        drill = subprocess.run(
            [sys.executable, str(KB / "tools/check_drills.py"), "M17"],
            env={**os.environ, "PYTHONUTF8": flag, "PYTHONIOENCODING": "utf-8"},
            capture_output=True, encoding="utf-8", timeout=60,
        )
        assert drill.returncode == 0, drill.stderr
        assert "标题和分支" in drill.stdout and "Été" in drill.stdout and "PASS M17" in drill.stdout
    failed = subprocess.CompletedProcess([], 2, "", "示例诊断")
    with patch.object(subprocess, "run", return_value=failed):
        try:
            check_four_weeks.run(3, "dummy")
        except SystemExit as e:
            assert "第 3 周（退出码 2）示例诊断" in str(e)
        else:
            raise AssertionError("子进程错误未传递")
    print("PASS PYTHONUTF8=0/1, nine rejected implementations and child diagnostics")


def check_windows_venv_service():
    if os.name != "nt":
        return
    replay = KB / "examples" / "finals" / "m27" / "replay.py"
    with tempfile.TemporaryDirectory() as directory:
        subprocess.run([sys.executable, "-m", "venv", "--without-pip", directory],
                       check=True, timeout=60)
        python = Path(directory) / "Scripts" / "python.exe"
        result = subprocess.run([str(python), "-B", "-X", "utf8", str(replay)],
                                stdout=subprocess.PIPE, encoding="utf-8", check=True, timeout=60)
        assert "shared history and service checks OK" in result.stdout
    print("PASS M27 Windows venv service PID and report recovery")


def check_links():
    for file in ["README.md", "零基础前四周学习路线.md"]:
        header = (KB / file).read_text(encoding="utf-8").splitlines()[2]
        links = dict(re.findall(r"\[([^]]+)\]\(([^)]+)\)", header))
        for label, path, title, anchor in [
            ("拆分自测（第 3 讲）", "知识体系补全/编程第一步/03.md", "独立题", "独立题"),
            ("W1 统计器验收", "topics/Python 与数据科学/从输入到可验证的小程序.md",
             "第 3 次 独立验收", "第-3-次-独立验收"),
        ]:
            assert unquote(links[label]) == path + "#" + anchor, file
            assert "## " + title in (KB / path).read_text(encoding="utf-8").splitlines(), title
    print("PASS both W1 entry points and anchors")


def check_cli_output_bytes():
    for name in ("nonnegative_weighted_route", "unweighted_route_workflow", "count_target_subarrays"):
        checker = KB / "tools" / f"check_{name}.py"
        subprocess.run([sys.executable, "-B", "-X", "utf8", str(checker)], check=True, timeout=60)


def examples():
    for doc in ["项目交付.md", *[folder + "/算法推演/" + name + ".md"
                             for folder in ["知识体系补全", "answers"] for name in ["scan", "pair"]]]:
        samples = re.findall(r"```python\n(.*?)```", (KB / doc).read_text(encoding="utf-8"), re.S)
        assert samples, doc
        ns = {}
        for source in samples:
            exec(compile(source, doc, "exec"), ns)
        if doc.endswith("/pair.md") and "best_load" in ns:
            for size in range(6):
                for values in combinations_with_replacement(range(5), size):
                    for limit in range(10):
                        oracle = max((a + b for a, b in combinations(values, 2) if a + b <= limit), default=None)
                        assert ns["best_load"](values, limit) == oracle
    print("PASS project examples and algorithm lessons")


def check_report_handoff():
    script = KB / "examples/finals/m13/replay.py"
    # A non-ASCII temp path exercises the byte count in the Windows rename request.
    with TemporaryDirectory(prefix="M13-月-") as folder:
        result = subprocess.run(
            [sys.executable, "-B", "-X", "utf8", str(script)], cwd=folder,
            env={**os.environ, "TEMP": folder, "TMP": folder, "TMPDIR": folder},
            capture_output=True, encoding="utf-8", timeout=60, stdin=subprocess.DEVNULL,
        )
        assert result.returncode == 0, result.stdout + result.stderr
        assert not list(Path(folder).iterdir()), "M13 left files behind"
    lines = result.stdout.splitlines()
    assert lines.count("saved handle ['B', '13']") == 4
    assert lines.count("A after=['A', '20'], stage=False") == 2
    assert lines.count("A after=['B', '13'], stage=False") == 2
    print("PASS M13 LF/CRLF, open reader, failed writers and cleanup")


if __name__ == "__main__":
    check_topic_paths()
    check_project_sample_endings()
    check_windows_venv_service()
    check_links()
    check_lab_workers()
    examples()
    check_cli_output_bytes()
    check_encoding()
    check_report_handoff()
