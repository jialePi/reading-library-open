"use strict";

// Match a specific observable result. Ambiguous failures keep the normal retry.
const reviewMistakes = (() => {
  const cases = {
    zero: ["W1", "漏计零值", "0 分钟也占一条，条数加一，总和不变。"],
    empty: ["W1", "把空项当零", "空字段表示缺失，整行应抛出 ValueError。数字 0 才是有效记录。"],
    tie: ["W1.peak", "并列最大值取末次", "从 1 开始数。再遇到相等的最大值时保留第一次的位置。"]
  };
  function valid(id, cause) {
    return typeof cause === "string" && Object.hasOwn(cases, cause) && cases[cause][0] === id;
  }
  function stats(ns) {
    return "(" + [ns.length, ns.reduce((a,b) => a + b, 0), Math.max(...ns)].join(", ") + ")";
  }
  function diagnose({task, reason, input, expected, actual}) {
    if (reason !== "wrong" || !["summarize","first_peak"].includes(task) ||
        typeof input !== "string" || input.length > 512) return;
    const fields = input.split(",").map(s => s.trim());
    if (!fields.every(s => /^[0-9]{0,9}$/.test(s))) return;
    const ns = fields.map(Number);
    if (fields.includes("")) {
      if (task === "summarize" && expected === "ValueError" && actual === stats(ns)) return "empty";
    } else if (task === "summarize") {
      const kept = ns.filter(n => n !== 0);
      if (kept.length && kept.length < ns.length && expected === stats(ns) &&
          actual === stats(kept)) return "zero";
    } else {
      const peak = Math.max(...ns), first = ns.indexOf(peak), last = ns.lastIndexOf(peak);
      if (first !== last && expected === String(first + 1) && actual === String(last + 1)) return "tie";
    }
  }

  // The seed is a public exercise number, independent of the learner's data.
  function generate(cause, seed) {
    if (!Object.hasOwn(cases, cause) || !Number.isInteger(seed) || seed < 1 || seed > 9999) {
      throw new RangeError("题号应在 1 到 9999 之间");
    }
    const a = 1 + seed % 23, b = 24 + Math.floor(seed / 23) % 19;
    const peak = 43 + Math.floor(seed / 437);
    const ns = cause === "tie" ? (seed % 3 ? [peak, a, peak, b] : [a, peak, peak, b])
                                : [a, cause === "zero" ? 0 : "", b, peak];
    const offset = seed % ns.length;
    const values = ns.slice(offset).concat(ns.slice(0, offset));
    return {task:cause === "tie" ? "first_peak" : "summarize", input:values.join(",")};
  }

  function practice(cause) {
    const panel = node("dialog", "review-variant");
    panel.setAttribute("aria-labelledby", "variant-heading-w1");
    const heading = node("h2", "", "同类新题 · " + cases[cause][1]);
    heading.id = "variant-heading-w1";
    const number = node("span"), sample = node("code"), code = node("textarea");
    code.rows = 7;
    code.spellcheck = false;
    code.autocomplete = "off";
    code.setAttribute("aria-label", "同类题 Python 函数");
    const result = node("div", "review-verdict");
    result.setAttribute("role", "status");
    const run = action("核对这组输入", submit, "primary");
    let problem, cancel, seed = 1 + Math.floor(Math.random() * 9999);
    function reset() {
      cancel?.();
      cancel = null;
      run.disabled = false;
      result.replaceChildren();
    }
    function draw() {
      reset();
      problem = generate(cause, seed);
      number.textContent = "第 " + seed + " 组";
      sample.textContent = JSON.stringify(problem.input);
      code.placeholder = "def " + problem.task + "(raw):";
    }
    function submit() {
      if (!code.value.trim()) return code.focus();
      run.disabled = true;
      result.textContent = "正在本页运行…";
      cancel = firstLab.lessonAttempt({...problem, code:code.value, mode:"run"}, data => {
        cancel = null;
        run.disabled = false;
        result.replaceChildren(node("strong", "", data.passed ? "这组通过" : "这组未通过"));
        if (data.running) {
          result.append(node("p", "", "预期 " + data.expected + " · 实际 " + data.actual));
        } else result.append(node("p", "", data.message || "请检查函数名和语法。"));
        result.append(node("p", "", cases[cause][2]));
      });
    }
    code.oninput = reset;
    const bar = node("div", "review-origin");
    bar.append(number, action("换一组", () => { seed = seed % 9999 + 1; draw(); }, "text-link"),
      action("关闭", () => panel.close(), "text-link"));
    panel.append(heading, bar, node("p", "", cause === "tie"
      ? "实现 first_peak(raw)，返回最大值首次出现的位置，从 1 开始。"
      : "实现 summarize(raw)，返回 (条数, 总分钟数, 最大值)。每项为 1 到 9 位十进制数字，非法输入抛出 ValueError。"),
      sample, code, run, result, node("small", "", "只核对当前输入。关闭即清除代码，原题记录和复测日期保持不变。"));
    panel.onclose = () => { reset(); panel.remove(); };
    draw();
    document.body.append(panel);
    panel.showModal();
    code.focus();
  }
  return {valid, diagnose, generate, practice, label:cause => cases[cause][1]};
})();
