"""Cross-check the SDI exercise with Decimal sums and fixed regression examples."""
import csv
from decimal import Decimal as D, ROUND_HALF_UP
from fractions import Fraction
import hashlib
from itertools import product
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

DATA_DIR = Path(__file__).resolve().parents[1] / "examples" / "research_penguins"
sys.path.insert(0, str(DATA_DIR))
import table2_audit as study


def require(ok, message):
    if not ok:
        raise ValueError(message)


def independent(rows, labels):
    sums = {"FEMALE": [D(0)] * 4, "MALE": [D(0)] * 4}
    n = {"FEMALE": 0, "MALE": 0}
    for row, label in zip(rows, labels, strict=True):
        n[label] += 1
        for i, value in enumerate(row):
            sums[label][i] += value
    indices = []
    for f, m in zip(sums["FEMALE"], sums["MALE"], strict=True):
        # Compute the ratio of group means without using study.indices().
        ratio = f * n["MALE"] / (m * n["FEMALE"])
        indices.append(ratio - 1 if ratio >= 1 else 1 - 1 / ratio)
    indices.extend([sum(indices) / 4, sum(indices[:3]) / 3])
    return [int((x * 100).quantize(D(1), rounding=ROUND_HALF_UP)) for x in indices]


def main():
    data = DATA_DIR / "penguins_raw.csv"
    require(hashlib.sha256(data.read_bytes()).hexdigest() == study.model.DATA_SHA256, "CSV 版本不同")
    run = subprocess.run([sys.executable, "-B", str(DATA_DIR / "table2_audit.py")],
                         check=True, stdout=subprocess.PIPE, timeout=30)
    result = json.loads(run.stdout)
    counts = {"Adelie": (132, 5, 4, 2), "Chinstrap": (54, 0, 4, 0), "Gentoo": (112, 4, 6, 4)}
    with data.open(encoding="utf-8-sig", newline="") as stream:
        raw = list(csv.reader(stream))[1:]
    for species, expected in counts.items():
        report = result["sdi_partial_replication"][species]
        subset = [r for r in raw if r[2].split()[0] == species and r[7] == "Yes" and "NA" not in r[9:13]]
        subset.sort(key=lambda r: r[13] == "NA")
        labels = [r[13] for r in subset if r[13] != "NA"]
        values = [list(map(D, r[9:13])) for r in subset]
        n, missing = len(labels), len(subset) - len(labels)
        base = independent(values[:n], labels)
        target = report["paper_hundredths"]
        cells = sum(a == b for a, b in zip(base, target, strict=True))
        matches = sum(independent(values, labels + list(extra)) == target
                      for extra in product(("MALE", "FEMALE"), repeat=missing))
        require((n, missing, cells, matches) == expected, species)
        require((report["known_n"], report["missing_sex_n"], report["matching_cells"],
                 report["matching_all_after_completion"]) == expected, "报告不符 " + species)
        require(len(subset) == report["paper_n"] and report["assignments"] == 2**missing,
                "分母不同 " + species)
        require(base == report["complete_cases_hundredths"], "指数不符 " + species)

    # Half away from zero and a case within 0.00001 of a rounding boundary.
    require([study.hundredths(Fraction(x)) for x in ("-0.085", "0.085", "-0.0849947")] == [-9, 9, -8],
            "不要先舍入中间值")
    report = result["course_reanalysis"]
    require(report["known"] == 117 and report["rejected"] == [273], "错误的评价人群")
    require(report["missing_probabilities"] == {"258": 0.215166, "270": 0.7193808}, "未知标签的打分")
    require(list(report["validation_costs"].values()) == [22, 20, 16, 9, 10, 8, 9], "验证季选阈值")
    require(report["changed_holdout_lines"] == [107, 147, 327], "三条改变的原始记录")
    for name, expected in (("baseline", (0.5, 9, 7)), ("alternative", (0.6, 8, 9))):
        run = report[name]
        require((run["threshold"], run["fp"], run["fn"]) == expected, "错判构成 " + name)
        require(run["known_cost"] == 25 and run["costs_00_01_10_11"] == [27.5, 25.5, 28.5, 26.5],
                "未知标签成本 " + name)

    with TemporaryDirectory() as tmp:
        for name in ("table2_audit.py", "describe.py", "sex_prediction_year_holdout.py"):
            shutil.copyfile(DATA_DIR / name, Path(tmp) / name)
        (Path(tmp) / data.name).write_bytes(data.read_bytes() + b"\n")
        bad = subprocess.run([sys.executable, "-B", "table2_audit.py"], cwd=tmp,
                             capture_output=True, timeout=30)
        require(bad.returncode != 0 and b"pinned raw CSV hash mismatch" in bad.stderr and not bad.stdout,
                "变动的快照必须在报告前被拒绝")
    print("PASS 表 2 的 18 项 SDI 对照、分物种 49 种标签安排、两种判定成本与数据变动检查")


if __name__ == "__main__":
    main()
