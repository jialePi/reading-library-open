"""Compare the four browser demonstrations with independent Python calculations."""
from bisect import bisect_left, bisect_right
from itertools import combinations_with_replacement, product
import json
import shutil
import subprocess

from project_checks import KB, need
from study_minutes import summarize_minutes


def cases():
    fields = ("0", " 2 ", "006", "", "５", "4.3", "5_6", "1234567890", "1", "+2", "\u30002", "\ufeff6")
    for n in range(1, 4):
        for tokens in product(fields, repeat=n):
            raw = ",".join(tokens)
            try:
                count, total = summarize_minutes(raw)
                expected = {"已读条数": count, "总分钟": total}
            except ValueError:
                expected = {"整行结果": "拒绝"}
            yield 0, raw, "", expected

    for n in range(17):
        capacity = 1 << (max(1, n) - 1).bit_length()
        yield 1, str(n), "", {"已追加": n, "容量": capacity, "累计搬移": capacity - 1}

    for n in range(1, 6):
        for a in product(range(-2, 3), repeat=n):
            best = max(sum(a[i:j]) for i in range(n) for j in range(i + 1, n + 1))
            ending = max(sum(a[i:]) for i in range(n))
            yield 2, ",".join(map(str, a)), "", {"以当前项结尾的最大和": ending, "迄今最大和": best}

    for n in range(8):
        for a in combinations_with_replacement(range(-2, 3), n):
            for x in range(-3, 4):
                expected = f"[{bisect_left(a, x)}, {bisect_right(a, x)})"
                yield 3, ",".join(map(str, a)), str(x), {"结果区间": expected}


def main():
    node = shutil.which("node")
    if not node:
        print("SKIP 未找到 Node.js，未对照交互推演的计算结果。阅读与练习不需要 Node.js。")
        return
    page = (KB / "examples" / "four_weeks.html").read_text(encoding="utf-8")
    # Use only the trusted course's pure model functions, before the DOM bindings.
    model, boundary, _ = page.partition("<script>")[2].partition("const $ = id =>")
    need(boundary and "const weeks =" in model, "找不到前四周推演逻辑")
    script = model + """
    const assert = require("node:assert/strict");
    const tests = JSON.parse(require("node:fs").readFileSync(0, "utf8"));
    function checkBounds(steps, x) {
      const cells = steps[0].cells;
      // Linear counts give the answer independently of either binary search.
      const left = cells.filter(v => v < x).length;
      const right = cells.filter(v => v <= x).length;
      let transitions = 0;
      for (const [i, step] of steps.entries()) {
        const {lo, hi, active, next, strict, values} = step;
        const answer = strict ? right : left;
        assert.ok(0 <= lo && lo <= answer && answer <= hi && hi <= cells.length);
        assert.equal(values["待查区间"], "[" + lo + ", " + hi + ")");
        assert.equal(values["左边界"], strict ? left : undefined);
        assert.equal(values["结果区间"] !== undefined, i === steps.length - 1);
        assert.equal(next, lo === hi ? null : Math.floor((lo + hi) / 2));
        const prev = steps[i - 1];
        if (!prev || strict !== prev.strict) {
          if (prev) {
            transitions++;
            assert.equal(prev.next, null);
          }
          assert.equal(strict, !!prev);
          assert.equal(active, -1);
          assert.equal(lo, 0);
          assert.equal(hi, cells.length);
        } else {
          assert.equal(active, prev.next);
          assert.ok(hi - lo < prev.hi - prev.lo);
          assert.equal(step.lines.includes(7), active >= answer);
          assert.equal(step.lines.includes(5), active < answer);
          assert.equal(lo, active < answer ? active + 1 : prev.lo);
          assert.equal(hi, active >= answer ? active : prev.hi);
        }
        assert.equal(step.lines.includes(8), lo === hi);
      }
      assert.equal(transitions, 1);
    }
    for (const [week, raw, target, expected] of tests) {
      const steps = weeks[week].make(raw, target);
      for (const {lines} of steps) {
        assert.ok(lines.length && lines.every(n => Number.isInteger(n) && weeks[week].code[n - 1]));
      }
      if (week === 3) checkBounds(steps, Number(target));
      const last = steps[steps.length - 1].values;
      for (const [key, value] of Object.entries(expected)) {
        if (last[key] !== value) throw Error(JSON.stringify({week, raw, target, expected, last}));
      }
    }
    """
    tests = list(cases())
    subprocess.run([node, "-e", script], input=json.dumps(tests).encode(), timeout=20, check=True)
    print(f"PASS 前四周逐步推演与独立计算对照 {len(tests)} 组，核验代码行与两轮二分的每个区间")


if __name__ == "__main__":
    main()
