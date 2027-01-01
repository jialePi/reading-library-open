"""G1 文件练习。会在本机运行作答，只检查自己编写的 Python 文件。"""

import argparse
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("practice", type=Path)
    parser.add_argument("--challenge", action="store_true", help="加测 --peaks 模式")
    args = parser.parse_args()
    if not args.practice.is_file():
        parser.error(f"找不到 {args.practice}，请检查路径。")
    program = args.practice.resolve()
    tested = 0
    with TemporaryDirectory() as directory:
        path = Path(directory) / "study log.tsv"

        def run(data, output=None, line=None, peaks=False):
            nonlocal tested
            tested += 1
            if data is not None:
                path.write_bytes(data if isinstance(data, bytes) else data.encode("utf-8"))
            source = path if data is not None else path.with_name("missing.tsv")
            cmd = [sys.executable, "-I", "-X", "utf8", str(program), str(source)]
            if peaks:
                cmd.append("--peaks")
            try:
                result = subprocess.run(cmd, cwd=directory, stdin=subprocess.DEVNULL,
                                        capture_output=True, text=True, encoding="utf-8",
                                        errors="replace", timeout=5)
            except subprocess.TimeoutExpired:
                raise SystemExit(f"第 {tested} 例超时，请检查循环和输入读取。")
            want = 0 if output is not None else 2
            ok = result.returncode == want and result.stdout == (output or "")
            if output is None:
                ok = ok and bool(result.stderr.strip()) and "Traceback" not in result.stderr
                if line:
                    ok = ok and bool(re.search(rf"\bline {line}\b", result.stderr))
            else:
                ok = ok and not result.stderr
            if not ok:
                note = f"错误提示含 line {line}" if line else "错误提示非空" if want else "错误流为空"
                raise SystemExit(
                    f"第 {tested} 例{' --peaks' if peaks else ''} 输入 {data!r}（None 表示缺文件）\n"
                    f"应退出 {want}，标准输出 {(output or '')!r}，{note}。\n"
                    f"实际退出 {result.returncode}，标准输出 {result.stdout[:250]!r}，"
                    f"错误流 {result.stderr[:250]!r}。"
                )

        header = "subject\tminutes\n"
        sample = header + "Z\t05\nA\t0\n Z \t 3 \nz\t1"
        run(sample, "4 records; 9 minutes\nA: 0\nZ: 8\nz: 1\n")
        run("subject\tminutes\r\n数学\t0\r\n", "1 records; 0 minutes\n数学: 0\n")
        run(header + "A\t999999999\nA\t1\n", "2 records; 1000000000 minutes\nA: 1000000000\n")
        run(None)
        run(b"subject\tminutes\nA\t\xff\n")
        run("", line=1)
        run("name\tminutes\nA\t7", line=1)
        run(header, line=2)
        for bad in ("", "A", "A\t3\t", " \t5", "A\t", "A\t-1", "A\t1.0",
                    "A\t1_0", "A\t+3", "A\t９", "A\t0000000000"):
            run(header + "B\t7\n" + bad + "\n", line=3)
        for peaks in (False, True) if args.challenge else (False,):
            want = f"2 records; 25 minutes\nMath: {20 if peaks else 25}\n"
            for sep, end in [("\n", "\n"), ("\r\n", "\r\n"), ("\n", "")]:
                run(sep.join(["subject\tminutes", "Math\t20", "Math\t5"]) + end, want, peaks=peaks)
            run(b"subject\tminutes\rMath\t20\rMath\t5", line=1, peaks=peaks)
            run(header + "Math\t20\rMath\t5\n", line=2, peaks=peaks)
            run(header + "Math\t20\nMath\t5\r", line=3, peaks=peaks)
            run(header + "Math\t-1\nMath\t5\r", line=2, peaks=peaks)
        if args.challenge:
            run(sample, "4 records; 9 minutes\nA: 0\nZ: 5\nz: 1\n", peaks=True)
            run(header + "A\t1\nA\t2\nA\t2", "3 records; 5 minutes\nA: 2\n", peaks=True)
            run(header + "A\t1\nA\t2\nB\t-1", line=4, peaks=True)
            run(None, peaks=True)
    print(f"PASS G1 · {tested} 组文件输入。另核对自己的六组测试与失败原因。")


if __name__ == "__main__":
    main()
