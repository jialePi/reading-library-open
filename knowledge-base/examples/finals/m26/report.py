"""M26 的参考实现。直接运行只在临时目录生成演练报告。"""

import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory

GOALS = ((2, 10, 8), (5, 12, 6))


def parse(raw):
    """字典键表示一天的一位读者。没有键和键对应 None 含义不同。"""
    text = raw.decode("utf-8").replace("\r\n", "\n")
    if "\r" in text:
        raise ValueError("发现单独的回车符")
    lines = text.removesuffix("\n").split("\n")
    if lines[0] != "reader\tday\tdone" or len(lines) == 1:
        raise ValueError("表头错误或没有数据")
    records = {}
    pattern = re.compile(r"([0-9]{1,3})\t([123])\t(0|[1-9][0-9]?|\?)")
    for n, line in enumerate(lines[1:], 2):
        match = pattern.fullmatch(line)
        if not match:
            raise ValueError(f"第 {n} 行格式错误")
        reader, day, count = match.groups()
        key = reader, int(day)
        value = None if count == "?" else int(count)
        if key in records and records[key] != value:
            raise ValueError(f"第 {n} 行与已有记录冲突")
        records[key] = value
    return records


def stats(values):
    known = [v for v in values if v is not None]
    total = sum(known)
    return {"seen": len(values), "known": len(known), "total": total,
            "mean": total / len(known) if known else None}


def build(records):
    rows = []
    grid = []
    for reader in sorted({key[0] for key in records}):
        keys = [(reader, day) for day in (1, 2, 3)]
        present = [records[k] for k in keys if k in records]
        rows.append({"reader": reader, **stats(present)})
        grid.append([records.get(k) for k in keys])

    # 同一方案的三个门槛在每个读者的行上重复。
    passed = [
        [[None if v is None else int(v >= target)
          for v, target in zip(row, goals)] for row in grid]
        for goals in GOALS
    ]
    return {"rows": rows, "overall": stats(list(records.values())), "passed": passed}


def publish(src, dst):
    # 先完成校验、计算与编码，再接触结果文件所在目录。
    result = build(parse(src.read_bytes()))
    data = (json.dumps(result, allow_nan=False) + "\n").encode("utf-8")
    with TemporaryDirectory(dir=dst.parent) as folder:
        staged = Path(folder) / "report.json"
        staged.write_bytes(data)
        staged.replace(dst)


if __name__ == "__main__":
    with TemporaryDirectory() as folder:
        output = Path(folder) / "report.json"
        publish(Path(__file__).with_name("activity.tsv"), output)
        print(output.read_text(encoding="utf-8"), end="")
