"""Repeat the trusted module examples whose output needs a separate comparison."""
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

from project_checks import KB, need


def snippet(number, language, folder="知识体系补全"):
    name = "M01-M15.md" if number < 16 else "M16-M30.md"
    text = (KB / folder / name).read_text(encoding="utf-8")
    part = text.split(f"## M{number:02}\n", 1)[1].split("\n## ", 1)[0]
    code, = re.findall(rf"^```{language}\n(.*?)^```", part, re.S | re.M)
    return code


def execute(*args):
    return subprocess.run(args, capture_output=True, text=True, check=True,
                          stdin=subprocess.DEVNULL, timeout=20).stdout


def shell(tmp):
    program = tmp / "args.sh"
    original = snippet(14, "sh")
    cases = (["a b", "", "*.log"], [], [""])
    for merge in (False, True):
        source = original.replace('show "$@"', 'show "$*"') if merge else original
        program.write_text(source, encoding="utf-8")
        for args in cases:
            actual = execute("sh", program, *args)
            items = [" ".join(args)] if merge else args
            expected = [f"count={len(items)}", *(f"<{item}>" for item in items)]
            need(actual.splitlines() == expected, f"M14 参数边界 {args!r}")
    print("PASS M14 六组参数转交")


def rust(tmp):
    source = snippet(17, "rust")
    replacement = snippet(17, "rust", "answers")
    start = source.index("pub fn new")
    changed = source[:start] + replacement + source[source.index("pub fn get"):]
    changed = changed.replace("Error { TooMany }", "Error { Empty, TooMany }")
    changed = changed.replace("[0, 10]", "[0, 1, 9, 10]").replace(
        "Ok(c) =>", 'Err(stock::Error::Empty) => println!("empty"),\n            Ok(c) =>')
    path = tmp / "example.rs"
    for text, expected in [(source, ["0", "too many"]), (changed, ["empty", "1", "9", "too many"])]:
        path.write_text(text, encoding="utf-8")
        execute("rustc", "--edition", "2021", path, "-o", tmp / "stock")
        need(execute(tmp / "stock").splitlines() == expected, "M17 构造函数分支")
    print("PASS M17 原例与收紧后的库存范围")


def cpp(tmp):
    source = snippet(18, "cpp")
    before, rest = source.split("    std::copy_if", 1)
    move = "    std::copy_if" + rest[:rest.index("    assert")]
    copy = before + snippet(18, "cpp", "answers") + "}\n"
    path = tmp / "demo.cpp"
    for text in (source, source.replace(move, move * 2), copy):
        path.write_text(text, encoding="utf-8")
        execute("c++", "-std=c++17", "-Wall", "-Wextra", "-pedantic", path, "-o", tmp / "demo")
        execute(tmp / "demo")
    print("PASS M18 首轮、重复移动与独立复制")


def csv_groups(tmp):
    source = snippet(26, "python")
    end = r"EU,6\n"
    cases = [
        ("", ["全表 2 3.0", "NA 1 0.0", "EU 1 6.0"]),
        (r"NA,3\nEU,\nAP,\n", ["全表 3 3.0", "NA 2 1.5", "EU 1 6.0", "AP 0 None"]),
    ]
    path = tmp / "summary.py"
    for extra, expected in cases:
        path.write_text(source.replace(end, end + extra), encoding="utf-8")
        lines = execute(sys.executable, path).splitlines()
        need(lines[1:] == expected, "M26 请分别核对全表与各地区的分母、均值和空组")
    print("PASS M26 全表、地区、有效零值与全缺失组")


if __name__ == "__main__":
    with TemporaryDirectory() as folder:
        for tool, test in (("sh", shell), ("rustc", rust), ("c++", cpp)):
            if shutil.which(tool):
                test(Path(folder))
            else:
                print(f"SKIP 缺少 {tool}，未验证 {test.__name__} 示例")
        csv_groups(Path(folder))
