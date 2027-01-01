"""用有理数独立复算三位置交互实验中的权重、贡献和输出。"""

from fractions import Fraction
from itertools import product
import json
from math import log
from pathlib import Path
import shutil
import subprocess


def cases():
    # 键是 ln(b)，查询 q 是整数。指数项可直接用分数 b**q 得到。
    bases = tuple(map(Fraction, ("1/3", "1/2", "1", "2", "3", "6")))
    values = ((2, 6, 100), (-4, 2, 8), (0, 0, -100), (100, -100, 0))
    for number, triple in enumerate(product(bases, repeat=3)):
        for q, row, mode in product(range(-2, 3), range(3), ("causal", "late", "open")):
            v = values[(number + q + row) % len(values)]
            end = row + 1 if mode == "causal" else 3
            numerators = [b ** q if i < end else Fraction(0) for i, b in enumerate(triple)]
            p = [n / sum(numerators) for n in numerators]
            keep = 3 if mode == "open" else row + 1
            weights = [x if i < keep else Fraction(0) for i, x in enumerate(p)]
            terms = [w * x for w, x in zip(weights, v)]
            scores = [q * log(b) if i < end else None for i, b in enumerate(triple)]
            answer = {
                "scores": scores,
                "raw": list(map(float, p)),
                "weights": list(map(float, weights)),
                "terms": list(map(float, terms)),
                "mass": float(sum(weights)),
                "output": float(sum(terms)),
            }
            yield [q, row, mode, [bases.index(b) for b in triple], v, answer]


CHECKS = r"""
const tests = JSON.parse(require("node:fs").readFileSync(0, "utf8"));
function check(actual, expected, label) {
  if (Array.isArray(expected) && Array.isArray(actual) && expected.length === actual.length) {
    expected.forEach((x, i) => check(actual[i], x, label + "[" + i + "]"));
    return;
  }
  if (typeof expected === "number" && Number.isFinite(actual) && Math.abs(expected - actual) < 1e-9) return;
  if (actual !== expected) throw Error(JSON.stringify({label, actual, expected}));
}
for (const [i, [query, row, mode, indices, values, expected]] of tests.entries()) {
  const keys = indices.map(j => keyValues[j]);
  const input = Object.freeze({query, row, mode, keys: Object.freeze(keys), values: Object.freeze(values)});
  const actual = attention(input);
  for (const name of Object.keys(expected)) check(actual[name], expected[name], i + " " + name);
  const raised = attention({...input, keys: keys.map(x => x + 1000)});
  check(raised.weights, expected.weights, i + " large offset");
  check(raised.output, expected.output, i + " stable output");
}
check(attention(scenes.basic).output, 5, "two keys");
check(attention(scenes.reverse).output, 2, "negative query");
const leak = scenes.leakScene;
const rows = compare(leak);
check(rows.map(r => r.outputs), [[4,1,76], [4,8/3,36], [4,1,-74]], "three interventions");
check(leak.values, [2,6,100], "original values");
check(leak.keys, [0,0,Math.log(6)], "original keys");
check(compare(scenes.reverse).length, 0, "no future");
for (const q of [0, -2, 1]) {
  const probes = compare({...leak, query:q, row:0, values:[-4,8,0], keys:[0,0,0]});
  check(probes.map(r => r.outputs[0]), [-4,-4,-4], "only one visible key");
  check(probes[0].outputs[1], probes[2].outputs[1], "late mask, value only");
  check(probes[2].input.values[2], 6, "change a zero value");
}
for (const [raw, value, expected] of [
    ["8/3",8/3,"correct"],[" 2.667 ",8/3,"correct"],["2.66",8/3,"retry"],
    ["−3/2",-1.5,"correct"],["1/0",1,"invalid"],["",0,"invalid"],
    ["1+1",2,"invalid"],["NaN",0,"invalid"],["1.001",1,"correct"],["1.002",1,"retry"]
]) check(prediction(raw, value), expected, "prediction " + raw);
"""


def main():
    node = shutil.which("node")
    if not node:
        print("SKIP 未找到 Node.js，未核对注意力交互推演。离线使用该页面无需 Node.js。")
        return
    page = Path(__file__).resolve().parents[1] / "examples" / "attention_lab.html"
    text = page.read_text(encoding="utf-8")
    pure, boundary, _ = text.partition("<script>")[2].partition("const $ = id =>")
    if not boundary or "function attention(" not in pure or 'id="leak"' not in text:
        raise ValueError("请检查注意力推演的计算函数与故障入口")
    tests = list(cases())
    subprocess.run([node, "-e", pure + CHECKS], check=True, timeout=20,
                   input=json.dumps(tests, allow_nan=False).encode())
    print(f"PASS 注意力实验 {len(tests)} 组，含三种掩码、极端分数、后文扰动和预测判定")


if __name__ == "__main__":
    main()
