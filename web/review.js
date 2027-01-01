"use strict";

// The notebook schedules practice. Only study.py can award formal course credit.
window.reviewBook = (() => {
  const key = "reading-library.review.v1";
  const weekOne = "topics/Python 与数据科学/从输入到可验证的小程序.md";
  const states = {retry: "需要重做", helped: "用过提示", solo: "独立答对", missed: "复测失误"};
  const steps = ["", "次日", "第 7 天", "第 30 天"];
  let items = {}, enabled = false, snapshot = null, warning = "", redraw;

  function today() {
    const d = new Date();
    return [d.getFullYear(), String(d.getMonth() + 1).padStart(2, "0"),
      String(d.getDate()).padStart(2, "0")].join("-");
  }

  // Do day arithmetic on calendar dates so DST never shifts a review by one day.
  function add(day, days) {
    const d = new Date(day + "T00:00:00Z");
    d.setUTCDate(d.getUTCDate() + days);
    return d.toISOString().slice(0, 10);
  }

  function validId(id) {
    return /^(?:W1(?:\.peak)?|W2(?:\.counts)?|W3(?:\.max)?|W4(?:\.batch)?|G1(?:\.peaks)?|G3(?:\.fast)?|M26(?:\.pd)?|P1\.c|P3\.(?:cpp|rs)|M(?:0[1-9]|[12]\d|30)(?:-[123]|\.k[1-4]))$/.test(id);
  }

  function restore(enabling = false) {
    try {
      const raw = localStorage.getItem(key);
      if (raw === null) {
        if (enabled) items = {};
        enabled = enabling;
        return;
      }
      const data = JSON.parse(raw);
      if (data?.version !== 1 || !data.items || typeof data.items !== "object" ||
          Array.isArray(data.items)) throw new Error("invalid notebook");
      const clean = {};
      const validDate = d => typeof d === "string" && /^\d{4}-\d\d-\d\d$/.test(d) && add(d, 0) === d;
      for (const [id, record] of Object.entries(data.items)) {
        const {state, day, due, help, stage} = record;
        if (!validId(id) || typeof state !== "string" || !Object.hasOwn(states, state) ||
            !validDate(day) || (help !== "" && !validDate(help)) || !Number.isInteger(stage) ||
            stage < 0 || stage > 4 || (stage === 4 ? due !== "" : !validDate(due))) {
          throw new Error("invalid record");
        }
        clean[id] = {state, day, due, help, stage};
        if (reviewMistakes.valid(id, record.cause)) clean[id].cause = record.cause;
      }
      const next = enabling ? mergePracticeRecords(key, raw, items, clean) : clean;
      if (!next) {
        warning = "尚未合入。已保留本页临时安排，未改动本机记录。";
        return;
      }
      items = next;
      snapshot = raw;
      enabled = true;
    } catch {
      enabled = false;
      warning = "本机记录无法读取。当前练习仅在本页保留。";
    }
  }

  function save() {
    if (!enabled) return;
    try {
      snapshot = JSON.stringify({version: 1, items});
      localStorage.setItem(key, snapshot);
      window.dispatchEvent(new CustomEvent("progress-local-change", {detail: {key}}));
    } catch {
      enabled = false;
      warning = "本机保存失败。刷新前请检查浏览器存储设置。";
    }
  }

  function update(old, state, day) {
    const help = state === "helped" ? day : old?.help || "";
    const due = old?.due && day >= old.due;
    if (state === "retry") {
      const failed = old?.state === "missed" || (old?.stage > 0 && due);
      return {state: failed ? "missed" : "retry", day, due: day, help, stage: 0};
    }
    // A hint or a same-day solution after a hint is practice, never an independent pass.
    if (state === "helped" || help === day) {
      return {state: "helped", day, due: add(day, 1), help, stage: 0};
    }
    if (old?.stage && !due) return old;
    const stage = (old?.stage || 0) + 1;
    // After an on-time attempt these gaps give +1, +7, +30. Late passes keep a full gap.
    return {state: "solo", day, due: stage === 4 ? "" : add(day, [0, 1, 6, 23][stage]), help, stage};
  }

  function mark(id, state, onlyTracked = false, cause) {
    if (!validId(id)) return;
    if (enabled) restore(); // Includes consent changes made in another tab.
    if (onlyTracked && !items[id]) return;
    let previous = items[id];
    if (id.includes(".k")) {
      // Use a pre-notebook rating as the first independent attempt on the same pair.
      const imported = drills.reviewRecords()[id];
      if (imported && (!previous || imported.day > previous.day)) {
        previous = update(previous, imported.state, imported.day);
      }
    }
    if (state) {
      items[id] = update(previous, state, today());
      if (state === "helped") cause = previous?.cause;
      if (reviewMistakes.valid(id, cause)) items[id].cause = cause;
    } else delete items[id];
    save();
    redraw?.();
  }

  restore();
  window.addEventListener("storage", event => {
    if (enabled && (event.key === key || event.key === null)) {
      warning = "";
      restore();
    }
    if ([null, key, "reading-library/retry/v1", "reading-library.drills.v1"].includes(event.key)) redraw?.();
  });
  window.addEventListener("focus", () => redraw?.());
  window.addEventListener("progress-merged", ({detail}) => {
    if (!enabled && detail.changed.includes(key) && !Object.keys(items).length) {
      restore();
      redraw?.();
    }
  });
  const labTasks = {
    summarize: "W1", first_peak: "W1.peak",
    snapshot: "W2", counts: "W2.counts",
    brute_nonempty: "W3", max_nonempty: "W3.max",
    equal_range: "W4", batch: "W4.batch",
    parse_minutes: "G1", parse_peaks: "G1.peaks",
    brute_routes: "G3", shortest_routes: "G3.fast",
    summarize_activity: "M26", m26_pandas: "M26.pd",
    p1_c: "P1.c", p3_cpp: "P3.cpp", p3_rust: "P3.rs"
  };
  const fourWeeks = "零基础前四周学习路线.md";
  const labMeta = {
    W2: ["引用快照 · 逐行复制不共享", "W2 编程", "snapshot", fourWeeks, "第-2-周理解数据引用与运行成本", "上次未通过。检查外层和每一行是否都新建了副本，且未改动原列表。"],
    "W2.counts": ["运行成本 · 单层、双层与扩容搬移", "W2 编程", "counts", fourWeeks, "第-2-周理解数据引用与运行成本", "上次未通过。逐项核对 n = 0、3、4、5 时容量翻倍前搬移的元素数。"],
    W3: ["最大非空段 · 暴力枚举基线", "W3 编程", "brute_nonempty", fourWeeks, "第-3-周从暴力解走到可解释的算法", "上次未通过。用空列表和全负数数组检查是否至少选了一项。"],
    "W3.max": ["最大非空段 · 线性扫描", "W3 编程", "max_nonempty", fourWeeks, "第-3-周从暴力解走到可解释的算法", "上次未通过。对照暴力基线，检查全负数与重新起点时的状态更新。"],
    W4: ["二分边界 · 查找重复区间", "W4 编程", "equal_range", fourWeeks, "第-4-周边界容器选择与测试", "上次未通过。用重复值和不存在的目标值核对左右半开边界。"],
    "W4.batch": ["工单队列 · 容量与配额模拟", "W4 编程", "batch", fourWeeks, "第-4-周边界容器选择与测试", "上次未通过。核对配额为 0、队满拒收和非法参数抛出 ValueError 的顺序。"],
    G1: ["表格汇总 · 校验与精确行号", "G1 编程", "parse_minutes", "知识体系补全/G1.md", "独立任务--学习时长汇总", "上次未通过。核对表头、空末列和异常消息里的物理行号 line N。"],
    "G1.peaks": ["表格峰值 · 按学科取最大值", "G1 编程", "parse_peaks", "知识体系补全/G1.md", "陌生验收--改变分组规则", "上次未通过。确认前两项仍累加全部记录，字典改为保留各学科最大值。"],
    G3: ["图论基线 · 暴力枚举最短路线数", "G3 编程", "brute_routes", "知识体系补全/G3.md", "第-3-次不看示例独立验收", "上次未通过。核对单站、不可达和存在更短直达边时的步数与走法数。"],
    "G3.fast": ["图论 DP · 线性扫描最短路线数", "G3 编程", "shortest_routes", "知识体系补全/G3.md", "第-3-次不看示例独立验收", "上次未通过。按编号顺序松弛并保留原图，核对更短重置与等长累加。"],
    M26: ["数据报告 · 去重、缺失值与广播", "M26 编程", "summarize_activity", "知识体系补全/M26.md", "2-发布一份能复算的报告", "上次未通过。核对独立 \\r、? 与 0 冲突以及整数 0/1 达标值（勿用布尔值）。"],
    "M26.pd": ["数据报告 · NumPy / pandas 复算", "M26 沙箱", "m26_pandas", "知识体系补全/M26.md", "3-一次比较两套目标", "上次未通过。核对 dtype=str、去重冲突、广播形状 (2, 1, 3) 与整数 0/1 达标值。"],
    "P1.c": ["C11 字节区间与管道批处理", "P1 沙箱", "p1_c", "知识体系补全/P1-c.md", "m01", "上次未通过。检查 9 <= n <= 16、失败保留旧输出、ferror(stdin) 与末尾半行。"],
    "P3.cpp": ["C++17 整数栈机 · 值与生存期", "P3 沙箱", "p3_cpp", "知识体系补全/P3-native.md", "m18", "上次未通过。检查单词上限 64、栈峰值 8、终态深度 1 及减法操作数顺序。"],
    "P3.rs": ["Rust 2021 整数栈机 · 借用与 Result", "P3 沙箱", "p3_rust", "知识体系补全/P3-native.md", "m17", "上次未通过。检查空白切词（含 \\x0b）、先弹出右操作数与零警告编译。"]
  };
  const taskId = detail => labTasks[detail?.task] || "W1";
  // Lesson events have a four-field public contract. Keep the diagnosis local
  // to this notebook, keyed by this synchronous dispatch only.
  const lessonCauses = new WeakMap();
  function gradeLesson(task, data) {
    const detail = {mode:"test", task, reason:data.reason, passed:data.passed};
    const cause = reviewMistakes.diagnose({...data, task});
    if (cause) lessonCauses.set(detail, cause);
    try { window.dispatchEvent(new CustomEvent("lab-attempt", {detail})); }
    finally { lessonCauses.delete(detail); }
  }
  window.addEventListener("lab-attempt", ({detail}) => {
    if (detail?.reason === "unsupported") return;
    // A custom input may be much larger than the self-test cases. If
    // the worker stops before a verdict, leave the review date intact.
    if (detail?.mode === "run" && ["timeout", "limit", "output"].includes(detail.reason)) return;
    if (detail?.passed === false) {
      mark(taskId(detail), "retry", false, lessonCauses.get(detail) || reviewMistakes.diagnose(detail));
    }
    else if (detail?.passed === true && detail.mode === "test") mark(taskId(detail), "solo");
  });
  window.addEventListener("lab-hint", ({detail}) => mark(taskId(detail), "helped"));

  function practice(id, bank) {
    if (id.startsWith("W1")) {
      const peak = id === "W1.peak";
      const go = () => switchTab("lab", true, peak ? "first_peak" : "summarize");
      return {title: peak ? "并列最大值 · 找出首次位置" : "学习时长 · 区分空项和零",
        type: "W1 编程", go, lesson: () => loadDoc(weekOne, false,
          peak ? "第-3-次-独立验收" : "第-2-次-逐项追踪循环")};
    }
    if (Object.hasOwn(labMeta, id)) {
      const [title, type, taskName, docPath, anchor] = labMeta[id];
      return {title, type, go: () => switchTab("lab", true, taskName),
        lesson: () => loadDoc(docPath, false, anchor)};
    }
    const code = id.slice(0, 3);
    if (id.includes(".k")) {
      const part = id.slice(4);
      const go = () => drills.open(code, part);
      return {title: treeData.drills[code]?.[part]?.title || id, type: code + " 精练 " + part[1],
        go, lesson: () => showMap(code)};
    }
    const q = bank?.get(id);
    return {title: q?.concept || id, type: code + " 自测 " + id.at(-1),
      go: () => quiz.openModule(id), lesson: () => q ? openTask({page: q.target}) : showMap(code)};
  }

  function collect(bank, formal, now) {
    const records = {...items};
    for (const id of quiz.retryIds()) {
      records[id] ||= {state: "retry", day: "", due: now, help: "", stage: 0};
    }
    for (const [id, legacy] of Object.entries(drills.reviewRecords())) {
      // A newer imported rating supersedes the old one. A same-day hint keeps precedence.
      if (!records[id] || records[id].day < legacy.day) {
        records[id] = update(records[id], legacy.state, legacy.day);
      }
    }
    const tasks = new Map();
    for (const [id, r] of Object.entries(records)) {
      const retry = id === "W1" ? "上次未通过。换一组含零或空项的输入，逐格检查。"
        : id === "W1.peak" ? "上次未通过。用两个并列最大值检查保留的是哪个位置。"
        : Object.hasOwn(labMeta, id) ? labMeta[id][5]
        : id.includes(".k") ? "这一组还要再练。先核对 A 的步骤，再用新条件重做 B。"
        : "上次选错了。重新判断，再解释其他选项错在哪里。";
      const reason = r.state === "missed" ? "延迟复测时再次出错，先找出遗漏的条件。"
        : r.state === "helped" ? "上次用过提示，下一次合上示例独立完成。"
        : r.state === "retry" ? retry
        : r.stage === 4 ? "三次间隔练习已完成。"
        : "上次独立答对，" + steps[r.stage] + "换个例子再检验。";
      tasks.set(id, {id, ...practice(id, bank), ...r, reason});
    }
    for (const row of formal) {
      if (!row.due) continue;
      // The formal W1 task and its programming exercise can coexist on one card.
      const task = tasks.get(row.id) || {id: row.id, title: row.title, type: row.id + " 路线", help: ""};
      task.formal = row;
      if (!task.due || row.due < task.due) task.due = row.due;
      tasks.set(row.id, task);
    }
    const priority = t => t.formal?.review ? 0 : t.state === "missed" ? 1 : 2;
    return [...tasks.values()].sort((a, b) => priority(a) - priority(b) ||
      a.due.localeCompare(b.due) || a.id.localeCompare(b.id));
  }

  function card(task, now) {
    const row = node("li", "review-row");
    row.dataset.task = task.id;
    const info = node("div", "review-info");
    const label = task.state ? states[task.state] : task.formal.status;
    const header = node("div", "review-origin", task.type);
    header.append(node("span", "review-" + (task.state || "formal"), label));
    info.append(header, node("h2", "", task.title));
    if (task.cause) info.append(node("p", "", "上次结果符合「" + reviewMistakes.label(task.cause) + "」的表现。"));
    if (task.reason && (!task.cause || task.state !== "retry")) info.append(node("p", "", task.reason));
    if (task.formal) {
      const f = task.formal;
      info.append(node("p", "", f.action ? "路线到期 · " + f.action : "路线已安排复测，请按评分表换题重做。"));
    }
    const dates = node("div", "review-dates");
    const due = !task.due ? "已完成本轮" : "下次复测　" + task.due +
      (task.due === now ? "（今天）" : task.due < now ? "（已到期）" : "");
    dates.append(node("span", "", due), node("span", "", "最近求助　" + (task.help || "暂无记录")));
    info.append(dates);
    const actions = node("div", "review-actions");
    if (task.formal) actions.append(action("打开路线任务", () => openTask(task.formal), "primary"));
    if (task.cause) actions.append(action("练一道同类新题", () => reviewMistakes.practice(task.cause), "text-link"));
    if (task.go) actions.append(action("重做这题", task.go, task.formal ? "text-link" : "primary"));
    if (task.lesson) actions.append(action(task.id.includes(".k") ? "回到模块" : "回看讲义", task.lesson, "text-link", "right"));
    row.append(info, actions);
    return row;
  }

  // Deferral changes only the display order in this tab, never a due date.
  const deferred = new Set();
  let deferredDay = today();
  function batch(tasks, focus) {
    const rank = t => (deferred.has(t.id) ? 8 : 0) +
      (focus.has(t.id.split(/[.-]/)[0]) ? 0 : 4) +
      (t.state === "missed" ? 0 : t.state === "retry" ? 1 : t.formal ? 2 : 3);
    return [...tasks].sort((a, b) => rank(a) - rank(b) ||
      (b.day || "").localeCompare(a.day || "") || a.due.localeCompare(b.due) ||
      a.id.localeCompare(b.id));
  }

  async function open() {
    const id = requestId;
    const content = document.getElementById("content");
    content.className = "dashboard review-book";
    content.textContent = "正在合并练习记录…";
    const [quizData, plan] = await Promise.allSettled([quiz.bank(), readPlan()]);
    if (id !== requestId) return;
    const title = node("h1", "", "错题与复习");
    const intro = node("p", "", "优先复习到期题目。");
    const tabs = node("div", "review-tabs");
    const panel = node("section", "review-list surface");
    const stats = node("div", "review-count");
    stats.setAttribute("role", "status");
    let chosen;
    const groups = ["今天练", "接下来", "已完成"];
    const buttons = groups.map((name, i) => action(name, () => { chosen = i; redraw(); }));
    tabs.append(...buttons);
    const privacy = node("section", "review-storage");
    const label = node("label");
    const toggle = node("input");
    toggle.type = "checkbox";
    label.append(toggle, "在这个浏览器保留复习安排");
    const message = node("p", "review-error");
    message.setAttribute("role", "status");
    privacy.append(label, node("p", "", "默认刷新即清。取消勾选只删除本机复习安排。"), message);
    const rules = node("details", "review-rules");
    rules.append(node("summary", "", "复测日期怎么算？"),
      node("p", "", "做错先重做。借助提示后隔天再试。同日看过提示再答对只算练习。独立通过后分别间隔 1、6、23 天复测，提前练习不推进日期，复测失误重新开始。查看解答不会增加成绩。"),
      node("p", "", "这里的完成只代表本轮练习结束。路线任务的复测日期跟随学习记录，完成后仍需单独自评。"));
    const notices = [];
    if (!plan.value?.rows) notices.push("当前无法读取路线复测，仍可练习浏览器里的题。");
    if (!quizData.value) notices.push("自测题库暂不可用。");
    const practice = node("div", "review-actions");
    practice.append(action("薄弱项 · 精练回练", () => drills.review(), "text-link", "right"));
    content.replaceChildren(title, intro, tabs, stats, panel, practice, rules, privacy);
    toggle.onchange = () => {
      warning = "";
      if (toggle.checked) {
        restore(true);
        save();
      } else {
        enabled = false;
        warning = removePracticeRecords(key, snapshot);
      }
      redraw();
    };
    redraw = () => {
      if (!content.contains(panel)) { redraw = null; return; }
      const now = today();
      const tasks = collect(quizData.value, plan.value?.rows || [], now);
      const byDay = [[], [], []];
      for (const t of tasks) byDay[!t.due ? 2 : t.due <= now ? 0 : 1].push(t);
      if (now !== deferredDay) {
        deferred.clear();
        deferredDay = now;
      }
      const dueIds = new Set(byDay[0].map(t => t.id));
      for (const id of deferred) if (!dueIds.has(id)) deferred.delete(id);
      const active = chosen ?? Math.max(0, byDay.findIndex(group => group.length));
      buttons.forEach((button, i) => {
        button.setAttribute("aria-pressed", String(active === i));
        button.textContent = groups[i] + "　" + byDay[i].length;
      });
      toggle.checked = enabled;
      message.textContent = warning;
      stats.textContent = notices.join(" ");
      if (byDay[active].length) {
        const list = node("ol");
        const due = byDay[active];
        if (active !== 0 || (due.length <= 3 && !deferred.size)) {
          for (const t of due) list.append(card(t, now));
          panel.replaceChildren(list);
        } else {
          const route = plan.value?.focus?.rows || [];
          const ranked = batch(due, new Set(route.map(row => row.id)));
          const rest = node("details"), later = node("ol");
          const count = Math.min(3, ranked.filter(t => !deferred.has(t.id)).length);
          const why = node("p", "", count
            ? "先练 " + count + " 项 · 当前目标及先修优先，同组先看复测失误和近期错题。暂缓仅调整本页今天的顺序。"
            : "今天余下的练习都已暂缓。点「恢复」可重新加入。");
          rest.open = !count || !!panel.querySelector("details[open]");
          for (const [i, t] of ranked.entries()) {
            const row = card(t, now);
            row.querySelector(".review-actions").append(action(deferred.has(t.id) ? "恢复" : "本次暂缓", () => {
              if (deferred.has(t.id)) deferred.delete(t.id);
              else deferred.add(t.id);
              redraw();
            }, "text-link"));
            (i < count ? list : later).append(row);
          }
          rest.append(node("summary", "", "余下 " + (ranked.length - count) + " 项（含暂缓）"), later);
          panel.replaceChildren(why, list, rest);
          const fresh = route.find(r => !r.passed && !r.review);
          if (fresh) panel.append(action("继续新课 · " + fresh.id, () => openUnit(fresh), "text-link"));
        }
      } else {
        const empty = node("div", "review-empty");
        empty.append(node("h2", "", ["今天没有积压的练习", "还没有排到以后的复测", "还没有完成整轮复测"][active]),
          action("练第 1 周统计题", () => switchTab("lab"), "primary", "arrow"),
          action("去做自测", () => switchTab("quiz"), "text-link", "right"));
        panel.replaceChildren(empty);
      }
    };
    redraw();
    title.tabIndex = -1;
    title.focus({preventScroll: true});
  }
  // The four-week path displays the same last result as the review book.
  return {open, mark, gradeLesson, collect, today, add, validId, describe: practice, reschedule: update,
    stateOn: (id, day) => items[id]?.day === day ? items[id].state : undefined,
    labState: name => items[labTasks[name]]?.state};
})();
