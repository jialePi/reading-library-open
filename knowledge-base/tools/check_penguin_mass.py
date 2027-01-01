"""Verify the four fits via normal equations and rescore the pinned rows independently."""
import csv
from fractions import Fraction
import hashlib
import json
from math import isclose
import subprocess
import sys

from project_checks import KB, need, fails

EXAMPLE = KB / "examples" / "research_penguins"
sys.path.insert(0, str(EXAMPLE))
import mass_ablation as study


def check_model(name, model, train, holdout):
    slope = Fraction(model["slope"])
    offsets = {s: Fraction(value) for s, value in model["intercepts"].items()}
    grouped = name in ("species", "both")
    need(set(offsets) == ({"Adelie", "Chinstrap", "Gentoo"} if grouped else {"all"}), name)

    def errors(rows):
        for line, r in rows:
            species = r[2].split()[0]
            length = int(r[11])
            e = offsets[species if grouped else "all"] + slope * length - int(r[12])
            yield line, species, length, e

    # For this full-rank design, zero residual dot products identify the unique fit.
    fitted = list(errors(train))
    for group in offsets:
        need(sum(e for _, s, _, e in fitted if s == group or group == "all") == 0, name + " 截距")
    if name in ("flipper", "both"):
        need(sum(x * e for _, _, x, e in fitted) == 0, name + " 斜率")
    else:
        need(slope == 0, name + " 不该使用鳍长")

    for group, n in (("all", 119), ("Adelie", 52), ("Chinstrap", 24), ("Gentoo", 43)):
        residual = {i: e for i, s, _, e in errors(holdout) if s == group or group == "all"}
        result = model["test"][group]
        worst = max(residual, key=lambda i: abs(residual[i]))
        need(result["n"] == len(residual) == n and result["worst_line"] == worst, name + group)
        for key, value in (("mae_g", sum(map(abs, residual.values())) / n),
                           ("bias_g", sum(residual.values()) / n),
                           ("worst_signed_g", residual[worst])):
            need(isclose(result[key], value, rel_tol=0, abs_tol=0.00000051), name + group + key)


def main():
    raw = (EXAMPLE / "penguins_raw.csv").read_bytes()
    result = json.loads(subprocess.check_output([sys.executable, "-B", str(EXAMPLE / "mass_ablation.py")],
                                                timeout=15))
    need(result["source_sha256"] == hashlib.sha256(raw).hexdigest() ==
         "144f623143c9360fd77322a4f86acb06dc198814dbd2669724c63e6457b907bd", "原始数据版本不同")
    need(result["included"] == {"PAL0708": 109, "PAL0809": 114, "PAL0910": 119} and
         result["excluded_lines"] == [5, 273], "纳入规则错误")
    rows = list(csv.reader(raw.decode("utf-8-sig").splitlines()))[1:]
    pairs = [(i, r) for i, r in enumerate(rows, 2) if i not in (5, 273)]
    train = [(i, r) for i, r in pairs if r[0] != "PAL0910"]
    holdout = [(i, r) for i, r in pairs if r[0] == "PAL0910"]
    models = result["models"]
    for name in ("mean", "species", "flipper", "both"):
        check_model(name, models[name], train, holdout)

    # Reweight the same errors without fitting again. The ranking should reverse.
    gains = {s: models["both"]["test"][s]["mae_g"] - models["flipper"]["test"][s]["mae_g"]
             for s in ("Adelie", "Gentoo", "Chinstrap")}
    rest = (52 * gains["Adelie"] + 43 * gains["Gentoo"]) / 95
    need([round((1-p) * rest + p * gains["Chinstrap"], 2) for p in (.03, .05)] == [2.77, -0.89],
         "占比改变后的排序")
    need(round(100 * rest / (rest - gains["Chinstrap"]), 4) == 4.5141, "打平占比")

    # Alter only the held-out masses in memory. Every mean signed error must drop by 100.
    _, _, changed = study.read_pinned()
    for line, row in holdout:
        changed[line - 2]["Body Mass (g)"] = str(int(row[12]) + 100)
    for name, new in study.experiment(changed)["models"].items():
        old = models[name]
        need(all(new[key] == old[key] for key in ("slope", "intercepts")), name + " 留出数据泄漏")
        need(isclose(new["test"]["all"]["bias_g"], old["test"]["all"]["bias_g"] - 100), name)
    fails(study.fit, [(1, "A", 2, 5), (2, "B", 7, 6)], True, True)
    print("PASS 企鹅体重消融 · 4 组最小二乘条件、119 行留出复算、改权、改动留出标签与组内零变化")


if __name__ == "__main__":
    main()
