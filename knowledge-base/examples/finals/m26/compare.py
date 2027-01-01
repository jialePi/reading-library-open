"""M26 选做。用 pandas 与 NumPy 独立复算随附的有效样本。"""

import hashlib
import io
from pathlib import Path
import runpy
import sys


def compare(pd, np):
    folder = Path(__file__).resolve().parent
    raw = (folder / "activity.tsv").read_bytes()
    print("Python", sys.version.split()[0], "pandas", pd.__version__, "NumPy", np.__version__)
    print("SHA-256", hashlib.sha256(raw).hexdigest())
    # 只对照题给合法文件。未代替严格解析器做输入校验。
    table = pd.read_csv(io.BytesIO(raw), sep="\t", encoding="utf-8",
                        dtype=str, keep_default_na=False, na_filter=False)
    table = table.drop_duplicates().copy()
    assert not table.duplicated(["reader", "day"]).any()
    table["done"] = table["done"].replace("?", pd.NA).astype("Int64")

    def stats(s):
        return {"seen": int(s.size), "known": int(s.count()), "total": int(s.sum()),
                "mean": float(s.mean()) if s.count() else None}

    rows = [{"reader": reader, **stats(s)}
            for reader, s in table.groupby("reader", sort=True)["done"]]
    grid = table.pivot(index="reader", columns="day", values="done")
    grid = grid.reindex(index=[r["reader"] for r in rows], columns=["1", "2", "3"])
    values = grid.to_numpy(dtype=float, na_value=np.nan)
    goals = np.array([[[2, 10, 8]], [[5, 12, 6]]])
    passed = np.where(np.isnan(values), None, (values >= goals).astype(int))
    assert passed.shape == (2, 3, 3)
    got = {"rows": rows, "overall": stats(table["done"]), "passed": passed.tolist()}
    ref = runpy.run_path(str(folder / "report.py"))
    assert got == ref["build"](ref["parse"](raw))
    print("PASS 读者汇总、全表汇总与达标表逐项一致", passed.shape)


if __name__ == "__main__":
    try:
        import numpy
        import pandas
    except ModuleNotFoundError:
        print("跳过选做复核。可使用标准库运行 report.py 和 check.py。")
    else:
        compare(pandas, numpy)
