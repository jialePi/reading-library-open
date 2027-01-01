"""Optional execution of trusted Python fences from topics, never learner files."""
import argparse
import re
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from project_checks import KB

# Each block runs separately except where the exercise continues an earlier block.
# Numbers count Python fences only, starting at one.
CONTINUATIONS = {
    ("前缀和与区间边界", 3): (2,),
    ("TCP字节流与消息边界", 2): (1,),
    ("负权最短路与负环影响范围", 3): (1, 2),
}
EXTRA = {
    ("从输入到可验证的小程序", 2): """
assert summarize_minutes("10, 0, 25") == (3, 35)
assert summarize_minutes("1,\\t2") == (2, 3)
for raw in ("", "10,,25", "1\\t2"):
    try:
        summarize_minutes(raw)
    except ValueError:
        continue
    raise AssertionError(raw)
""",
}
OUTPUT = {
    ("从输入到可验证的小程序", 1): ["25", "7"],
    ("从输入到可验证的小程序", 3): ["8", "0 1 8", "1 2 0", "2 3 0"],
    ("从输入到可验证的小程序", 4): ["这段文字非空", "10 3"],
    ("循环不变式与归纳证明", 1): ["0 0", "1 2", "2 -3", "3 1"],
    ("二分边界与重复元素", 1): ["1"],
    ("未下载教材学习单-量词顺序与反例", 1): ["(True, False)", "(True, False)"],
    ("循环状态与截断时间梯度", 1): ["full 32.0 48.0", "cut 32.0 32.0"],
    ("缓存行映射与访问轨迹", 1): ["3 5", "4 16"],
    ("词法绑定与闭包环境", 1): ["1 2 2 0 1 2"],
    ("未下载教材学习单-数据粒度与重复记录", 2): ["3 250", "2 150 3"],
    ("技术句子公式图表的论断保真", 1): ["90 110"],
}


def main():
    parser = argparse.ArgumentParser(description="复算已审阅的主题讲义 Python 示例。需要 NumPy、pandas 和 POSIX 环境。")
    parser.add_argument("--run", action="store_true", help="执行库内代码，仅用于可信版本。默认只检查语法。")
    args = parser.parse_args()
    seen = set()
    count = 0
    with TemporaryDirectory() as tmp:
        script = Path(tmp, "example.py")
        for page in sorted((KB / "topics").glob("*/*.md")):
            text = page.read_text(encoding="utf-8")
            blocks = re.findall(r"^```python\n(.*?)^```", text, re.M | re.S)
            for index, code in enumerate(blocks, 1):
                key = page.stem, index
                seen.add(key)
                count += 1
                label = f"{page.relative_to(KB)} 第 {index} 段"
                compile(code, label, "exec")
                if not args.run:
                    continue
                parts = [blocks[k-1] for k in CONTINUATIONS.get(key, ())]
                script.write_text("\n".join([*parts, code, EXTRA.get(key, "")]), encoding="utf-8")
                result = subprocess.run([sys.executable, "-I", "-X", "utf8", script], cwd=KB.parent, timeout=30,
                                        stdin=subprocess.DEVNULL, capture_output=True, encoding="utf-8")
                if result.returncode or (key in OUTPUT and result.stdout.splitlines() != OUTPUT[key]):
                    raise SystemExit(f"{label} 失败\n{result.stdout}{result.stderr}")
                print(label, "→", result.stdout.strip() or "正常退出")
    missing = (CONTINUATIONS.keys() | EXTRA.keys() | OUTPUT.keys()) - seen
    if missing:
        raise SystemExit(f"请核对讲义标题或代码块次序 {missing}")
    print(f"PASS {count} 段 Python", "已运行，未列入输出对照的示例需另查结果" if args.run else "仅语法检查")


if __name__ == "__main__":
    main()
