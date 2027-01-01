"use strict";

// The questions contain neither the suggested method nor the worked answer.
const intervalDrill = (() => {
  const input = [2, 3, 1, 2, 4, 3];
  const questions = {
    a: "一段表演的每分钟观众净增数已确定。收到多达十万次查询，每次求 [l,r) 的和。预处理 O(n)，每次 O(1)。先算 [1,4)。",
    b: "每分钟有人进场，每项都是正整数。找出总人数至少为 7 的最短连续时段，报告长度。不存在时记 0。要求 O(n) 时间、O(1) 额外空间。",
    c: "每分钟的收支可正可负，也可能为零。选一段非空连续时段，使净收入总和最大。求最大和，要求 O(n) 时间、O(1) 额外空间。"
  };
  const methods = {
    extend: "记录以当前位置结尾的最优和",
    table: "预存各个边界的累计和",
    move: "右端前进，达标后收缩左端",
    other: "其他满足复杂度的做法"
  };
  const premises = {
    positive: "移走左端一定让总和减小",
    stable: "查询间数据不变，两端差能消去之前的贡献",
    nonempty: "必须选一项，负的历史贡献可以舍弃"
  };

  function range(a, l, r) {
    const sums = [0];
    for (const x of a) sums.push(sums.at(-1) + x);
    return sums[r] - sums[l];
  }
  // Deliberately applied outside its domain in the follow-up counterexample.
  function shrink(a, target) {
    let best = Infinity, left = 0, sum = 0;
    for (let right = 0; right < a.length; right++) {
      sum += a[right];
      while (sum >= target && left <= right) {
        best = Math.min(best, right - left + 1);
        sum -= a[left++];
      }
    }
    return Number.isFinite(best) ? best : 0;
  }
  function largest(a) {
    let tail = a[0], best = tail;
    for (let i = 1; i < a.length; i++) {
      tail = Math.max(a[i], tail + a[i]);
      best = Math.max(best, tail);
    }
    return best;
  }
  const solutions = {
    a: {
      method: "table", key: "stable", result: range(input, 1, 4),
      reason: "前缀和在边界 1 与 4 分别为 2、8。用 8 − 2 消去第 0 项，不要再多读下标 4。负数也能相消。",
      follow: "若只把下标 1 的数改成 9，沿用旧表会少算多少？",
      choices: ["少算 0", "少算 6", "少算 9"], correct: 1,
      explain: "新和是 12。修改点之后的累计值都差 6，要更新数据结构或重新建表。",
      link: "topics/竞赛算法与刷题/前缀和与区间边界.md"
    },
    b: {
      method: "move", key: "positive", result: shrink(input, 7),
      reason: "正数使扩张时总和增加，收缩时减小。右端每前进一步就尽量缩短，末尾的 [4,3] 达标，单项都不够。",
      follow: "先在 [2,2,4] 上按目标 4 收缩。只把中间一项改为 −2，普通正数窗口会漏掉 [2,−2,4] 中的哪段？",
      choices: ["[0,2)", "[1,3)", "[2,3)"], correct: 2,
      explain: "第一次达标是整段。移走 2 后只剩 2，算法停下。再移走 −2 反而能升回 4，最短段是末尾单独的 4。",
      link: "知识体系补全/算法推演/window.md"
    },
    c: {
      method: "extend", key: "nonempty", result: largest(input),
      reason: "到每个位置只比较从本项重新开始与接上前一段，再更新全局最大值。这里全为正数，所以整段最优。",
      follow: "长度仍为 6，改用 [−2,−3,−1,−2,−4,−3]。最大非空段的和是多少？",
      choices: ["−1", "0", "−15"], correct: 0,
      explain: "单独取 −1 最好。初始化为 0 会偷偷允许空段。用首项初始化当前值与历史最大值。",
      link: "零基础前四周学习路线.md"
    }
  };
  function mark(id, method, key) {
    const s = solutions[id];
    return {method: method === "other" ? null : method === s.method, key: key === s.key};
  }

  function open() {
    const dialog = node("dialog", "interval-drill");
    dialog.setAttribute("aria-labelledby", "interval-title");
    const title = node("h2", "", "区间混练");
    title.id = "interval-title";
    title.tabIndex = -1;
    const panel = node("div", "interval-panel");
    const link = (text, fn) => action(text, fn, "interval-action");
    const header = node("div", "interval-header");
    header.append(title, link("退出", () => dialog.close()));
    dialog.append(header, panel);
    document.body.append(dialog);
    const leave = () => dialog.close();
    dialog.addEventListener("close", () => {
      window.removeEventListener("popstate", leave);
      dialog.remove();
    }, {once: true});
    window.addEventListener("popstate", leave);
    let order = Object.keys(questions), pos = 0;
    const results = new Map();

    function show(...items) {
      panel.replaceChildren(...items);
      dialog.scrollTop = 0;
      title.focus({preventScroll: true});
    }
    function options(legend, name, values) {
      const group = node("fieldset");
      group.append(node("legend", "", legend));
      for (const [key, text] of Object.entries(values)) {
        const label = node("label");
        const control = node("input");
        control.name = name;
        control.type = "radio";
        control.value = key;
        label.append(control, document.createTextNode(text));
        group.append(label);
      }
      return group;
    }
    function strip(values) {
      const line = node("div", "interval-values");
      values.forEach((v, i) => {
        const cell = node("div");
        cell.append(node("small", "", "i=" + i), node("strong", "", String(v)));
        line.append(cell);
      });
      return line;
    }
    function ask() {
      const id = order[pos];
      panel.dataset.id = id;
      const description = node("p", "", questions[id]);
      const method = options("选一种方法", "method", methods);
      const premise = options("勾选决定做法的依据", "basis", premises);
      const reason = node("textarea");
      reason.placeholder = "写下不变量或复杂度。选择其他方法时请说明理由。";
      reason.setAttribute("aria-label", "我的理由");
      reason.rows = 2;
      const check = link("提交判断", () => {
        const m = method.querySelector(":checked").value;
        const key = premise.querySelector(":checked").value;
        results.set(id, {...mark(id, m, key), selected: m, basis: key, note: reason.value.trim()});
        reveal(id);
      });
      function ready() {
        const choice = method.querySelector(":checked")?.value;
        check.disabled = !choice || !premise.querySelector(":checked") ||
          (choice === "other" && !reason.value.trim());
      }
      method.onchange = premise.onchange = reason.oninput = ready;
      ready();
      show(node("strong", "", "第 " + (pos + 1) + " / 3 题 · 只做练习，退出即清空"),
        strip(input), node("small", "", "下标从 0 开始。1 ≤ n ≤ 10 万，单项绝对值 ≤ 10 万。"),
        description, method, premise, reason, check);
    }
    function verdict(ok) {
      return ok === null ? "自行核对" : ok ? "符合" : "需复习";
    }
    function reveal(id) {
      const s = solutions[id], r = results.get(id);
      const card = node("section", "interval-result");
      card.append(node("strong", "", "结果 " + s.result + " · " + methods[s.method]),
        node("p", "", "选法" + verdict(r.method) + " · 依据" + verdict(r.key)),
        node("p", "", premises[s.key] + "。" + s.reason));
      if (r.note) card.append(node("p", "", "你的理由 · " + r.note));
      card.append(node("small", "", "自查时说明每一步保留什么、哪条输入限制使它成立，并逐项核对最坏时间与空间。其他做法满足同样约束也可以。"));
      const choices = options(s.follow, "change", s.choices);
      const confirm = link("核对变式", () => {
        const picked = Number(choices.querySelector(":checked").value);
        r.changed = picked === s.correct;
        choices.disabled = true;
        confirm.replaceWith(node("p", "", (r.changed ? "判断正确。" : "再检查边界。") + s.explain));
        const next = link(pos === 2 ? "查看回顾" : "下一题", () => {
          if (++pos < order.length) ask();
          else recap();
        });
        panel.append(next);
        next.focus();
      });
      confirm.disabled = true;
      choices.onchange = () => { confirm.disabled = false; };
      show(card, choices, confirm);
    }
    function recap() {
      const list = node("div", "interval-recap");
      for (const id of order) {
        const r = results.get(id), s = solutions[id];
        const line = node("section", "interval-result");
        line.append(node("strong", "", questions[id].split("。")[0]),
          node("p", "", "选法（" + verdict(r.method) + "）" + methods[r.selected]),
          node("p", "", "依据（" + verdict(r.key) + "）" + premises[r.basis]),
          node("p", "", "变式" + verdict(r.changed) + " · " + s.explain),
          link("补读 · " + (id === "c" ? "第 3 周" : methods[s.method]), () => {
            dialog.close();
            loadDoc(s.link, false, id === "c" ? "第 3 周：从暴力解走到可解释的算法" : "");
          }));
        list.append(line);
      }
      show(node("strong", "", "本轮回顾 · 不计入验收或复测"), list, link("打乱再练", () => {
        const first = order[0];
        for (let i = order.length - 1; i > 0; i--) {
          const j = Math.floor(Math.random() * (i + 1));
          [order[i], order[j]] = [order[j], order[i]];
        }
        if (order[0] === first) order.push(order.shift());
        pos = 0;
        results.clear();
        ask();
      }));
    }
    dialog.showModal();
    ask();
  }
  return {open, input, mark, range, shrink, largest, questions, solutions};
})();
if (typeof module !== "undefined") module.exports = intervalDrill;
