// Keep the Markdown tables usable on GitHub and in the offline reader.
const learningAtlas = (() => {
  const page = "AI开发路线.md";
  const selected = new Map();

  function experiment(index) {
    const lab = node("div", "atlas-lab");
    const diagram = node("div", "atlas-diagram");
    const summary = node("div", "atlas-note");
    summary.setAttribute("role", "status");
    if (index === 0) {
      const input = node("input");
      Object.assign(input, {type: "range", min: 1, max: 8, value: 4});
      const label = node("label", "", "调整输入位置数");
      label.append(input);
      const fixed = node("span", "atlas-weight", "权重 32 B");
      const variable = node("span", "atlas-active");
      diagram.append(fixed, variable);
      input.oninput = () => {
        const n = input.valueAsNumber;
        variable.style.flexGrow = n;
        variable.textContent = String(8 * n);
        summary.textContent = n + " 个位置 × 8 B 激活 + 32 B 权重 = " + (8 * n + 32) + " B。只算这两项，按需分配。";
      };
      input.oninput();
      lab.append(label);
    } else {
      const select = node("select");
      for (const s of ["拒绝预订", "只批准 260 元", "批准本次 280 元"]) select.add(new Option(s));
      const label = node("label", "", "模拟用户决定");
      label.append(select);
      const gate = node("span");
      const outcome = node("span");
      diagram.append(node("span", "", "报价 280"), node("b", "", "→"), gate, node("b", "", "→"), outcome);
      select.onchange = () => {
        const i = select.selectedIndex;
        gate.textContent = ["拒绝", "金额变了", "已批准"][i];
        outcome.textContent = i === 2 ? "可提交" : "停止";
        summary.textContent = ["保留已查询记录，结束任务。预订 0 次。", "旧授权不适用于新金额。重新询问前，预订 0 次。",
          "现在才可以提交。仍需等待执行回执，不能先承诺已订。"][i];
      };
      select.onchange();
      lab.append(label);
    }
    lab.append(diagram, summary);
    return lab;
  }

  function mount(table, index) {
    const steps = [...table.tBodies[0].rows].map(row => {
      const [lesson, task, answer] = row.querySelectorAll("a");
      return {id: decodeURIComponent(lesson.getAttribute("href")), title: lesson.textContent,
        need: row.cells[1].textContent, work: row.cells[2].textContent, links: [lesson, task, answer]};
    });
    const root = node("section", "atlas-panel");
    const nav = node("div", "atlas-steps");
    const detail = node("div", "atlas-detail");
    const title = node("strong", "atlas-title");
    const need = node("div", "atlas-note");
    const work = node("div");
    const links = node("div", "atlas-links");
    detail.append(title, need, work, links);
    detail.setAttribute("aria-live", "polite");
    const choose = step => {
      selected.set(index, step.id);
      [...nav.children].forEach((button, i) => button.setAttribute("aria-pressed", steps[i] === step));
      title.textContent = step.title;
      need.textContent = "先修 · " + step.need;
      work.textContent = step.work;
      links.replaceChildren(...step.links);
    };
    for (const [i, step] of steps.entries()) {
      const button = action(step.title, () => choose(step), "atlas-stop");
      button.prepend(node("span", "", pad(i + 1)));
      const [lesson, task, answer] = step.links;
      lesson.textContent = "读讲义";
      // Cloned or newly created links after loadDoc would lose its navigation handlers.
      for (const a of [lesson, task, answer]) {
        const [path, anchor = ""] = decodeURIComponent(a.getAttribute("href")).split("#");
        a.onclick = e => {
          e.preventDefault();
          loadDoc(path, false, anchor);
        };
      }
      nav.append(button);
    }
    const location = steps.find(s => s.id === selected.get(index)) || steps[0];
    choose(location);
    root.append(nav, detail, experiment(index));
    table.replaceWith(root);
  }

  function enhance(prose, path) {
    if (path === page) {
      const tables = [...prose.querySelectorAll("table")];
      if (tables.length !== 2) return;
      const jump = node("div", "atlas-links");
      tables.forEach((table, i) => {
        const heading = table.previousElementSibling;
        jump.append(action(heading.textContent, () => loadDoc(page, false, heading.id)));
        mount(table, i);
      });
      jump.append(action("五次对照实验", () => loadDoc(page, false, "五次对照实验")));
      prose.querySelector("h1").after(jump);
      return;
    }
    const match = /^(?:知识体系补全|answers)\/(语言模型基础|智能体入门|工具协议)\/0[1-3]\.md$/.exec(path);
    if (!match) return;
    const index = match[1] === "语言模型基础" ? 0 : 1;
    const back = () => {
      selected.set(index, path.replace(/^answers/, "知识体系补全"));
      loadDoc(page, false, index ? "核对一次工具调用" : "估算模型资源");
    };
    for (const el of prose.querySelectorAll("h1, #独立练习")) {
      el.after(action("返回 AI 开发路线", back, "text-link atlas-back"));
    }
  }
  return {enhance};
})();
