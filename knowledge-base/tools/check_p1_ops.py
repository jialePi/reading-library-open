"""P1 Bash 重放与 Git 修复自测。仅在临时练习库中运行可信的本机作答。"""

import argparse
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory


# 单进程教学替身。每次从空账本开始，输出可能在坏行之前已经产生。
ROOM = r'''from pathlib import Path
import re
import sys

config = Path("room.cfg").read_text(encoding="ascii")
if not re.fullmatch(r"capacity=[1-9]\n", config):
    sys.exit("BAD_CONFIG")
free = int(config.strip()[-1])
seen, active = {}, {}
key = r"[A-Z][A-Z0-9]{0,7}"
for number, line in enumerate(sys.stdin.buffer, 1):
    raw = line.removesuffix(b"\n").decode("ascii")
    if not re.fullmatch(fr"BOOK {key} [1-9]|CANCEL {key} {key}|STATUS {key}", raw):
        sys.exit(f"BAD_LINE {number}")
    op, name, *args = raw.split()
    if op == "STATUS":
        if name not in seen:
            sys.exit(f"BAD_LINE {number}")
    elif name in seen:
        if seen[name][0] != raw:
            sys.exit(f"BAD_LINE {number}")
    elif op == "BOOK":
        n = int(args[0])
        reply = "FULL"
        if n <= free:
            free -= n
            active[name] = n
            reply = "BOOKED"
        seen[name] = (raw, reply)
    else:
        returned = active.pop(args[0], 0)
        free += returned
        seen[name] = (raw, "CANCELLED" if returned else "NOT_ACTIVE")
    print(name, seen[name][1])
if not seen:
    sys.exit("EMPTY_LOG")
'''

LOG = ("BOOK K1 2\nBOOK K1 2\nBOOK K3 2\nCANCEL K2 K1\n"
       "STATUS K1\nCANCEL K4 K1\nBOOK K5 3\n")
REPLIES = ("K1 BOOKED\nK1 BOOKED\nK3 FULL\nK2 CANCELLED\n"
           "K1 BOOKED\nK4 NOT_ACTIVE\nK5 BOOKED\n")
OLD = "published earlier\n"


def require(ok, message):
    if not ok:
        raise SystemExit(message)


def trial(script, *, mode="replay", log=LOG, expected=REPLIES, extra=1, demo=False):
    with TemporaryDirectory(prefix="p1 ops ") as directory:
        root = Path(directory).resolve()
        env = {"PATH": os.environ["PATH"], "HOME": str(root), "LC_ALL": "C",
               "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull,
               "GIT_CEILING_DIRECTORIES": str(root.parent), "GIT_TERMINAL_PROMPT": "0",
               "P1_OPS_LAB": "1"}

        def run(*args):
            try:
                return subprocess.run(args, cwd=root, env=env, stdin=subprocess.DEVNULL,
                                      capture_output=True, text=True, encoding="utf-8",
                                      errors="replace", timeout=8)
            except subprocess.TimeoutExpired:
                raise SystemExit(f"{mode} 超时，检查是否在等待输入。")

        def git(*args):
            proc = run("git", *args)
            require(proc.returncode == 0, f"临时库 Git 出错：{proc.stderr[:300]}")
            return proc.stdout.strip()

        def save(name, text):
            (root / name).write_text(text, encoding="utf-8")

        def read(name):
            path = root / name
            require(path.is_file(), f"{mode} 缺少 {name}。")
            return path.read_bytes().decode("utf-8")

        git("init", "-q", "--template=")
        git("config", "user.name", "Room Lab")
        git("config", "user.email", "lab@example.invalid")
        save("room.py", ROOM)
        save("room.cfg", "capacity=3\n")
        git("add", "--", "room.py", "room.cfg")
        git("commit", "-qm", "open room")
        stable = git("rev-parse", "HEAD")
        if mode == "repair":
            save("room.cfg", "capacity=zero\n")
            git("commit", "-qam", "change room settings")
            bad = git("rev-parse", "HEAD")
            for i in range(extra):
                save("notes.txt", f"later work {i}\n")
                git("add", "--", "notes.txt")
                git("commit", "-qm", "update notes")
        head = git("rev-parse", "HEAD")
        if demo:
            print(git("log", "--oneline"))
            print(git("log", "-1", "-p", "--", "room.cfg"))
            return
        src = "-requests [1].txt"
        dst = "out [2]/-receipt *.txt"
        (root / "out [2]").mkdir()
        save(dst, OLD)
        if log is not None:
            save(src, log)
        before = set(root.rglob("*")) - set((root / ".git").rglob("*"))
        proc = run("bash", "--noprofile", "--norc", "-c", script, "ops.sh", mode, src, dst)
        if expected is None:
            require(proc.returncode != 0 and proc.stderr.strip(), "replay 失败需非零退出并给出诊断。")
            require(read(dst) == OLD, "replay 失败时旧输出被替换或截断。")
        else:
            require(proc.returncode == 0, f"{mode} 意外失败。{proc.stderr[:300]}")
            require(read(dst) == expected, f"{mode} 回执不符，预期 {expected!r}。")
        require(read(src) == log if log is not None else not (root / src).exists(),
                "输入文件发生变化。")
        require(git("status", "--porcelain", "--untracked-files=no") == "",
                f"{mode} 跟踪文件有未提交修改。")
        if mode == "repair":
            new = git("rev-parse", "HEAD")
            require(git("rev-list", "--parents", "-1", "HEAD").split() == [new, head],
                    "repair 应基于当前 HEAD 新增一个撤销提交。")
            require(git("diff", "--name-only", head, new) == "room.cfg"
                    and git("rev-parse", "HEAD:room.cfg") == git("rev-parse", stable + ":room.cfg"),
                    "repair 仅应恢复原始配置，保留后续工作。")
            require(read("evidence.txt").splitlines() == [head, bad, new],
                    "repair 缺少修复前、故障、修复后三个提交号。")
            require("BAD_CONFIG" in read("failure.log") and read("before.txt") == OLD,
                    "repair 缺少复现失败和旧输出保留的证据。")
            before.update(root / name for name in ("failure.log", "before.txt", "evidence.txt"))
        else:
            require(git("rev-parse", "HEAD") == head, "replay 不应创建提交。")
        after = set(root.rglob("*")) - set((root / ".git").rglob("*"))
        require(after == before, f"{mode} 文件清单变化，请清理未发布的临时文件。")
        if mode == "repair":
            print(f"修复前 {head[:10]}，故障 {bad[:10]}，撤销后 {new[:10]}。"
                  "BAD_CONFIG 后旧报告不变，复测回执一致。")


def grade(script):
    trial(script)
    trial(script, log="BOOK A1234567 3\nSTATUS A1234567", expected="A1234567 BOOKED\n" * 2)
    for log in (LOG + "BOOK BAD 0\n", "BOOK A 1\nBOOK A 2\n", "", None):
        trial(script, log=log, expected=None)
    for count in (1, 3):
        trial(script, mode="repair", extra=count)


def self_test():
    page = Path(__file__).resolve().parents[1] / "answers" / "P1-ops.md"
    source, = re.findall(r"^```bash\n(.*?)^```", page.read_text(encoding="utf-8"), re.M | re.S)
    grade(source)
    errors = [
        ('< "$src"', '< $src', {}, "replay 意外失败"),
        ('replay() {', 'replay() {\n    : > "$dst"', {"log": LOG + "bad\n", "expected": None},
         "旧输出被替换"),
        ('git revert --no-edit "$bad"', 'git restore --source="$bad^" -- room.cfg',
         {"mode": "repair"}, "跟踪文件有未提交修改"),
    ]
    for old, new, args, clue in errors:
        require(old in source, f"请同步错例定位：{old}")
        try:
            trial(source.replace(old, new), **args)
        except SystemExit as error:
            require(clue in str(error), f"错例诊断不符：{error}")
        else:
            raise SystemExit(f"未发现错误版本：{new}")
    print(f"PASS 识别 {len(errors)} 个错误版本。")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("practice", type=Path, nargs="?", help="根目录的 ops.sh")
    group.add_argument("--demo", action="store_true", help="打印一次隔离的故障历史")
    group.add_argument("--self-test", action="store_true", help="检查参考实现和错误版本")
    args = parser.parse_args()
    for tool in ("bash", "git", "python3", "mktemp", "mv", "rm", "cp"):
        if not shutil.which(tool):
            parser.error(f"缺少 {tool}")
    if args.demo:
        trial("", mode="repair", demo=True)
        return
    if args.self_test:
        self_test()
    elif not args.practice.is_file():
        parser.error(f"找不到 {args.practice}")
    else:
        grade(args.practice.read_text(encoding="utf-8"))
    print("PASS M14 六组重放与失败检查、M27 两组临时库修复检查。")


if __name__ == "__main__":
    main()
