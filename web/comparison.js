// Each frame is paired with the corresponding row of the course comparison.
// Display values in text as well as through position, length or fill.
function courseDiagram(path, i) {
  const frame = node("div", "cmp-figure");
  function row(label, values) {
    const line = node("div", "cmp-track");
    line.append(node("strong", "", label));
    for (const [value, active] of values) {
      line.append(node("span", active ? "is-active" : "", value));
    }
    frame.append(line);
  }
  function note(text) { frame.append(node("small", "", text)); }
  function scale(label, count, total) {
    row(label, Array.from({length: total}, (_, k) => [k < count ? "●" : "·", k < count]));
  }
  const course = path.match(/\/课程实验\/(COMP\d+)\.md$/)?.[1];
  if (path.endsWith("/逐章研读/AG10.md")) {
    const times = [[80, 80], [200, 120], [230, 150]][i];
    scale("串行 " + times[0], times[0] / 10, 23);
    scale("并行 " + times[1], times[1] / 10, 23);
    note("每格 10 毫秒 · 两种调度耗时相差 " + (times[0] - times[1]) + " 毫秒");
    return frame;
  }
  if (path.endsWith("/逐章研读/AG12.md")) {
    const used = [40, 85, 95][i];
    scale("占用 " + used, used / 5, 20);
    note("每格 5 个词元 · 还可放入 " + (100 - used) + " 个词元。已用格包含预留。");
    return frame;
  }
  if (path.endsWith("/逐章研读/MCP11.md")) {
    const ids = ["乙 8", "甲 7", "甲 6"];
    row("先截", ids.map((id, j) => [j <= i ? id : "…", j <= i && j === 1]));
    row("先筛", ids.map((id, j) => [j <= i ? id : "…", j <= i && j > 0]));
    note("高亮为甲拿到的结果。先截断时第三条即使相关也进不了候选集。");
    return frame;
  }
  if (path.endsWith("/跨学科研读/R11.md")) {
    row("建成日", [2, 3, 4, 5, 6].map(day => {
      const possible = day > (i === 2 ? 4 : 2) && (i === 0 || day <= 5);
      return [day + " " + (possible ? "?" : "×"), possible];
    }));
    note("只画第 2 到 6 天。问号表示尚未排除，叉号表示与已有照片矛盾。");
    return frame;
  }
  if (path.endsWith("/跨学科研读/R12.md")) {
    row("报告", ["甲", "乙", "丙", "丁"].map((name, k) => [name, k < [1, 3, 4][i]]));
    row("源头", [["甲", true], ["丁", i === 2]]);
    note("高亮为到达的信息。乙、丙的引文都回到甲，只有丁带来新源头。");
    return frame;
  }
  if (path.endsWith("/跨学科研读/R13.md")) {
    row("最少", [0, 1, 2, 3].map(k => [k < 2 ? "✓" : "·", k < 2]));
    row("最多", [0, 1, 2, 3].map(k => {
      const could = k < 2 || (k === 3 && i === 2);
      return [k === 3 && i === 2 ? "?" : k < 2 ? "✓" : "·", could];
    }));
    note(["已观察两人归还。", "第三人逾期，不能计入。", "第四人没有记录，只能计入上界。"][i]);
    return frame;
  }
  if (path.endsWith("/跨学科研读/R14.md")) {
    for (const [name, start, end] of [["甲", 2, 10], ["乙", 6, 7]]) {
      row(name, Array.from({length: 10}, (_, k) => {
        const t = k + 1;
        const active = t === start || (i >= 1 && t > start && t < end) || (i === 2 && t === end);
        return [active && t === end ? "收" : t === start ? "发" : String(t), active];
      }));
    }
    note("每格一分钟，按时钟对齐。发是事件发生，收是收到报告。");
    return frame;
  }
  switch (course) {
    case "COMP9020": {
      const skills = ["读表", "排序", "作图"];
      const mark = (name, missing) => row(name, skills.map((s, k) =>
        [k === missing ? "缺" + s : "✓" + s, k !== missing]));
      mark("A", 2);
      if (i >= 1) mark("B", 0);
      if (i === 3) mark("C", -1);
      note(["先看 A 的两项要求", "竖着比同一种技能", "A ↛ B，B ↛ A", "A → C ← B"][i]);
      break;
    }
    case "COMP9021": {
      for (const [label, stack] of [["早标", ["A", "BC", "BD", "B"]],
                                    ["晚标", ["A", "BC", "BD", "BB"]]]) {
        row(label, [...stack[i]].map((v, k) => [v, k === stack[i].length - 1]));
      }
      note(i === 3 ? "右端出栈。晚标时 B 在栈中出现两次。" : "右端为栈顶，下一步先取实心格。");
      break;
    }
    case "COMP9311": {
      const a = ["1✓ 2×", "1", "1", "1"];
      const b = ["3×", "补空", "补空", "计 0"];
      const w = ["3×", "3", "删行", "无行"];
      row("ON", [["A · " + a[i], true], ["B · " + b[i], true]]);
      row("WHERE", [["A · " + (i === 1 ? "1、2" : a[i]), true], ["B · " + w[i], i < 2]]);
      note(i < 3 ? "实心格表示房间仍在结果中" : "只有左连接保留的房间才可能得到零计数");
      break;
    }
    case "COMP9414": {
      const closed = ["S", "SA", "SAB", "SABG"];
      const reopened = ["S", "SA", "SAB", "SABAG"];
      row("封存", [...closed[i]].map(v => [v, v === "A"]));
      row("重开", [...reopened[i]].map(v => [v, v === "A"]));
      note(["出队顺序，从左到右", "首次到达 A 的代价为 4", "经 B 到 A 只用 3，是否重新入队？",
            "第二次展开 A 将目标代价从 8 降到 7"][i]);
      break;
    }
    case "COMP9417": {
      if (i < 2) {
        row("前四天", [1, 2, 3, 4].map(day =>
          [day + (day % 2 ? "堵" : "畅"), day % 2 === 1]));
        note(i ? "开四天会误开两天，另外六天都畅通" : "始终不开会漏掉两个拥堵日");
      } else {
        scale("不开", i === 2 ? 8 : 10, 10);
        scale("开四天", i === 2 ? 8 : 2, 10);
        note(i === 2 ? "每格代表判断正确的一天，均为 8 天" : "每格代表 1 分损失，十天合计分别为 10、2 分");
      }
      break;
    }
    case "COMP9444": {
      const direct = ["w=3", "误差 2", "× a=6", "贡献 12"];
      const via = ["w=3", "误差 2", "× w×x=6", "贡献 12"];
      row("直达", [["w → y", false], [direct[i], true]]);
      row("经 a", [["w → a → y", false], [via[i], true]]);
      note(["两条边共享参数 w", "两条路径都从输出误差开始", "沿边相乘", "同一参数合流，12 + 12 = 24"][i]);
      break;
    }
    case "COMP9820": {
      const elapsed = [1, 4, 4, 5], delayed = [1, 5, 5, 6];
      const days = (n, dependency) => Array.from({length: 6}, (_, k) =>
        [k >= n ? "·" : k === 0 ? "A" : k === n - 1 && i === 3 ? "D" : dependency, k < n]);
      row("接口慢", days(elapsed[i], "并"));
      row("导入慢", days(delayed[i], "并"));
      note(i === 3 ? "每格一天。第二条的 D 到第六天才结束。" : "A 核对规则，并表示并行阶段，D 表示联调。");
      break;
    }
    default:
      return null;
  }
  return frame;
}

// The Markdown table supplies both the controls and the printable comparison.
function courseComparison(prose, path) {
  const table = [...prose.querySelectorAll("table")].find(t =>
    t.tHead?.rows[0]?.cells[0]?.textContent === "推演步骤");
  if (!table) return;
  const rows = [...table.tBodies[0].rows].map(row => [...row.cells].map(c => c.textContent));
  if (rows.length < 2 || rows.some(row => row.length !== 3)) return;
  const names = [...table.tHead.rows[0].cells].slice(1).map(c => c.textContent);
  const box = node("section", "comparison");
  box.setAttribute("aria-label", "逐步对照");
  const timeline = node("div", "cmp-timeline");
  const board = node("div", "cmp-board");
  const progress = node("strong", "cmp-step");
  board.setAttribute("aria-live", "polite");
  const previous = action("上一步", () => draw(at - 1));
  const next = action("下一步", () => draw(at + 1));
  const controls = node("div", "cmp-controls");
  controls.append(action("重置", () => draw(0)), progress, previous, next);
  const steps = rows.map(([name], i) => {
    const b = action(name, () => draw(i));
    b.prepend(node("span", "", pad(i + 1)));
    timeline.append(b);
    return b;
  });
  let at = 0;

  function picture(i) {
    const grid = node("div", "cmp-grid");
    if (path.endsWith("COMP9331.md")) {
      grid.setAttribute("aria-label", "接收端的字节位置");
      for (let j = 0; j < 8; ++j) {
        const seen = i === 3 || (i > 0 && j >= 4);
        const mark = node("span", seen ? "cmp-on" : "", String(j + 100));
        mark.setAttribute("aria-label", (j + 100) + (seen ? " 已收到" : " 未收到"));
        mark.append(node("small", "", seen ? "✓" : "·"));
        grid.append(mark);
      }
    } else if (path.endsWith("COMP9024.md")) {
      const h = i < 2 ? 0 : 1;
      const values = rows[i][1].split(" ");
      values.forEach((value, j) => {
        const cell = node("span", j === h ? "cmp-on" : "", value);
        cell.append(node("small", "", "格 " + j + (j === h ? " ↑ 队首" : "")));
        grid.append(cell);
      });
    } else {
      return courseDiagram(path, i);
    }
    return grid;
  }

  function draw(i) {
    at = Math.max(0, Math.min(i, rows.length - 1));
    steps.forEach((b, k) => {
      b.setAttribute("aria-current", k === at ? "step" : "false");
      b.classList.toggle("past", k < at);
    });
    previous.disabled = at === 0;
    next.disabled = at === rows.length - 1;
    progress.textContent = (at + 1) + " / " + rows.length;
    const heading = node("div", "cmp-heading", rows[at][0]);
    board.replaceChildren(heading);
    const figure = picture(at);
    if (figure) board.append(figure);
    names.forEach((name, side) => {
      const col = node("div", "cmp-path");
      col.append(node("strong", "", name));
      if (at) {
        col.append(node("div", "cmp-before", rows[at - 1][side + 1]));
        col.append(node("span", "cmp-arrow", "↓"));
      }
      col.append(node("div", "cmp-now", rows[at][side + 1]));
      board.append(col);
    });
  }

  box.addEventListener("keydown", e => {
    if (e.altKey || e.ctrlKey || e.metaKey || e.shiftKey) return;
    const go = {ArrowLeft: at - 1, ArrowRight: at + 1, Home: 0, End: rows.length - 1};
    if (!Object.hasOwn(go, e.key)) return;
    e.preventDefault();
    draw(go[e.key]);
    steps[at].focus({preventScroll: true});
  });
  draw(0);
  box.append(timeline, board, controls);
  const fold = node("details", "cmp-full");
  fold.append(node("summary", "", "展开完整对照表"));
  table.before(box, fold);
  fold.append(table);
}
