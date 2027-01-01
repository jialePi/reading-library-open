"use strict";

// Drill status is a learner's judgment of a whole pair of questions.
// Keep it separate from both the multiple-choice queue and the formal study log.
const drills = (() => {
  const guide = "知识体系补全/分步精练.md";
  const folder = "知识体系补全/精练/";
  const key = "reading-library.drills.v1";
  const labels = {retry: "需要重做", helped: "借助提示", solo: "独立完成"};
  const order = ["retry", "helped", "new", "solo"];
  let records = {}, saving = false, snapshot = null, initialized = false, notice = "";
  let filter = "weak", moduleFilter = "";
  let refresh = null;

  function element(tag, text, cls) {
    const node = document.createElement(tag);
    if (text) node.textContent = text;
    if (cls) node.className = cls;
    return node;
  }

  function button(text, run, cls) {
    const control = element("button", text, cls);
    control.type = "button";
    control.onclick = run;
    return control;
  }

  function open(code, part = "") {
    loadDoc(code ? folder + code + ".md" : guide, false, part);
  }

  function today() {
    const now = new Date();
    return [now.getFullYear(), String(now.getMonth() + 1).padStart(2, "0"),
      String(now.getDate()).padStart(2, "0")].join("-");
  }

  function parse(text) {
    const data = JSON.parse(text);
    if (data?.version !== 1 || !data.items || typeof data.items !== "object" ||
        Array.isArray(data.items)) throw new Error("bad data");
    const clean = {};
    for (const [id, value] of Object.entries(data.items)) {
      const parts = /^(M\d\d)\.(k[1-4])$/.exec(id);
      if (!parts || !treeData.drills[parts[1]]?.[parts[2]] ||
          typeof value?.state !== "string" || !Object.hasOwn(labels, value.state) ||
          typeof value.day !== "string" || !/^\d{4}-\d\d-\d\d$/.test(value.day) ||
          new Date(value.day).toISOString().slice(0, 10) !== value.day) throw new Error("bad mark");
      clean[id] = {state: value.state, day: value.day};
    }
    return clean;
  }

  function serialize() {
    return JSON.stringify({version: 1, items: records});
  }

  function sync(enabling = false) {
    initialized = true;
    try {
      const raw = localStorage.getItem(key);
      if (raw === null) {
        if (saving) records = {};
        saving = enabling;
        return;
      }
      const clean = parse(raw);
      const next = enabling ? mergePracticeRecords(key, raw, records, clean) : clean;
      if (!next) {
        notice = "尚未合入。已保留本页临时自评，未改动本机记录。";
        return;
      }
      records = next;
      snapshot = raw;
      saving = true;
    } catch {
      saving = false;
      notice = "浏览器记录不可用。现在只在本页保留自评，可到清单导出。";
    }
  }

  function save() {
    if (!saving) return;
    try {
      snapshot = serialize();
      localStorage.setItem(key, snapshot);
      window.dispatchEvent(new CustomEvent("progress-local-change", {detail: {key}}));
    } catch {
      saving = false;
      notice = "浏览器无法保存。请从回练清单导出一份副本。";
    }
  }

  // Read the latest marks and preference before writing, including a cancellation
  // in a different tab. Never save a typed answer or a paragraph from a solution.
  function mark(id, state) {
    notice = "";
    if (saving) sync();
    window.reviewBook?.mark(id, state);
    if (state) records[id] = {state, day: today()};
    else delete records[id];
    save();
    refresh?.();
  }

  window.addEventListener("storage", event => {
    if (!saving || (event.key !== key && event.key !== null)) return;
    notice = "";
    sync();
    refresh?.();
  });
  window.addEventListener("progress-merged", ({detail}) => {
    if (initialized && !saving && detail.changed.includes(key) && !Object.keys(records).length) {
      sync();
      refresh?.();
    }
  });

  function storageControls(panel) {
    const consent = element("label");
    const check = element("input");
    check.type = "checkbox";
    consent.append(check, " 在这个浏览器保留精练自评");
    const status = element("p", "", "drill-note");
    status.setAttribute("role", "status");
    check.onchange = () => {
      notice = "";
      if (check.checked) {
        sync(true);
        save();
        if (saving) notice = "已保存。只记录每组的编号、最近一次自评和日期。";
      } else {
        saving = false;
        notice = removePracticeRecords(key, snapshot) || "已移除浏览器中的副本，当前页面仍可练习。";
      }
      refresh?.();
    };

    const exported = button("导出自评", () => {
      const link = document.createElement("a");
      link.download = "drills-" + today() + ".json";
      link.href = URL.createObjectURL(new Blob([serialize()], {type: "application/json"}));
      link.click();
      setTimeout(() => URL.revokeObjectURL(link.href), 1000);
    });
    const file = element("input");
    file.type = "file";
    file.accept = ".json";
    file.hidden = true;
    file.onchange = async () => {
      const chosen = file.files?.[0];
      file.value = "";
      if (!chosen) return;
      try {
        if (chosen.size > 65536) throw new Error("too large");
        const imported = parse(await chosen.text());
        notice = "";
        if (saving) sync();
        let count = 0;
        for (const [id, value] of Object.entries(imported)) {
          if (!records[id] || records[id].day < value.day) {
            records[id] = value;
            count++;
          }
        }
        save();
        notice = "已合入 " + count + " 项。日期相同时保留本页的自评。" + notice;
      } catch {
        notice = "导入失败，原记录未改。请选择由这里导出的精练自评 JSON 文件。";
      }
      refresh?.();
    };
    const tools = element("div", "", "drill-actions");
    tools.append(exported, button("合入自评", () => file.click()), file);
    panel.append(consent,
      element("p", "默认刷新即清。勾选后只存组号、最近一次自评和日期。取消会移除本机副本。合入文件时只补缺项或更新较早的日期，不改变保存设置。", "drill-note"),
      tools, status);
    return () => {
      check.checked = saving;
      exported.disabled = !Object.keys(records).length;
      status.textContent = notice;
    };
  }

  function entries() {
    const items = [];
    for (const [code, groups] of Object.entries(treeData.drills)) {
      for (const [part, task] of Object.entries(groups)) {
        const info = records[code + "." + part];
        items.push({code, part, task, state: info?.state || "new", day: info?.day || ""});
      }
    }
    return items;
  }

  function dashboard(prose) {
    const panel = element("section", "", "drill-panel drill-board");
    panel.setAttribute("aria-label", "回练清单");
    const totals = element("strong");
    const choose = element("div", "", "drill-actions");
    const modules = element("select"), kind = element("select");
    modules.setAttribute("aria-label", "精练模块");
    modules.add(new Option("全部模块", ""));
    for (const [code, course] of Object.entries(treeData.modules)) {
      modules.add(new Option(code + " · " + course.title, code));
    }
    modules.value = moduleFilter;
    modules.onchange = () => { moduleFilter = modules.value; refresh(); };
    kind.setAttribute("aria-label", "按自评筛选");
    for (const [id, label] of Object.entries({weak: "待回练", new: "还没自评", solo: "独立完成", all: "全部知识点"})) {
      kind.add(new Option(label, id));
    }
    kind.value = filter;
    kind.onchange = () => { filter = kind.value; refresh(); };
    const message = element("p", "", "drill-note");
    message.setAttribute("role", "status");
    const list = element("div", "", "drill-list");
    choose.append(modules, kind);
    panel.append(totals, choose, message, list, element("hr"));
    const updateStorage = storageControls(panel);
    prose.querySelector("h1").after(panel);

    refresh = () => {
      const items = entries().filter(item => !moduleFilter || item.code === moduleFilter);
      const weak = item => ["retry", "helped"].includes(item.state);
      const due = items.filter(weak).length;
      const solo = items.filter(item => item.state === "solo").length;
      totals.textContent = "待回练 " + due + "　独立完成 " + solo + " / " + items.length + " 组";
      const matches = items.filter(item => filter === "all" || (filter === "weak" ? weak(item) : filter === item.state));
      matches.sort((a, b) => order.indexOf(a.state) - order.indexOf(b.state) || a.day.localeCompare(b.day));
      message.textContent = matches.length ? "共 " + matches.length + " 组。优先重做，其次练借助过提示的题，同类按日期从早到晚。"
        : filter === "weak" ? "暂时没有待回练项。先选一组开始，做完 A 和 B 再自评。"
        : "这个范围内没有符合条件的知识点。";
      list.replaceChildren();
      if (!matches.length && filter === "weak") {
        const next = items.find(item => item.state === "new" && (moduleFilter || item.code === "M05")) ||
          items.find(item => item.state === "new");
        if (next) list.append(button("开始 " + next.code + " · " + next.task.title,
          () => open(next.code, next.part), "drill-go"));
      }
      for (const {code, part, task, day, state} of matches) {
        const go = button("", () => open(code, part));
        go.append(element("span", code + " · " + part.slice(1) + "　" + task.title),
          element("small", (labels[state] || "还没自评") + (day ? "　" + day : "")));
        list.append(go);
      }
      updateStorage();
    };
    refresh();
  }

  function shortAnswer(task, part, id) {
    const form = element("form", "", "drill-panel drill-check");
    form.autocomplete = "off";
    const controls = element("div", "", "drill-actions");
    const input = element("input");
    input.setAttribute("aria-label", "第 " + part[1] + " 组短答 A");
    input.placeholder = "按题面格式输入";
    input.autocapitalize = "off";
    input.spellcheck = false;
    const submit = element("button", "核对 A", "drill-go");
    submit.type = "submit";
    const hint = element("p", "", "drill-note");
    hint.setAttribute("role", "status");
    form.onsubmit = event => {
      event.preventDefault();
      const value = input.value.trim();
      hint.textContent = !value ? "先填一个答案，卡住可以展开下方提示。"
        : value === task.short ? "与参考值一致。合上提示，独立完成 B。"
        : value === task.wrong ? "与参考写法不同。" + task.nudge
        : "与参考写法不同。检查单位、顺序、分隔符和前导零。需要时展开下面的提示再试。";
      hint.classList.toggle("drill-match", value === task.short);
      // A correct short answer alone says nothing about the transfer task B.
      if (value && value !== task.short) window.reviewBook?.mark(id, "retry");
    };
    input.oninput = () => { hint.textContent = ""; };
    controls.append(input, submit);
    form.append(controls, hint);
    return form;
  }

  // Retain the worked example. Both questions may refer to its notation.
  // Build from rendered nodes so that tables, code and typeset math print too.
  function worksheet(code, part, link) {
    document.getElementById("drill-sheet")?.remove();
    const sheet = element("article", "", "prose");
    sheet.id = "drill-sheet";
    sheet.hidden = true;
    sheet.append(element("header", code + "　分步精练　　日期 ____________　　换题复练 ____________"));
    const range = document.createRange();
    range.setStartBefore(followingBlock(document.getElementById(part)));
    range.setEndBefore(link.closest("p"));
    const material = range.cloneContents();
    material.querySelectorAll(".drill-panel, details, .code-tools, .formula-hint, form, button").forEach(n => n.remove());
    material.querySelectorAll("[id]").forEach(n => n.removeAttribute("id"));
    sheet.append(material);
    const b = sheet.querySelectorAll("h3")[1];
    b.before(element("p", "A　我的结果 ____________　　关键的一步", "drill-write"));
    sheet.append(element("p", "B　改变的条件、我的推导和一个反例", "drill-write drill-long"),
      element("footer", "做完再回 " + code + " 第 " + part[1] + " 组核对。圈出第一处分歧，写下下次要更换的条件。"));
    document.body.append(sheet);
    window.addEventListener("afterprint", () => sheet.remove(), {once: true});
    window.print();
  }

  function judgment(code, part, link, solutions) {
    const id = code + "." + part;
    const panel = element("div", "", "drill-panel drill-mark");
    const choices = element("div", "", "drill-actions");
    const message = element("p", "", "drill-note");
    message.setAttribute("role", "status");
    const buttons = Object.entries(labels).map(([state, label]) => {
      const control = button(label, () => mark(id, state));
      choices.append(control);
      return [state, control];
    });
    const undo = button("清除此组", () => mark(id, ""));
    const tools = element("div", "", "drill-actions");
    tools.append(button("回练清单与保存", () => open()), undo);
    if (!solutions) tools.append(button("打印本组", () => worksheet(code, part, link)));
    panel.setAttribute("role", "group");
    panel.setAttribute("aria-label", code + " 第 " + part[1] + " 组自评");
    panel.append(element("strong", "两题一起评 · 第 " + part[1] + " 组"),
      element("p", "能独立解释 A、推完 B 并指出失效条件，再选独立完成。自评不计入模块成绩。", "drill-note"),
      choices, message, tools);
    link.closest("p").after(panel);
    return () => {
      const info = records[id];
      for (const [state, control] of buttons) control.setAttribute("aria-pressed", String(info?.state === state));
      undo.disabled = !info;
      message.textContent = (info ? info.day + "　" + labels[info.state] + "。 " : "") +
        (saving ? "已开启本机保存。" : "只在本页保留，刷新即清。") + notice;
    };
  }

  function enhance(prose, path) {
    refresh = null;
    const match = /^(知识体系补全\/精练|answers\/drills)\/(M\d\d)\.md$/.exec(path);
    if (!window.marked || (!match && path !== guide)) return;
    if (!Object.keys(treeData.drills).length) {
      prose.prepend(element("p", "精练互动暂不可用，仍可阅读题面。可运行 python3 verify_library.py 检查课程。"));
      return;
    }
    if (!initialized) sync();
    if (!match) return dashboard(prose);
    const code = match[2];
    const solutions = path.startsWith("answers/");
    const shortcuts = element("div", "", "drill-actions drill-shortcuts");
    shortcuts.append(button("换数据练", () => variants.open(code), "quiz-start"),
      button("回练清单与保存", () => open(), "quiz-start"));
    prose.querySelector("h1").after(shortcuts);
    const updates = [];
    const links = Array.from(prose.querySelectorAll("a[href]"));
    for (const [part, task] of Object.entries(treeData.drills[code])) {
      const link = links.find(node => decodeURIComponent(node.getAttribute("href")).endsWith("/" + code + ".md#" + part));
      if (!link) continue;
      if (!solutions) {
        const hint = Array.from(prose.querySelectorAll(":scope > details"))[Number(part[1]) - 1];
        if (hint?.querySelector("summary")?.textContent === "先想一步") {
          const id = code + "." + part;
          hint.before(shortAnswer(task, part, id));
          hint.querySelector("summary").addEventListener("click", () => {
            if (!hint.open) {
              window.reviewBook?.mark(id, "helped");
              window.insights?.hint(id);
            }
          });
          link.addEventListener("click", () => window.reviewBook?.mark(id, "helped"));
        }
      }
      updates.push(judgment(code, part, link, solutions));
    }
    refresh = () => updates.forEach(update => update());
    refresh();
  }

  function review() {
    moduleFilter = "";
    filter = "weak";
    open();
  }

  function reviewRecords() {
    if (!initialized) sync();
    return {...records};
  }
  return {open, enhance, review, reviewRecords};
})();
