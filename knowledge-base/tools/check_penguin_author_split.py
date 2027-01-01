"""Check the published split, five held-out scores and the rounding counterexample."""
import hashlib
import json
import subprocess
import sys

from project_checks import KB, fails, need

EXAMPLE = KB / "examples/research_penguins"
sys.path.insert(0, str(EXAMPLE))
import author_split as audit


# SHA-256 of sorted sample numbers as single bytes, directly from the six
# vectors in Kaye et al. v0.1.0, Gorman_2014_reproduction.Rmd lines 82–116.
SPLIT = {
    "Adelie": ("5f58aac4c843fa312c13a998a04555218a492d1f72ed88aaeee80fb741c8dadb",
               "efda817b6a31343da5d2d4247285a6cb73916336019fdb0cac459db4e80af59f"),
    "Chinstrap": ("efda28605b3e8f0c4afbd9922a0198c3e5166a4fac2bd353859ce9487ce3ddec",
                  "6aa4cdd7442576ee89418c848f20be6ae74935ca8cffa8b92e8a1e38605ed4d1"),
    "Gentoo": ("978241ab5e02cd1e44e2042952af5f5c89afe433cdbf2ac615e7ab1b602881bf",
               "1264a841801e3592a508ce324f859a758e6cfe3f834a1d781afa269fae153ccc"),
}

# Compare to the authors' rendered notebook. Paper Table 1 differs for two
# pseudo-R² values, and Table 2 reports different Adelie and Gentoo intercepts.
EXPECTED = {
    "Adelie": (88, 44, 77.2061, [("LDM", 0, .392, .73, 39), ("LM", .480, .308, .71, 39),
                                 ("LDFM", .539, .299, .75, 39)]),
    "Chinstrap": (36, 18, 88.8589, [("LD", 0, .374, .69, 17)]),
    "Gentoo": (74, 38, 138.7607, [("LDM", 0, .528, .84, 34)]),
}


def main():
    digest, _, rows = audit.read_pinned()
    for name, (n_train, n_test, intercept, expected) in EXPECTED.items():
        ids = audit.TEST_IDS[name]
        train, test = audit.split(reversed(rows), name, ids)
        for group, target in zip((train, test), SPLIT[name], strict=True):
            numbers = bytes(sorted(int(row["Sample Number"]) for row in group))
            need(hashlib.sha256(numbers).hexdigest() == target, f"{name} 组员不符")
        fails(audit.split, rows, name, (*ids, ids[0]))
        fails(audit.split, rows, name, (*ids, 999))
        report = audit.analyse(train, test)
        need((report["train"], report["test"], report["candidates"]) == (n_train, n_test, 15), name)
        need(round(report["averaged_intercept"], 4) == intercept, f"{name} 原单位截距")
        summary = [(m["model"], m["delta"], round(m["weight"], 3), round(m["r2_mcfadden"], 2),
                    m["correct"]) for m in report["selected"]]
        need(summary == expected, f"{name} 复算与 R 笔记不同")
        if name == "Adelie":
            a, b, c = [set(m["errors"]) for m in report["selected"]]
            need(a ^ b == {60, 90, 97, 111} and a != c and b != c, "相同正确数不等于同一批错例")

        # No holdout labels may enter model selection or parameter fitting.
        flipped = [dict(r, Sex="MALE" if r["Sex"] == "FEMALE" else "FEMALE") for r in test]
        changed = audit.analyse(train, flipped)
        need(changed["averaged_intercept"] == report["averaged_intercept"], name)
        for before, after in zip(report["selected"], changed["selected"], strict=True):
            for key in ("model", "weight", "delta_raw", "r2_mcfadden"):
                need(before[key] == after[key], "留出标签影响拟合")
            need(set(before["errors"]) ^ set(after["errors"]) == set(ids), "翻转标签")

    variant = json.loads(subprocess.check_output(
        [sys.executable, str(EXAMPLE / "author_split.py"), "--swap"], timeout=30))
    need(variant["split"] == "course_swap" and variant["source_sha256"] == digest, "变式标识")
    best, second = variant["species"]["Chinstrap"]["selected"]
    need(best["model"] == "LD" and best["correct"] == 18, "交换同季同组个体")
    need(second["model"] == "LDM" and 2.002 < second["delta_raw"] < 2.003
         and second["delta"] == 2, "阈值与舍入顺序")
    print("PASS 原分组六份名单、45 个候选模型、五行留出结果、三项平均截距、标签翻转与交换变式")


if __name__ == "__main__":
    main()
