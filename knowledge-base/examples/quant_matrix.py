"""第 14 天。在本地核对教学矩阵，省略文件名时只演示合成数据。"""
import argparse
import csv
from decimal import Decimal, InvalidOperation
from io import StringIO
from pathlib import Path

CAPITAL = Decimal(100_000)
FILTER = ("main", "rolling", "rolling")
CASES = (("B0", "normal"), ("B1", "normal"), ("1100", "normal"),
         ("1100", "combined"), ("1111", "normal"))
# 故意加入一条同名 extension 行，展示为什么要先筛选账户。
DEMO = """session,stage,account,rule,scenario,n,gross_usdt,fees_usdt,slippage_usdt,funding_usdt,final_equity,return_pct
main,rolling,extension,1100,normal,1,500,10,10,0,100480,0.48
main,rolling,rolling,B0,normal,0,0,0,0,0,100000,0
main,rolling,rolling,B1,normal,4,-100,30,15,-5,99850,-0.15
main,rolling,rolling,1100,normal,3,90,45,15,2,100032,0.032
main,rolling,rolling,1100,combined,2,30,30,30,-2,99968,-0.032
main,rolling,rolling,1111,normal,1,-40,9,2,1,99950,-0.05
"""


def number(row, key):
    value = Decimal(row[key])
    if not value.is_finite():
        raise ValueError(f"{key} 必须为有限数")
    return value


def check(stream):
    rows = csv.DictReader(stream)
    required = DEMO.splitlines()[0].split(",")
    fields = rows.fieldnames or []
    if len(fields) != len(set(fields)) or not set(required) <= set(fields):
        raise ValueError("表头重复或缺列，请使用示例中的 CSV 表头")
    result = {}
    for row in rows:
        if tuple(row[k] for k in ("session", "stage", "account")) != FILTER:
            continue
        key = row["rule"], row["scenario"]
        if key not in CASES:
            continue
        if None in row or None in row.values():
            raise ValueError(f"第 {rows.line_num} 行列数与表头不一致")
        if key in result:
            raise ValueError(f"重复行 {key}")
        try:
            n = int(row["n"])
            gross, fees, slip, funding, equity, pct = (
                number(row, name) for name in required[6:]
            )
        except (ValueError, TypeError, InvalidOperation) as exc:
            raise ValueError(f"第 {rows.line_num} 行数值无效") from exc
        if min(n, fees, slip) < 0:
            raise ValueError(f"笔数、手续费和滑点不能为负 {key}")
        if key[0] == "B0" and n:
            raise ValueError("空仓基线 B0 不应有成交")
        if not n and any((gross, fees, slip, funding)):
            raise ValueError(f"零成交行不应有损益或费用 {key}")
        net = gross - fees - slip + funding
        if abs(equity - CAPITAL - net) > Decimal("0.01"):
            raise ValueError(f"权益无法对账 {key}")
        if abs(100 * net / CAPITAL - pct) > Decimal("0.00001"):
            raise ValueError(f"收益率单位或数值不符 {key}")
        result[key] = n, net, pct
    missing = [k for k in CASES if k not in result]
    if missing:
        raise ValueError(f"缺少行 {missing}")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("matrix", type=Path, nargs="?", help="已有的 reports/round8/matrix.csv")
    args = parser.parse_args()
    try:
        with args.matrix.open(encoding="utf-8-sig", newline="") if args.matrix else StringIO(DEMO) as f:
            result = check(f)
    except (OSError, ValueError, csv.Error) as exc:
        parser.error(str(exc))
    print("已核对本地矩阵" if args.matrix else "教学样例，非历史收益")
    print("规则  情景      成交数    净损益 USDT     期间收益")
    for k in CASES:
        n, net, pct = result[k]
        print(f"{k[0]:4}  {k[1]:8} {n:6} {net:14.2f} {pct:+11.4f}%")
    full = result["1111", "normal"][2]
    for baseline in ("B0", "B1"):
        delta = full - result[baseline, "normal"][2]
        print(f"1111 相对 {baseline} {delta:+.2f} 个百分点")


if __name__ == "__main__":
    main()
