"""复制所需文件后离线构建，避免在学习目录生成 lock 与 target。"""
from pathlib import Path
from shutil import copy2, copytree
from subprocess import run
from tempfile import TemporaryDirectory


def copy_crate(src, dst):
    dst.mkdir(parents=True)
    copy2(src / "Cargo.toml", dst)
    copytree(src / "src", dst / "src")
    if (src / "tests").is_dir():
        copytree(src / "tests", dst / "tests")


def check(tmp):
    source = Path(__file__).resolve().parent
    project = tmp / "finals" / "m17"
    copy_crate(source, project)
    copy_crate(source.parents[1] / "rust_record_summary", tmp / "rust_record_summary")
    run(["cargo", "test", "--offline"], cwd=project, check=True)
    path = tmp / "hours.csv"
    for data, code, output, error in [
        (b"r,2\ns,7\nr,3\nt,4\n", 0, b"count=2 total=12\n", b""),
        (b"x,1\n\xff", 2, b"", b"InvalidUtf8"),
        (b"x,1\nx,0", 2, b"", b"BadRow(2)"),
    ]:
        path.write_bytes(data)
        result = run(["cargo", "run", "--offline", "--quiet", "--", str(path)],
                     cwd=project, capture_output=True)
        if (result.returncode != code or result.stdout != output
                or (error and error not in result.stderr)
                or (not error and result.stderr)):
            raise AssertionError(result)
    print("PASS: CLI")


if __name__ == "__main__":
    with TemporaryDirectory() as directory:
        check(Path(directory))
