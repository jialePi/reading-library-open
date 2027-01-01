"""Run both functions in your own G1 download. This executes the supplied Python file."""
import argparse
from pathlib import Path
import runpy


def check(program):
    namespace = runpy.run_path(str(program))
    for name, value in [("parse_minutes", 25), ("parse_peaks", 20)]:
        function = namespace.get(name)
        if not callable(function):
            raise SystemExit(f"找不到 {name}(text)，请确认下载了 G1 的两个函数。")
        for sep, end in [("\n", "\n"), ("\r\n", "\r\n"), ("\n", "")]:
            sample = sep.join(["subject\tminutes", "Math\t20", "Math\t5"]) + end
            actual = function(sample)
            expected = (2, 25, {"Math": value})
            if actual != expected:
                raise SystemExit(f"{name}({sample!r}) 应返回 {expected}，实际为 {actual!r}")
        print(f"PASS {name} · 2 条记录，合计 25，Math 为 {value}")
    print("本次只复查函数。完整文件程序还要用 check_g1.py 验收。")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("download", type=Path)
    args = parser.parse_args()
    if not args.download.is_file():
        parser.error("请把下载的 G1 文件放到当前目录，或传入其实际路径。")
    check(args.download)
