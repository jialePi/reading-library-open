"use strict";

// The route and notebook remain the two authorities on dates. Reading this
// panel (including expanding it) never submits, reschedules or awards credit.
window.learningGuide = (() => {
  const {today, reschedule} = reviewBook;
  const algorithms = new Map(), first = new Map();
  const checks = {
    window: "用刚好达标和差一点达标的数组，比较区间边界。",
    list: "用空链、单节点和两节点，逐步核对链接方向。",
    tree: "比较空树、单节点和只有右子树的情况。",
    graph: "分别试起终点相同、不可达和两条等长路径。",
    dp: "比较金额为零、刚好凑齐和无法凑齐的情况。"
  };
  let refresh;

  // Algorithm editors have no persistent notebook IDs. Retain only the verdict
  // and calendar fields in this page. In particular, help → retry → pass on
  // the same date is still assisted, even after the editor was closed.
  function algorithm(id, state) {
    if (!window.lessonLab?.title(id) || !window.algorithmModels.some(model => model.id === id || model.id + "_extra" === id) ||
        !["helped", "retry", "solo"].includes(state)) return;
    const day = today();
    const record = reschedule(algorithms.get(id), state, day);
    algorithms.set(id, record);
    // Hints alone are not submissions. Keep only one first verdict per
    // problem and day, with the same seven-day window as insights.
    if (state === "helped") return;
    const history = first.get(id) || [];
    if (!history.some(result => result.day === day)) {
      history.push({id, day, state: record.state === "solo" ? "solo" : "other"});
      first.set(id, history.slice(-7));
    }
  }

  function practice(bank, now) {
    const items = new Map(reviewBook.collect(bank, [], now).map(t => [t.id, t]));
    const history = new Map();
    for (const attempt of insights.firstAttempts(now)) {
      if (!history.has(attempt.id)) history.set(attempt.id, []);
      history.get(attempt.id).push(attempt);
    }
    for (const [id, results] of history) {
      const latest = results.at(-1);
      // Both stores are opt-in, independently. A scheduled correction on the
      // same day wins over a failed first attempt. Do not revive it as a retry.
      if (items.has(id) || latest.state === "solo") continue;
      items.set(id, {id, day: latest.day, state: "first", due: now,
        ...reviewBook.describe(id, bank)});
    }
    const start = reviewBook.add(now, -6);
    for (const [id, record] of algorithms) {
      const recent = first.get(id)?.filter(result => result.day >= start && result.day <= now);
      if (recent?.length) history.set(id, recent);
      const base = id.split("_")[0];
      const topic = window.algorithmModels.find(model => model.id === base).title;
      items.set(id, {id, ...record, units: algorithmStudio.units(base),
        title: lessonLab.title(id), type: id === base ? topic : topic + "变式",
        reason: "上次未通过。" + checks[base], go: () => lessonLab.open(id)});
    }
    for (const item of items.values()) {
      const results = history.get(item.id);
      if (results) {
        const solo = results.filter(r => r.state === "solo").length;
        item.misses = results.length - solo;
        item.stats = "近 7 天首答独立通过 " + solo + "/" + results.length + " 次";
      }
      if (!bank && item.id.includes("-")) {
        item.go = item.lesson;
        item.unavailable = true;
      }
    }
    return items;
  }

  function recommend(plan, bank, now) {
    const route = plan?.focus.rows || [];
    const focus = new Set(route.map(row => row.id));
    const current = [], outside = [], later = [];
    const items = practice(bank, now);
    const pending = route.filter(r => !r.review && !r.passed);
    const due = route.filter(r => r.review).sort((a, b) => a.due.localeCompare(b.due));
    // A route task and an exercise may share an ID, e.g. W1. Preserve both
    // actions on a single row without replacing either of their dates.
    const formal = new Map(due.map(row => [row.id, row]));
    for (const id of new Set([...formal.keys(), ...items.keys()])) {
      const row = formal.get(id), exercise = items.get(id);
      const units = exercise?.units || [id.split(/[.-]/)[0]];
      const unit = units.includes(learningGoal.target) ? learningGoal.target :
        route.find(r => units.includes(r.id))?.id || units[0];
      const onRoute = !plan || focus.has(unit);
      const ready = exercise?.due && exercise.due <= now;
      if (row || ready) {
        const task = ready ? exercise : null;
        const priority = row ? 0 : task.state === "missed" ? 1 :
          ["solo", "helped"].includes(task.state) ? 2 : task.state === "retry" ? 3 : 4;
        (onRoute ? current : outside).push({id, unit, row, task, priority, due: row?.due || task.due});
      }
      if (onRoute && exercise?.due > now) later.push(exercise);
    }
    const byDate = (a, b) => a.due.localeCompare(b.due);
    // Preserve the server's stable order for formal retests on the same
    // date. Break practice ties by days without independent first success.
    const rank = (a, b) => a.priority - b.priority || byDate(a, b) ||
      (a.row ? 0 : (b.task.misses || 0) - (a.task.misses || 0));
    return {current: current.sort(rank), outside: outside.sort(rank), later: later.sort(byDate),
      steps: [...due, ...pending], pending};
  }

  // When an advanced exercise failed, point back to a gap on its own
  // prerequisite path, not an unrelated earlier row of the full curriculum.
  function prerequisite(plan, item) {
    if (!plan || plan.offline || !item?.task || item.row || item.task.state === "solo") return;
    const branch = learningGoal.target.startsWith("R") ? "R1" : "P6";
    const via = {[branch]: learningGoal.via};
    const path = knowledgeMap.route(treeData, plan, item.unit, via).steps;
    return path.find(r => r.id !== item.unit && !r.passed && plan.focus.rows.some(t => t.id === r.id));
  }

  function explanation(task) {
    if (task.state === "first") return "首答未独立通过，先独立再做一次。";
    if (task.state === "missed") return "复测失误，先找出漏掉的条件。";
    if (task.state === "helped") return "上次借助提示或解答，今天合上示例再做。";
    if (task.state === "solo") return "已到复测日，换个例子检验记忆。";
    return task.reason || "上次未通过，先重做最小失败用例。";
  }

  function card({id, row, task}) {
    const box = node("div", "guide-item");
    box.dataset.task = id;
    function option(title, why, label, run) {
      const line = node("div", "guide-line"), text = node("div");
      text.append(node("strong", "", title), node("p", "", why));
      const start = action(label, run, "guide-go", "arrow");
      start.setAttribute("aria-label", label + " · " + title);
      line.append(text, start);
      box.append(line);
    }
    if (row) option(row.id + " · " + row.title, row.due + " 路线复测 · " + row.action,
      "去复测", () => openTask(row));
    if (task) {
      const why = [explanation(task), task.stats].filter(Boolean).join(" ");
      const label = task.unavailable ? "回到模块" :
        ["solo", "helped"].includes(task.state) ? "去复测" : "去重练";
      const title = task.type === task.title ? task.title : task.type + " · " + task.title;
      option(title, why, label, task.go);
    }
    return box;
  }

  function render(root, plan, bank, now) {
    const {current, outside, later, steps, pending} = recommend(plan, bank, now);
    const goal = learningGoal.target === "all" ? "全部课程" :
      learningGoal.target + (learningGoal.via ? " 经 " + learningGoal.via : "");
    const details = node("details");
    details.open = !!root.querySelector(":scope > details[open]");
    const summary = node("summary");
    const path = steps.slice(0, 3).map(r => r.id).join(" → ") + (steps.length > 3 ? " …" : "");
    const status = !plan ? "路线暂不可用" : plan.offline ?
      (window.publishedReader ? "按课程顺序学习" : "离线 · 仅显示课程顺序") :
      path || "当前目标已通过";
    summary.append(icon("route"), node("strong", "", "学习建议"), node("span", "", status),
      node("span", "guide-toggle", "推荐依据"), icon("right"));
    details.append(summary);
    const lead = current[0];
    const gap = prerequisite(plan, lead);
    const fragment = document.createDocumentFragment();
    // The home hero already offers formal reviews. Only elevate a specific
    // practice action when it doesn't compete with the scheduled review.
    if (lead && !lead.row) fragment.append(card(lead));
    root.classList.toggle("guide-ready", !!lead?.task && !lead.row && !lead.task.unavailable);
    const note = text => details.append(node("p", "", text));
    if (plan) note("目标 " + goal + " · " + (plan.offline ?
      (window.publishedReader ? "本页根据浏览器记录推荐练习，不读取终端成绩。" : "离线时无法核对正式成绩。") :
      "按所选路线先复测，再补练，最后推进尚未通过的先修课。"));
    if (!bank) note("自测题库暂不可用，可先回到模块。");
    function group(label, entries) {
      if (!entries.length) return;
      details.append(node("h3", "", label));
      for (const entry of entries.slice(0, 2)) details.append(card(entry));
      if (entries.length > 2) {
        const more = node("details", "guide-more");
        more.append(node("summary", "", "再看 " + (entries.length - 2) + " 项"));
        for (const entry of entries.slice(2)) more.append(card(entry));
        details.append(more);
      }
    }
    group("复测与补练", lead?.row ? current : current.slice(1));
    if (current.length) note("补练顺序为复测失误、到期练习、错题和未独立通过的首答。同类同日，近 7 天首答未独立通过次数多的在前。");
    if (later.length) {
      const t = later[0];
      note("下次练习 · " + t.due + " · " + t.type + " · " + t.title +
        (t.state === "helped" ? "。看过提示或解答，请隔天独立再做。" : "。提前练习不推进复测。"));
    }
    if (pending.length) {
      const next = gap || pending[0];
      const label = gap ? "补 " + lead.unit + " 的先修" : plan.offline ? "路线起点" :
        steps[0].review ? "复测后继续" : current.length ? "补练后继续" : "接下来";
      const link = action(label + " · " + next.id + " " + next.title, () => openUnit(next), "guide-continue", "right");
      details.append(link);
    } else if (plan && !steps.length) {
      details.append(action("选择新目标", () => switchTab("study"), "guide-continue", "right"));
    }
    group("路线外的练习 · 自选", outside);
    note("浏览不计成绩。建议取自已有记录，算法编程结果仅本页有效。");
    fragment.append(details);
    root.replaceChildren(fragment);
    root.dataset.day = now;
  }

  // Keep focus order aligned with the visual order when a phone rotates.
  // Only the guide moves. The official review always keeps its place.
  const phone = matchMedia("(max-width: 590px)");
  function position() {
    const root = document.querySelector(".today > .learning-guide");
    if (!root) return;
    const home = root.parentElement, anchor = home.querySelector(".due-list");
    const hero = home.querySelector(".hero");
    if (phone.matches && anchor.hidden && root.classList.contains("guide-ready")) {
      if (root.nextElementSibling !== hero) hero.before(root);
    } else if (root.previousElementSibling !== anchor) anchor.after(root);
  }
  phone.addEventListener("change", position);

  async function mount(anchor, plan) {
    anchor.parentElement.querySelector(":scope > .learning-guide")?.remove();
    const root = node("section", "learning-guide");
    root.setAttribute("aria-label", "学习建议");
    anchor.after(root);
    const bank = await quiz.bank().catch(() => null);
    if (!root.isConnected) return;
    refresh = () => {
      if (!root.isConnected) { refresh = null; return; }
      render(root, plan, bank, today());
      position();
    };
    refresh();
  }
  for (const event of ["storage", "progress-merged"]) window.addEventListener(event, () => refresh?.());
  window.addEventListener("focus", () => {
    const root = document.querySelector(".learning-guide");
    if (root && root.dataset.day !== today()) refresh?.();
  });
  return {mount, algorithm};
})();
