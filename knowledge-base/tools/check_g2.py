"""G2 练习。在临时 Git 仓库中运行自己的 Bash 作答，勿执行不可信脚本。"""

import argparse
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory


def check(script, label, filename, rows):
    with TemporaryDirectory(prefix="g2-") as directory:
        folder = Path(directory)
        # Avoid inherited Git paths, user hooks, aliases and shell startup scripts.
        env = {
            "PATH": os.environ["PATH"], "HOME": directory, "LC_ALL": "C",
            "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull,
            "GIT_TERMINAL_PROMPT": "0", "G2_LAB": "1",
        }

        def run(*command):
            try:
                return subprocess.run(command, cwd=folder, env=env, stdin=subprocess.DEVNULL,
                                      capture_output=True, text=True, encoding="utf-8",
                                      errors="replace", timeout=10)
            except subprocess.TimeoutExpired:
                raise SystemExit(f"{label} 超时，请检查命令是否在等待输入。")

        def git(*args):
            result = run("git", *args)
            if result.returncode:
                raise SystemExit(f"{label} Git 操作失败：{result.stderr[:300]}")
            return result.stdout

        def require(ok, message):
            if not ok:
                raise SystemExit(f"{label}：{message}")

        git("init", "-q", "--template=")
        git("config", "user.name", "G2 Practice")
        git("config", "user.email", "g2@example.invalid")
        report = folder / "report.txt"
        report.write_text("pending\n", encoding="utf-8")
        git("add", "--", "report.txt")
        git("commit", "-qm", "baseline")
        baseline = git("rev-parse", "HEAD").strip()
        if rows is not None:
            (folder / filename).write_text(rows, encoding="utf-8")

        result = run("bash", "--noprofile", "--norc", "-c", script, "g2.sh", filename)
        if result.stdout:
            print(result.stdout[:1000], end="")
        head = git("rev-parse", "HEAD").strip()
        if rows is None:
            require(result.returncode != 0, "文件不存在时管道仍返回成功。检查 pipefail。")
            require(result.stderr.strip(), "请保留失败诊断。")
            require(head == baseline, "读取失败时不应提交。")
        else:
            require(result.returncode == 0,
                    f"脚本退出 {result.returncode}。{result.stderr[:300]}")
            require(git("rev-list", "--parents", "-1", "HEAD").split() == [head, baseline],
                    "应在初始版本上新增一次提交。")
            expected = "".join(name + "\n" for name in sorted(
                {row.split("\t")[0] for row in rows.splitlines()}))
            require(git("ls-tree", "--name-only", "HEAD") == "report.txt\n",
                    "只提交 report.txt，保留输入与草稿为未跟踪文件。")
            require(git("show", "HEAD:report.txt") == expected,
                    f"提交中的报告应为 {expected!r}，检查分列、排序、去重和暂存时机。")
            draft = folder / "before.txt"
            require(draft.is_file() and draft.read_bytes() == (expected + "draft\n").encode(),
                    "请在恢复之前把追加了 draft 的报告保存为 before.txt。")
        require(git("status", "--porcelain", "--untracked-files=no") == "",
                "跟踪文件仍有改动。检查暂存与恢复步骤。")
        print(f"PASS G2 · {label}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("practice", type=Path, help="根目录的 g2.sh")
    parser.add_argument("--challenge", action="store_true", help="加测新输入与缺文件")
    args = parser.parse_args()
    if not args.practice.is_file():
        parser.error(f"找不到 {args.practice}。")
    for command in ("bash", "git", "cut", "sort"):
        if not shutil.which(command):
            parser.error(f"需要 {command}，请先检查本机工具。")
    script = args.practice.read_text(encoding="utf-8")
    check(script, "排序、暂存与恢复", "study log.tsv", "Math\t5\nCode\t3\nMath\t2\n")
    if args.challenge:
        check(script, "新路径与重复记录", "new [1].tsv",
              "a\t0\nC plus\t1\nA\t4\nC plus\t7\n")
        check(script, "读取失败", "missing file.tsv", None)
    print("另交命令解释、量词否定、反例和归纳证明。")


if __name__ == "__main__":
    main()
