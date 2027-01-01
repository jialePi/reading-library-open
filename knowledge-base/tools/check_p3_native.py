"""Compile only trusted local submissions. No external packages."""
import argparse
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

from project_checks import block, need

TOOL = {".rs": ("rust", "rustc", "--edition=2021", "-D", "warnings"),
        ".cpp": ("cpp", "c++", "-std=c++17", "-Wall", "-Wextra", "-Werror", "-pedantic")}


def test(source, folder):
    language, *command = TOOL[source.suffix]
    binary = Path(folder) / "machine"
    subprocess.run([*command, source, "-o", binary], check=True, timeout=20)
    cases = [([], None), (["1", "2"], None), (["9\v4\r1 - -"], 6), (["9 4 - 1 -"], 4),
             (["\t0\n1 -"], -1), (["1 "*8 + "+ "*7], 8), (["1 "*9 + "+ "*8], None),
             (["0 " + "1 + "*31], 31), (["0 " + "1 + "*32], None)]
    cases.extend(([s], None) for s in ("", "3 +", "1 2", "12", "１", "+", "1 1 + ?"))
    cases.extend(([f"{a} {b} - {c} +"], a-b+c) for a in range(4) for b in range(4) for c in range(4))
    for args, value in cases:
        p = subprocess.run([binary, *args], capture_output=True, timeout=2)
        expected = (2, b"") if value is None else (0, f"{value}\n".encode())
        need((p.returncode, p.stdout) == expected, f"{args!r} 应为 {expected!r}")
    print(f"PASS {language} {len(cases)} 组")


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    group = cli.add_mutually_exclusive_group(required=True)
    group.add_argument("file", nargs="?", type=Path)
    group.add_argument("--self-test", action="store_true")
    args = cli.parse_args()
    with TemporaryDirectory() as tmp:
        if args.file:
            need(args.file.suffix in TOOL, "需要 .rs 或 .cpp")
            test(args.file.resolve(), tmp)
        else:
            for suffix, (language, compiler, *_) in TOOL.items():
                if not shutil.which(compiler):
                    print(f"SKIP 缺少 {compiler}，没有验证 {language}")
                    continue
                path = Path(tmp) / ("stack" + suffix)
                path.write_text(block("P3-native", language), encoding="utf-8")
                test(path, tmp)
