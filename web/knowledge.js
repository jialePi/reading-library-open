"use strict";

// Walk the same curriculum as study.order. A shared prerequisite contributes once,
// even when several branches reach it. Check all edges, including unused options.
window.knowledgeMap = (() => {
  function route(tree, plan, goal, via = {}) {
    const rows = new Map();
    for (const row of plan.rows) {
      if (rows.has(row.id)) throw Error("路线重复列出 " + row.id);
      if (!row.page) throw Error("缺少 " + row.id + " 的讲义入口");
      rows.set(row.id, row);
    }
    const groups = new Map();
    for (const [id, text] of Object.entries(tree.requires)) {
      if (!rows.has(id)) throw Error("进度中找不到 " + id);
      const parts = text.trim() ? text.trim().split(/\s+/).map(g => g.split("|")) : [];
      const flat = parts.flat();
      if (new Set(flat).size !== flat.length) throw Error(id + " 有重复的先修项");
      groups.set(id, parts);
    }
    const active = new Set(), done = new Set();
    function check(id) {
      if (active.has(id)) throw Error("先修路线成环，重复经过 " + id);
      if (!groups.has(id)) throw Error("找不到先修项 " + id);
      if (done.has(id)) return;
      active.add(id);
      groups.get(id).flat().forEach(check);
      active.delete(id);
      done.add(id);
    }
    rows.forEach((_, id) => check(id));
    if (!rows.has(goal)) throw Error("找不到目标课程");
    const steps = [], parents = new Map(), readings = new Map();
    function rank(id) {
      const row = rows.get(id);
      return row.passed ? 2 : row.status === "未开始" ? 0 : 1;
    }
    function visit(id) {
      if (parents.has(id)) return;
      const needs = groups.get(id).map(options => options.includes(via[id]) ? via[id] :
        options.reduce((best, key) => rank(key) > rank(best) ? key : best));
      needs.forEach(visit);
      parents.set(id, needs);
      const row = rows.get(id);
      const mod = tree.modules[id], lab = tree.labs[id];
      if (id.startsWith("M") && (!mod || !lab?.path)) throw Error(id + " 缺少课程或实验入口");
      // Keep the teaching contexts, not duplicate entries for the same document.
      for (const reading of mod?.items || []) {
        if (!readings.has(reading.path)) readings.set(reading.path, {...reading, codes: []});
        const codes = readings.get(reading.path).codes;
        if (codes.includes(id)) throw Error(id + " 重复关联同一篇讲义");
        codes.push(id);
      }
      steps.push(row);
    }
    visit(goal);
    const due = steps.filter(row => row.review).sort((a, b) => a.due.localeCompare(b.due));
    const next = due[0] || steps.find(row => !row.passed);
    const shared = [...readings.values()].filter(item => item.codes.length > 1);
    return {rows, steps, parents, shared, next, groups};
  }

  function exercise(row) {
    if (!row.review) {
      const start = row.id === "W1" && row.status === "未开始" ? treeData.beginners[0] : treeData.labs[row.id];
      if (start) return {page: start.path, title: start.title};
    }
    return {page: row.page, title: row.action || row.title};
  }

  // Keep the shortcut on the exercise itself. The browser Back button still
  // belongs to the reader, and a visit never edits a learner's progress.
  async function practice(task, goal) {
    const [path, anchor = ""] = task.page.split("#");
    await loadDoc(path, false, anchor);
    if (!goal || currentTab !== "kb" || currentPath !== path || currentFragment !== anchor) return;
    const prose = document.getElementById("prose");
    if (!prose) return;
    const back = action("回到 " + goal.id + " · " + goal.title,
      () => practice(exercise(goal)), "kg-back", "right");
    const marker = anchor && document.getElementById(anchor);
    const place = marker && prose.contains(marker) ? marker.closest("p") || marker : prose.firstElementChild;
    if (!place) return;
    // Keep the current heading aligned with the sticky section navigator.
    if (place.matches("h1,h2,h3")) place.after(back);
    else {
      place.before(back);
      if (marker) back.scrollIntoView({block: "start"});
    }
  }

  function stateOf(row) {
    if (row.review) return "due";
    if (row.passed) return "passed";
    return row.status === "未开始" ? "pending" : "started";
  }

  function course(row, goal, cls, explore) {
    const target = row.id === goal.id;
    const status = row.review ? "到期复测" : row.status;
    const label = node("span", "kg-name");
    for (const part of row.title.split(/(?<=、)/)) label.append(node("span", "", part));
    const button = action("", explore ? () => explore(row.id) :
      () => practice(exercise(row), target ? null : goal), cls);
    button.dataset.unit = row.id;
    button.append(node("span", "kg-code", row.id), label, node("span", "kg-status", status));
    button.dataset.state = stateOf(row);
    button.setAttribute("aria-label", [row.id, row.title, status, explore ? "查看关系" : "打开练习"].join(" · "));
    return button;
  }

  // Every card occupies one equal-height grid row. The curves always meet its
  // centre, including after a font change, without measuring the reader's DOM.
  function wires(count) {
    const ns = "http://www.w3.org/2000/svg";
    const svg = document.createElementNS(ns, "svg");
    svg.setAttribute("aria-hidden", "true");
    svg.setAttribute("viewBox", "0 0 100 100");
    svg.setAttribute("preserveAspectRatio", "none");
    for (let i = 0; i < count; i++) {
      const y = (i + .5) * 100 / count;
      const line = document.createElementNS(ns, "path");
      line.setAttribute("d", `M 0 ${y} C 55 ${y}, 45 50, 100 50`);
      line.setAttribute("vector-effect", "non-scaling-stroke");
      svg.append(line);
    }
    return svg;
  }

  // A read-only prerequisite check. Keep the dates and choices in this view only.
  function clockCheck(retry = false) {
    const lesson = "知识体系补全/实例课/";
    const review = "昨天测到的数字今天早上就一定能用吗";
    const transfer = "售票表里写着四点的数据四点半一定读得到吗";
    const dialog = node("dialog", "kg-clock");
    dialog.setAttribute("aria-label", "M26 到 M10 的时间判断");
    const head = node("div", "clock-head");
    head.append(node("strong", "", retry ? "再试 · 发布时间改变了" : "M26 → M10 · 预测能用哪些数据"),
      action("关闭", () => dialog.close()));
    const intro = node("p", "", "16:30 决定是否加开窗口。程序只能读到已发布的整张销量表。此题只帮你决定要不要补读。");
    const table = node("table");
    const columns = table.insertRow();
    for (const name of ["销量表", "统计截至", "首次发布"]) columns.append(node("th", "", name));
    const rows = [["A", "15:30", "16:20"], ["B", "16:00", retry ? "16:28" : "16:40"]];
    for (const values of rows) {
      const row = table.insertRow();
      for (const value of values) row.insertCell().textContent = value;
    }
    const select = node("select");
    select.setAttribute("aria-label", "能用的表");
    for (const [value, name] of [["","选择可用的表"], ["A","仅 A"], ["B","仅 B"],
                                ["AB","两张都可用"], ["none","两张都不可用"]]) {
      select.append(new Option(name, value));
    }
    const reason = node("textarea");
    reason.placeholder = "写下判断依据。你比较了哪两个时刻？";
    reason.setAttribute("aria-label", "判断依据");
    reason.rows = 2;
    const result = node("div", "clock-result");
    result.setAttribute("aria-live", "polite");
    async function readAt(path, anchor, label, follow) {
      dialog.close();
      await loadDoc(lesson + path, false, anchor);
      if (currentPath !== lesson + path) return;
      const heading = document.getElementById(anchor);
      if (!heading) return;
      heading.tabIndex = -1;
      heading.focus({preventScroll: true});
      if (follow) heading.after(action(label, follow, "kg-back"));
    }
    function independent() {
      return readAt("M10/03.md", "独立练习");
    }
    function revisit() {
      return readAt("M26/05.md", review, "回 M10 换发布时间再试", () =>
        readAt("M10/03.md", transfer, "重试时间判断", () => clockCheck(true)));
    }
    const submit = action("核对判断", () => {
      const available = rows.filter(([,event,published]) =>
        event <= "16:30" && published <= "16:30").map(r => r[0]).join("") || "none";
      const right = available === select.value;
      const comparison = node("div", "clock-chart");
      comparison.setAttribute("aria-label", "16:00 到 17:00，竖线是预测时刻");
      for (const [id,,published] of rows) {
        const line = node("div");
        const point = node("span", "", id + " " + published);
        point.style.left = (Number(published.slice(-2)) / 60 * 100) + "%";
        line.append(point);
        comparison.append(line);
      }
      result.replaceChildren(node("strong", "", right ? "选表正确，再核对理由" : "再看看数据何时可读"),
        node("p", "", "16:00　　竖线为 16:30　　17:00"), comparison,
        node("p", "", "A 在 16:20 已发布。" + (retry ?
          "B 改为 16:28 发布，两张都能读。若只要最新的一张，再按统计截止时间选 B。" :
          "B 虽然统计到 16:00，却在 16:40 才发布。16:30 只能用 A，训练时用 B 会泄漏未来信息。")),
        node("p", "", "检查你的理由。事件已发生，且预测程序在决策时刻已经能读取记录。"),
        action("补读 M26 · 延迟可见", revisit));
      select.disabled = reason.disabled = submit.disabled = true;
      result.scrollIntoView({block:"nearest"});
    });
    submit.disabled = true;
    select.onchange = reason.oninput = () => { submit.disabled = !select.value || !reason.value.trim(); };
    const skip = action("直接做 M10 独立练习", independent);
    dialog.append(head, intro, table, select, reason, submit, result, skip);
    document.body.append(dialog);
    const close = () => dialog.close();
    window.addEventListener("popstate", close);
    dialog.onclose = () => {
      window.removeEventListener("popstate", close);
      dialog.remove();
    };
    dialog.showModal();
  }

  function clockEdge(group, svg, index) {
    const line = svg.children[index];
    svg.removeAttribute("aria-hidden");
    line.setAttribute("role", "button");
    line.setAttribute("tabindex", "0");
    line.setAttribute("aria-label", "M26 到 M10，判断预测时可见的数据");
    line.classList.add("clock-edge");
    line.onclick = () => clockCheck();
    line.onkeydown = e => {
      if (e.key === "Enter" || e.key === " ") {
        e.preventDefault();
        clockCheck();
      }
    };
    const card = group.querySelector('[data-unit="M26"]');
    const pair = node("div", "clock-pair");
    card.before(pair);
    const label = "区分事件发生、数据发布和预测时刻";
    card.setAttribute("aria-label", card.getAttribute("aria-label") + "，" + label);
    pair.append(card, action("M26 → M10 · " + label, () => clockCheck(), "clock-trigger"));
  }

  function branches(model, goal, explore) {
    const wrap = node("div", "kg-flow");
    const before = model.parents.get(goal.id);
    const after = [...model.rows.keys()].filter(key =>
      model.groups.get(key).some(group => group.includes(goal.id)));
    function side(title, keys, cls, empty) {
      const group = node("div", cls);
      group.setAttribute("role", "group");
      group.setAttribute("aria-label", title);
      if (!keys.length) group.append(node("span", "kg-end", empty));
      else {
        for (const code of keys) {
          const btn = course(model.rows.get(code), goal, "kg-node", explore);
          const optional = model.groups.get(code).some(g => g.length > 1 && g.includes(goal.id));
          if (optional) {
            btn.querySelector(".kg-name").append(node("small", "", " 可选先修"));
            btn.setAttribute("aria-label", btn.getAttribute("aria-label") + "，本项可作其可选先修");
          }
          group.append(btn);
        }
        const svg = wires(keys.length);
        group.append(svg);
        if (cls === "kg-sources" && goal.id === "M10" && keys.includes("M26")) {
          clockEdge(group, svg, keys.indexOf("M26"));
        }
      }
      return group;
    }
    const target = course(goal, goal, "kg-node kg-target");
    const label = (title, list) => node("span", "kg-axis", title + " · " + list.length);
    wrap.append(label("直接先修", before), side("直接先修", before, "kg-sources", "起点，无需先修"),
      node("span", "kg-axis", "当前节点"), target, label("后续方向", after),
      side("后续方向", after, "kg-children", "已到本条路线终点"));
    return wrap;
  }

  function alternatives(model, choose) {
    const root = node("div", "kg-choices");
    for (const row of model.steps) {
      for (const options of model.groups.get(row.id)) {
        if (options.length < 2) continue;
        const parts = node("div", "kg-options");
        parts.append(node("span", "", row.id + " 先修任选其一"));
        for (const key of options) {
          const button = action(key, () => choose(row.id, key));
          button.dataset.via = key;
          button.title = model.rows.get(key).title;
          button.setAttribute("aria-label", "经 " + key + " · " + button.title);
          button.setAttribute("aria-pressed", String(model.parents.get(row.id).includes(key)));
          parts.append(button);
        }
        root.append(parts);
      }
    }
    if (root.childElementCount) root.append(node("small", "", "只切换本图预览，学习目标不变。"));
    return root;
  }

  function detail(model, goal, choose) {
    const box = node("div", "kg-detail");
    const row = model.next || goal;
    const caption = !model.next ? "再练一次" : row.review ? "优先复测" : "下一题";
    const task = exercise(row);
    const next = node("div", "kg-now");
    next.append(node("strong", "", caption + " · " + row.id),
      action(task.title, () => practice(task, row === goal ? null : goal), "kg-task", "right"));
    const status = node("span", "kg-note");
    status.setAttribute("role", "status");
    const missing = model.steps.slice(0, -1).filter(r => !r.passed || r.review);
    const completed = model.steps.filter(r => r.passed && !r.review).length;
    status.textContent = missing.length ? "还有 " + missing.length + " 项先修待练或复测" :
      model.steps.length === 1 ? "这一步无需先修" : "先修项均已通过";
    const progress = node("div", "kg-progress");
    progress.append(status, node("span", "", completed + " / " + model.steps.length));
    const line = node("progress");
    line.max = model.steps.length;
    line.value = completed;
    line.setAttribute("aria-label", "本路线已通过且未到期的步骤");
    const about = node("div", "kg-about");
    const lab = treeData.labs[goal.id], mod = treeData.modules[goal.id];
    about.append(node("strong", "", goal.id + " · " + goal.title));
    if (goal.due) about.append(node("small", "", goal.status + " · 复测日 " + goal.due));
    if (lab) about.append(node("p", "", lab.goal));
    const actions = node("div", "kg-actions");
    if (goal !== row) {
      actions.append(action(goal.review ? "复测本项" : lab ? "做起步实验" : "打开练习",
        () => practice(exercise(goal)), "kg-go"));
    }
    if (mod) actions.append(action("讲义 " + mod.items.length + " 篇", () => showMap(goal.id), "kg-go"));
    const slot = node("div", "kg-traces");
    window.knowledgeMap.addTraces?.(slot, goal.id);
    window.systemStudio?.addTraces(slot, goal.id);
    about.append(actions, slot);
    if (goal.id === "M02") about.append(algorithmRoadmap.entry());
    box.append(progress, line, next, about, alternatives(model, choose));
    return box;
  }

  function fullRoute(model, goal) {
    const fold = node("details", "kg-route");
    const list = node("ol", "kg-list");
    fold.append(node("summary", "", "按顺序查看全部 " + model.steps.length + " 步"));
    fold.append(node("p", "", "按本机验收记录标记。未记录的内容也能直接练习，打开答案不会计为通过。"));
    for (const row of model.steps) {
      const li = node("li");
      const button = course(row, goal, "kg-step");
      const needs = model.parents.get(row.id);
      button.querySelector(".kg-name").append(node("small", "",
        needs.length ? "先修 " + needs.join("、") : "从这里起步"));
      if (row.id === model.next?.id) button.setAttribute("aria-current", "step");
      li.append(button);
      list.append(li);
    }
    fold.append(list);
    if (model.shared.length) {
      fold.append(node("p", "", "同一篇讲义在不同课程里有不同用法。共读部分列一次，练习分别做。"));
      for (const item of model.shared) {
        const title = item.codes.join("、") + " 共读 · " + item.title;
        fold.append(action(title, () => practice({page: item.path}, goal), "kg-shared"));
      }
    }
    return fold;
  }

  // A stage index gives distant branches a fixed position without attempting
  // to squeeze every edge onto a phone. The focused view draws exact edges.
  function overview(plan, model, goal, explore) {
    const root = node("div", "kg-index");
    const title = node("strong", "", "选择编号查看关系");
    const label = node("span", "", goal.id + " · " + goal.title + " · " +
      (goal.review ? "到期复测" : goal.status));
    const legend = node("div", "kg-legend");
    const labels = {pending:"未开始", started:"练习或复习中", passed:"已通过", due:"到期复测"};
    for (const [key, name] of Object.entries(labels)) {
      const item = node("span", "", name);
      item.dataset.state = key;
      legend.append(item);
    }
    const path = new Set(model.steps.map(row => row.id));
    root.append(title, legend);
    let codes;
    for (const row of plan.rows) {
      if (plan.headings[row.id]) {
        const band = node("div", "kg-band");
        codes = node("div", "kg-codes");
        band.append(node("span", "", plan.headings[row.id]), codes);
        root.append(band);
      }
      const button = action(row.id, () => explore(row.id));
      button.dataset.state = stateOf(row);
      button.title = [row.id, row.title, row.review ? "到期复测" : row.status].join(" · ");
      button.setAttribute("aria-label", button.title + (path.has(row.id) ? " · 在本路线中" : ""));
      if (path.has(row.id)) button.className = "kg-on-path";
      if (row.id === goal.id) button.setAttribute("aria-current", "true");
      button.onfocus = button.onmouseenter = () => { label.textContent = button.title; };
      codes.append(button);
    }
    root.append(label, node("small", "kg-guide", "加深边框表示本路线，实心按钮为当前节点。"));
    return root;
  }

  function searchBox(plan, explore) {
    const root = node("div", "kg-search");
    const input = node("input");
    input.type = "search";
    input.placeholder = "搜索编号、课程或讲义";
    input.setAttribute("aria-label", "搜索课程地图");
    const results = node("div", "kg-results");
    results.setAttribute("role", "region");
    results.setAttribute("aria-label", "匹配的课程与任务");
    root.append(icon("search"), input, results);
    function clear() {
      input.value = "";
      results.replaceChildren();
    }
    input.oninput = () => {
      const q = input.value.trim().toLowerCase();
      results.replaceChildren();
      if (!q) return;
      for (const row of plan.rows) {
        const own = (row.id + " " + row.title).toLowerCase().includes(q);
        const reading = !own && treeData.modules[row.id]?.items.find(item => item.title.toLowerCase().includes(q));
        if (!own && !reading) continue;
        const result = action(row.id + " · " + row.title, () => explore(row.id));
        if (reading) result.append(node("small", "", reading.title));
        results.append(result);
      }
      if (!results.childElementCount) results.append(node("span", "", "未找到，试试 M02"));
    };
    root.onkeydown = event => {
      if (event.isComposing) return;
      if (event.key === "Escape") {
        clear();
        input.focus();
      } else if (event.target === input && event.key === "Enter") {
        results.querySelector("button")?.click();
      } else if (event.target === input && event.key === "ArrowDown") {
        event.preventDefault();
        results.querySelector("button")?.focus();
      }
    };
    root.onfocusout = event => {
      if (!root.contains(event.relatedTarget)) clear();
    };
    return {root, clear};
  }

  let lastGoal;
  function splitProjects(tree, plan, targets) {
    const [left, right] = targets.map(t => route(tree, plan, t.id, t.via));
    const groups = [left.steps.filter(r => right.parents.has(r.id)),
      left.steps.filter(r => !right.parents.has(r.id)),
      right.steps.filter(r => !left.parents.has(r.id))];
    const common = groups[0].filter(row => row.review || (!row.passed &&
      [left, right].every(m => m.parents.get(row.id).every(id => m.rows.get(id).passed))));
    const due = common.filter(row => row.review).sort((a,b) => a.due.localeCompare(b.due));
    return {left, right, groups, next: due[0] || common[0]};
  }

  function projectPreview(plan, state) {
    const projects = plan.rows.filter(row => /^P[1-6]$/.test(row.id));
    if (projects.length < 2) return null;
    const saved = state.projectPreview;
    const targets = ["P1", "P2"].map((initial, i) => {
      const old = saved?.targets?.[i];
      const id = projects.some(row => row.id === old?.id) ? old.id :
        projects.some(row => row.id === initial) ? initial : projects[i].id;
      return {id, via: {...old?.via}};
    });
    const box = node("details", "project-preview");
    box.append(node("summary", "", "对比两个项目的先修和练习"));
    const pickers = node("div", "preview-pickers");
    const output = node("div", "preview-output");
    const selects = ["左侧项目", "右侧项目"].map((title, i) => {
      const label = node("label", "", title);
      const select = node("select");
      projects.forEach(row => select.append(new Option(row.id + " · " + row.title, row.id)));
      select.onchange = () => {
        targets[i] = {id: select.value, via: {}};
        draw();
        remember();
      };
      label.append(select);
      pickers.append(label);
      return select;
    });
    const swap = action("交换左右", () => {
      targets.reverse();
      draw();
      remember();
    }, "text-link");
    pickers.append(swap);
    box.append(pickers, output);
    function remember() {
      if (box.isConnected) history.replaceState({...history.state, projectPreview: {targets, open: box.open}}, "");
    }
    async function start(row) {
      remember();
      const task = exercise(row);
      const [path, anchor = ""] = task.page.split("#");
      await loadDoc(path, false, anchor);
      if (currentTab !== "kb" || currentPath !== path) return;
      const back = action("返回项目对比", () => history.back(), "kg-back");
      const marker = anchor && document.getElementById(anchor);
      const top = document.querySelector("#prose h1");
      if (marker && document.querySelector("#prose")?.contains(marker)) {
        marker.before(back);
        back.scrollIntoView({block:"start"});
      } else if (top) top.after(back);
    }
    function draw() {
      selects.forEach((s,i) => { s.value = targets[i].id; });
      let model;
      try {
        model = splitProjects(treeData, plan, targets);
      } catch (error) {
        output.replaceChildren(node("p", "", error.message));
        return;
      }
      const {left, right, groups, next} = model;
      const counts = node("div", "preview-counts");
      counts.setAttribute("aria-live", "polite");
      counts.append(node("span", "", targets.map((t,i) =>
        t.id + " 共 " + [left,right][i].steps.length + " 项").join("　") + "，均含目标本身。"));
      const paths = node("div", "preview-options");
      [left,right].forEach((routeModel,i) => {
        for (const row of routeModel.steps) {
          for (const opts of routeModel.groups.get(row.id)) {
            if (opts.length < 2) continue;
            const label = node("label", "", (i ? "右侧 " : "左侧 ") + row.id + " 的分支");
            const branch = node("select");
            for (const id of opts) branch.append(new Option(id + " · " + routeModel.rows.get(id).title,id));
            branch.value = opts.find(id => routeModel.parents.get(row.id).includes(id));
            branch.onchange = () => {
              targets[i].via[row.id] = branch.value;
              const name = label.firstChild.textContent;
              draw();
              remember();
              [...output.querySelectorAll("label")].find(l => l.firstChild.textContent === name)
                ?.querySelector("select").focus();
            };
            label.append(branch);
            paths.append(label);
          }
        }
      });
      const strip = node("div", "preview-strip");
      strip.setAttribute("aria-hidden", "true");
      const columns = node("div", "preview-columns");
      groups.forEach((rows,i) => {
        const group = node("details");
        const summary = node("summary", "", ["两边都需要", "只在左边", "只在右边"][i] + " · " + rows.length);
        const bar = node("span");
        bar.style.flexGrow = String(rows.length);
        strip.append(bar);
        group.append(summary);
        group.open = i === 0;
        if (!rows.length) group.append(node("p", "", "这一组没有课程"));
        for (const row of rows) {
          const cell = node("div", "preview-row");
          cell.dataset.course = row.id;
          const status = row.review ? "待复测" : row.passed ? "已通过" :
            row.status === "未开始" ? "未学" : row.status;
          const badge = node("span", "preview-state", status);
          badge.dataset.state = stateOf(row);
          const parents = [left,right].map(m => m.parents.get(row.id)?.join("、") || "无");
          const text = i === 0 && parents[0] !== parents[1] ?
            "左侧先修 " + parents[0] + "，右侧先修 " + parents[1] : "先修 " + parents[i === 2 ? 1 : 0];
          cell.append(node("strong","",row.id + " · " + row.title), badge, node("small","",text),
            action("练习 " + row.id, () => start(row), "text-link"));
          group.append(cell);
        }
        columns.append(group);
      });
      const suggestion = node("div","preview-next");
      if (next) {
        suggestion.append(action("一起先练 " + next.id + " · " + next.title, () => start(next), "text-link"));
      } else {
        [left,right].forEach((m,i) => {
          const label = i ? "右侧" : "左侧";
          suggestion.append(m.next ? action(label + "先练 " + m.next.id, () => start(m.next), "text-link") :
            node("span", "", label + "已完成"));
        });
      }
      output.replaceChildren(paths, counts, strip, suggestion, columns);
    }
    box.open = !!saved?.open;
    if (box.open) draw();
    box.ontoggle = () => {
      if (box.open && !output.childElementCount) draw();
      remember();
    };
    return box;
  }

  async function mount(container, plan) {
    if (container.querySelector(".kg-map")) return;
    const root = node("section", "kg-map");
    root.setAttribute("aria-label", "课程地图");
    const heading = container.querySelector(".map-header, h1");
    if (heading) heading.after(root);
    else container.append(root);
    try {
      plan ||= await readPlan();
      if (!root.isConnected) return;
      const header = node("div", "kg-header");
      const label = node("label", "kg-label", "目标课程");
      const select = node("select");
      select.setAttribute("aria-label", "选择目标课程");
      let group;
      for (const row of plan.rows) {
        if (plan.headings[row.id]) {
          group = node("optgroup");
          group.label = plan.headings[row.id];
          select.append(group);
        }
        (group || select).append(new Option(row.id + " · " + row.title, row.id));
      }
      const state = history.state || {};
      const requested = state.selection?.match(/^atlas-(.+)$/)?.[1];
      const prior = lastGoal?.target === learningGoal.target && lastGoal.via === learningGoal.via ?
        lastGoal.unit : undefined;
      const initial = [state.atlasUnit, requested, prior, learningGoal.target, plan.focus.next?.id];
      select.value = initial.find(id => plan.rows.some(row => row.id === id)) || select.options[0].value;
      const via = {...state.atlasVia};
      if (learningGoal.via && !state.atlasVia) {
        via[learningGoal.target.startsWith("R") ? "R1" : "P6"] = learningGoal.via;
      }
      const search = searchBox(plan, explore);
      const toggle = action("八阶段总览", () => {
        toggle.setAttribute("aria-expanded", String(toggle.getAttribute("aria-expanded") !== "true"));
        update();
      }, "kg-overview");
      toggle.setAttribute("aria-expanded", "false");
      label.append(select);
      header.append(label, search.root, toggle,
        action("复制地图链接", () => localPlaces.map(select.value), "kg-copy"));
      const body = node("div", "kg-body");
      root.append(header, body);
      const preview = projectPreview(plan, state);
      if (preview) root.after(preview);
      function update() {
        let model;
        try { model = route(treeData, plan, select.value, via); }
        catch (error) {
          body.replaceChildren(node("span", "kg-note", error.message + "。可继续按文字目录学习。"));
          return;
        }
        const goal = model.rows.get(select.value);
        const map = node("div", "kg-canvas");
        const expanded = toggle.getAttribute("aria-expanded") === "true";
        body.classList.toggle("kg-expanded", expanded);
        toggle.textContent = expanded ? "返回关系图" : "八阶段总览";
        if (expanded) map.append(overview(plan, model, goal, explore));
        else map.append(branches(model, goal, explore),
          node("small", "kg-guide", "点先修或后续节点查看关系，点当前节点打开练习。"));
        body.replaceChildren(map, detail(model, goal, choose), fullRoute(model, goal));
      }
      function remember() {
        history.replaceState({...history.state, atlasUnit: select.value, atlasVia: via}, "");
      }
      function explore(id) {
        search.clear();
        lastGoal = {...learningGoal, unit: id};
        select.value = id;
        toggle.setAttribute("aria-expanded", "false");
        remember();
        update();
        select.focus({preventScroll: true});
        if (header.getBoundingClientRect().top < 72) root.scrollIntoView({block: "start"});
      }
      function choose(group, id) {
        via[group] = id;
        remember();
        update();
        body.querySelector('[data-via="' + id + '"]')?.focus();
      }
      select.onchange = () => explore(select.value);
      update();
      if (history.state?.place) select.focus();
    } catch (error) {
      root.replaceChildren(node("span", "", "课程地图暂时不可用。" + error.message + "。可继续按文字目录学习。"));
    }
  }

  return {mount, route, splitProjects, open: id => showMap("atlas-" + id)};
})();
