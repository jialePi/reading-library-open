"use strict";

let treeData = null;
let currentPath = "README.md";
let currentTab = "kb";
let currentFragment = "";
let requestId = 0;

// Called only when this tab opts into saving. Never overwrite another tab's
// practice or replace a conflicting temporary record without confirmation.
function mergePracticeRecords(key, raw, local, saved) {
  const conflict = Object.entries(local).some(([id, record]) =>
    saved[id] && Object.keys(record).some(field => saved[id][field] !== record[field]));
  if (conflict && !confirm("本机和本页有不同的练习记录。相同题号保留本机记录，其他题号一起保存。继续吗？")) {
    return null;
  }
  if (localStorage.getItem(key) !== raw) return null;
  return {...local, ...saved};
}

// A storage event can be queued behind the click that disables saving.
function removePracticeRecords(key, snapshot) {
  try {
    const current = localStorage.getItem(key);
    if (current !== null && current !== snapshot) return "本机记录已变化。已停止本页保存，未移除新记录。";
    localStorage.removeItem(key);
    return "";
  } catch {
    return "本页已停止保存，但移除本机记录失败。请检查浏览器存储设置。";
  }
}

// A TeX span must survive Markdown's escaping and emphasis rules intact.
// Marked already keeps inline and fenced code opaque to inline extensions.
if (window.marked) {
  marked.use({extensions: [{
    name: "courseFormula",
    level: "inline",
    start(src) { return src.indexOf("$"); },
    tokenizer(src) {
      const match = /^(?:\$\$[^$]+\$\$|\$[^$\n]+\$)/.exec(src);
      if (match) return {type: "courseFormula", raw: match[0]};
    },
    renderer({raw}) {
      return raw.replaceAll("&", "&amp;").replaceAll("<", "&lt;").replaceAll(">", "&gt;");
    }
  }]});
}

// Browser Back should return to the paragraph where a link was followed.
// Store only positions and disclosure indices in the current navigation entry.
function leavePage() {
  const prose = document.getElementById("prose");
  if (!prose || history.state?.doc !== currentPath ||
      document.querySelector(".doc-path")?.textContent !== currentPath) return;
  const folds = Array.from(prose.querySelectorAll("details:not(.today details)"), node => node.open);
  const view = {top: document.querySelector("main").scrollTop, folds};
  history.replaceState({...history.state, view}, "");
}

let treeFailed = false;
const independentTabs = ["progress", "lab", "review", "insights", "quiz"];
function restorePage() {
  document.querySelector("dialog[open]")?.close();
  if (treeData && localPlaces.active()) return localPlaces.restore();
  if (history.state?.split && treeData) return splitChallenge();
  if (history.state?.tab) switchTab(history.state.tab, false, history.state.selection);
  else loadDoc(history.state?.doc || "README.md", false, history.state?.fragment || "", false, history.state?.view);
}

function treeStatus() {
  const target = document.getElementById(currentTab === "search" ? "search-results" : "content");
  target.textContent = treeFailed ? "课程加载失败，请检查连接。" : "正在加载课程…";
  if (treeFailed) target.append(action("重试加载", () => {
    if (currentTab === "search") document.getElementById("q").focus();
    init();
  }, "text-link"));
}

// Normalize reader labels only. Document paths and Markdown anchors stay intact.
function displayTitle(title) {
  return title.replace(/(Shell|C[+][+])与/g, "$1 与").replaceAll("编程第一步", "Python 入门")
    .replaceAll("随堂自测", "自测").replaceAll("第一周", "第 1 周");
}

async function init() {
  treeFailed = false;
  if (!independentTabs.includes(currentTab)) treeStatus();
  try {
    const res = await courseRequest("/api/tree");
    if (!res.ok) throw new Error("课程加载失败");
    const data = await res.json();
    data.source_courses ??= [];
    for (const module of Object.values(data.modules)) module.title = displayTitle(module.title);
    treeData = data;
  } catch {
    treeFailed = true;
    if (!independentTabs.includes(currentTab)) treeStatus();
    return;
  }
  if (currentTab === "search") return enableSearch();
  if (independentTabs.includes(currentTab)) return;
  // Finishing the initial fetch is not a navigation by the user.
  const keepDrawer = document.getElementById("rail").classList.contains("expanded");
  restorePage();
  if (keepDrawer) showSidebar(true);
}

// Presentation preferences apply to reading and practice. No learning state is stored.
function readingStyle() {
  const panel = document.getElementById("reading-style");
  const form = panel.querySelector("form");
  const settings = "reading-library/typography/v1";
  const print = document.getElementById("print-doc");
  let theme = document.documentElement.classList.contains("day") ? "day" : "orbit";
  let choice = ["16", "1.85"];
  try {
    const values = JSON.parse(localStorage.getItem(settings));
    if (Array.isArray(values) && ["16", "18", "20"].includes(values[0]) &&
        ["1.6", "1.85", "2.1"].includes(values[1])) choice = values;
  } catch { /* Browser storage may be disabled. */ }

  function apply(node, [size, spacing]) {
    node.style.setProperty("--reading-size", size + "px");
    node.style.setProperty("--reading-spacing", spacing);
  }

  function values() {
    return [form.elements.size.value, form.elements.spacing.value];
  }

  apply(document.documentElement, choice);
  form.onchange = () => {
    applyTheme(form.elements.theme.value);
    apply(panel, values());
  };
  panel.onclose = () => applyTheme(theme);
  document.getElementById("typography").onclick = () => {
    print.hidden = !document.querySelector("#prose.prose");
    form.elements.theme.value = theme;
    [form.elements.size.value, form.elements.spacing.value] = choice;
    apply(panel, choice);
    panel.showModal();
  };
  form.onsubmit = event => {
    if (event.submitter.value !== "save") return;
    theme = form.elements.theme.value;
    choice = values();
    apply(document.documentElement, choice);
    try {
      localStorage.setItem("rl.appearance", theme);
      localStorage.setItem(settings, JSON.stringify(choice));
    } catch { /* Still apply for the current document. */ }
  };
  print.onclick = () => { panel.close(); window.print(); };
}

readingStyle();

function measureFormula(formula) {
  if (!formula.clientWidth) return; // Collapsed answers will be measured when opened.
  const hint = formula.nextElementSibling;
  const shown = hint?.classList.contains("formula-hint");
  if (formula.scrollWidth > formula.clientWidth + 2) {
    if (shown) return;
    formula.tabIndex = 0;
    const note = document.createElement("span");
    note.textContent = "左右滑动或用方向键查看完整公式";
    note.className = "formula-hint";
    formula.after(note);
  } else if (shown) {
    formula.removeAttribute("tabindex");
    hint.remove();
  }
}

const formulaObserver = new ResizeObserver(entries => {
  for (const entry of entries) measureFormula(entry.target);
});

function watchFormulas(prose) {
  const formulas = prose.querySelectorAll(".katex-display");
  for (const formula of formulas) {
    measureFormula(formula);
    formulaObserver.observe(formula);
  }
  // Font loading can change the width of the contents without resizing their viewport.
  document.fonts.ready.then(() => {
    if (prose.isConnected) formulas.forEach(measureFormula);
  });
}

const toggle = document.getElementById("toggle-nav");

// Desktop collapse survives navigation. The mobile drawer closes on navigation.
const narrowScreen = matchMedia("(max-width: 800px)");
let collapsed = false;

function showSidebar(open) {
  const drawer = narrowScreen.matches && open;
  const visible = narrowScreen.matches ? drawer : !collapsed;
  const label = visible ? "收起目录" : "展开目录";
  document.getElementById("rail").classList.toggle("expanded", drawer);
  document.body.classList.toggle("reading-focus", !narrowScreen.matches && collapsed);
  toggle.setAttribute("aria-expanded", String(visible));
  toggle.setAttribute("aria-label", label);
  toggle.title = label + (!visible && !narrowScreen.matches ? " · Esc" : "");
  document.querySelector(".workspace").inert = drawer;
  if (drawer) document.getElementById("close-nav").focus();
}

toggle.onclick = () => {
  if (!narrowScreen.matches) collapsed = !collapsed;
  showSidebar(true);
};
narrowScreen.addEventListener("change", () => showSidebar(false));
showSidebar(false);
document.addEventListener("keydown", e => {
  if (e.key !== "Escape" || e.defaultPrevented || document.querySelector("dialog[open]")) return;
  if (narrowScreen.matches) {
    if (toggle.getAttribute("aria-expanded") !== "true") return;
  } else if (collapsed) {
    collapsed = false;
  } else return;
  showSidebar(false);
  if (narrowScreen.matches) toggle.focus();
});

// Store one requested heading, never automatic reading history, quiz scores or evidence.
const bookmarkKey = "reading-library/section/v1";
function readBookmark(raw = localStorage.getItem(bookmarkKey)) {
  const place = JSON.parse(raw);
  return place?.path && typeof place.path === "string" && typeof place.title === "string" &&
    typeof place.fragment === "string" ? place : null;
}

function updateResume() {
  const button = document.querySelector(".today .resume");
  if (!button) return;
  let place;
  try { place = readBookmark(); } catch { /* Storage may be disabled. */ }
  button.hidden = !place;
  button.textContent = place ? "接着读 · " + place.title : "";
  button.onclick = place ? () => loadDoc(place.path, false, place.fragment) : null;
}

window.addEventListener("storage", event => {
  if (event.key === bookmarkKey || event.key === null) updateResume();
});

function openTask(row) {
  const [path, fragment = ""] = row.page.split("#");
  loadDoc(path, false, fragment);
}

document.getElementById("bookmark").onclick = () => {
  const panel = document.getElementById("bookmark-panel");
  const saved = document.getElementById("saved-place"), info = panel.querySelector("[role=status]");
  const save = document.getElementById("save-place");
  const choice = document.querySelector(".doc-nav select")?.selectedOptions[0];
  const path = document.querySelector(".doc-path")?.textContent;
  const title = document.querySelector("#prose h1")?.textContent;
  const here = path && title ? {
    path, fragment: choice?.value || "", title: title + (choice?.value ? " · " + choice.text : "")
  } : null;
  save.disabled = !here;
  save.hidden = !here;
  document.getElementById("current-place").textContent =
    here ? "当前位置　" + here.title : "打开讲义后可以保存当前位置。";
  info.textContent = "";
  let displayed;
  // Storage notifications can arrive after a click. Also compare immediately
  // before acting on the single bookmark the reader saw in this dialog.
  function unchanged() {
    try {
      if (localStorage.getItem(bookmarkKey) === displayed) return true;
      info.textContent = "本机书签已更改。请关闭后重新打开书签，核对最新位置。";
    } catch {
      info.textContent = "无法核对本机书签。请检查浏览器存储权限后重新打开。";
    }
    save.disabled = true;
    for (const button of saved.querySelectorAll("button")) button.disabled = true;
    panel.querySelector("button").focus();
    return false;
  }
  function checkChange(event) {
    if (event.key === bookmarkKey || event.key === null) unchanged();
  }
  window.addEventListener("storage", checkChange);
  panel.addEventListener("close", () => window.removeEventListener("storage", checkChange), {once: true});
  function render() {
    let place;
    try {
      displayed = localStorage.getItem(bookmarkKey);
      place = readBookmark(displayed);
    } catch {
      saved.textContent = "暂时无法读取书签。";
      return;
    }
    if (!place) {
      saved.textContent = "还没有保存书签。";
      return;
    }
    const resume = document.createElement("button"), forget = document.createElement("button");
    resume.type = forget.type = "button";
    resume.textContent = "接着读 · " + place.title;
    resume.onclick = () => {
      if (!unchanged()) return;
      panel.close();
      loadDoc(place.path, false, place.fragment);
    };
    forget.textContent = "清除书签";
    forget.onclick = () => {
      if (!unchanged()) return;
      try {
        localStorage.removeItem(bookmarkKey);
        window.dispatchEvent(new CustomEvent("progress-local-change", {detail: {key: bookmarkKey}}));
        updateResume();
        render();
        info.textContent = "已清除书签。";
        panel.querySelector("button").focus();
      } catch { info.textContent = "浏览器不允许修改本地书签。"; }
    };
    saved.replaceChildren(resume, forget);
  }
  save.onclick = () => {
    if (!here || !unchanged()) return;
    try {
      localStorage.setItem(bookmarkKey, JSON.stringify(here));
      window.dispatchEvent(new CustomEvent("progress-local-change", {detail: {key: bookmarkKey}}));
      updateResume();
      render();
      info.textContent = "已保存当前阅读位置。";
    } catch { info.textContent = "浏览器无法保存书签，请检查本地存储设置。"; }
  };
  render();
  panel.showModal();
};

function showReadingOrder(prose, docPath) {
  for (const [code, module] of Object.entries(treeData.modules)) {
    const index = module.items.findIndex(item => item.path === docPath);
    if (index < 0 || code !== moduleFor(docPath)) continue;
    const menu = document.createElement("details");
    menu.className = "lesson-map";
    menu.innerHTML = '<summary></summary><div class="syllabus"></div>';
    menu.firstChild.textContent = code + " · " + module.title + "　" + (index + 1) + " / " + module.items.length;
    const outline = menu.lastChild;
    function button(label, handler) {
      const element = document.createElement("button");
      element.textContent = label;
      element.onclick = handler;
      outline.append(element);
      return element;
    }
    button("返回课程目录", () => showMap(code));
    if (treeData.series[code]?.advanced) {
      button("这篇讲义的配套实例", () => loadDoc(treeData.series[code].advanced, false, "case" + (index + 1)));
    }
    button("查看先修与结业任务", () => loadDoc(treeData.route, false, code.toLowerCase()));
    button("练四组短答与迁移", () => drills.open(code));
    let goal = "";
    module.items.forEach((item, i) => {
      if (goal !== item.goal) {
        goal = item.goal;
        const description = document.createElement("div");
        description.className = "goal";
        description.textContent = goal;
        outline.append(description);
      }
      const link = button((i + 1) + ". " + item.title, () => loadDoc(item.path));
      if (i === index) link.setAttribute("aria-current", "page");
    });
    prose.before(menu);
    document.querySelector(".doc-path").hidden = true;
  }

  // Keep the Markdown links usable as-is outside this reader.
  for (const p of prose.querySelectorAll(":scope > p")) {
    if (!/^M\d\d · 第 \d+\/\d+ 讲$/.test(p.firstElementChild?.textContent || "")) continue;
    if (p.previousElementSibling?.tagName === "HR") p.previousElementSibling.remove();
    if (p.firstElementChild.textContent.slice(0, 3) !== moduleFor(docPath)) {
      p.remove();
      continue;
    }
    p.classList.add("reading-footer");
    p.replaceChildren(...p.querySelectorAll("a"));
  }
}

function selectTab(tab) {
  window.lessonLab?.close();
  if (currentTab === "lab") window.firstLab?.close();
  if (currentTab === "systems") window.systemStudio?.close?.();
  if (currentTab === "algorithms") algorithmStudio.close();
  window.lessonTutor?.close();
  formulaObserver.disconnect();
  showSidebar(false);
  requestId++;
  document.querySelector("main").onscroll = null;
  currentTab = tab;
  updateShell(tab);
}

function highlightTab(tab) {
  document.querySelectorAll(".tab").forEach(el => {
    const active = el.dataset.nav === tab;
    el.classList.toggle("active", active);
    if (active) el.setAttribute("aria-current", "page");
    else el.removeAttribute("aria-current");
  });
}

function switchTab(tab, push = true, selection = "") {
  if (push && tab === "search" && tab === currentTab) {
    showSidebar(false);
    const input = document.getElementById("q");
    input.focus();
    input.select();
    return;
  }
  if (push && (tab !== currentTab || selection !== history.state?.selection)) {
    leavePage();
    const fromRoad = tab === "algorithms" && algorithmRoadmap.isRoute();
    history.pushState(tab === "kb" ? {doc: currentPath, fragment: currentFragment} : {tab, selection, fromRoad}, "", location.pathname);
  }
  selectTab(tab);
  if (!treeData && tab !== "search" && !independentTabs.includes(tab)) return treeStatus();
  if (tab === "kb") {
    loadDoc(currentPath, false, currentFragment, false);
  } else if (tab === "map") {
    renderMap(selection);
  } else if (tab === "systems") {
    window.systemStudio.show(selection);
  } else if (tab === "algorithms") {
    algorithmStudio.show(selection);
    if (history.state?.fromRoad) breadcrumb("算法推演", "返回专题路线", () => history.back());
  } else if (tab === "cases") {
    renderCases();
  } else if (tab === "lab") {
    const validSelection = [
      "W1","W2","W3","W4","G1","G3","M26","DATA","P1C","P3CPP","P3RS",
      "summarize","first_peak","snapshot","counts","brute_nonempty","max_nonempty","equal_range","batch",
      "parse_minutes","parse_peaks","brute_routes","shortest_routes","summarize_activity",
      "m26_pandas","p1_c","p3_cpp","p3_rust"
    ];
    firstLab.open(validSelection.includes(selection) ? selection : undefined);
  } else if (tab === "review") {
    reviewBook.open();
  } else if (tab === "insights") {
    insights.open();
  } else if (tab === "progress") {
    learningProgress.open();
  } else if (tab === "library") {
    renderLibrary();
  } else if (tab === "search") {
    renderSearchView();
  } else if (tab === "quiz") {
    quiz.show(requestId);
  } else if (tab === "study") {
    studyTarget = !push && history.state?.preview ? history.state.preview.target : learningGoal.target;
    studyVia = !push && history.state?.preview ? history.state.preview.via : learningGoal.via;
    renderPlan();
  } else {
    lessonModule = selection;
    lessonQuery = push ? "" : history.state?.query || "";
    renderCatalogView();
  }
}

const goalKey = "reading-library.goal.v1";
let learningGoal = {target:"G1", via:""}, savedGoal = null;
try {
  const raw = localStorage.getItem(goalKey);
  const saved = JSON.parse(raw);
  const validTarget = /^(all|W[1-4]|[GBR][1-3]|P[1-6]|M(0[1-9]|[12]\d|30))$/;
  if (validTarget.test(saved?.target) && (saved.via === "" ||
      (saved.target === "P6" && ["M12", "M29"].includes(saved.via)) ||
      (saved.target.startsWith("R") && /^P[1-6]$/.test(saved.via)))) {
    learningGoal = {target:saved.target, via:saved.via};
    savedGoal = raw;
  }
} catch {}
let studyTarget = learningGoal.target, studyVia = learningGoal.via;
function goalText() {
  return "目标 " + learningGoal.target + (learningGoal.via ? " 经 " + learningGoal.via : "") +
    (savedGoal !== null ? " · 本机保存" : " · 本页有效");
}

function goalLabel() {
  return node("bdi", "goal-label", goalText());
}

// Keep the preview and any diagnostic answers in this tab. A stale checkbox
// must not silently restore a removed goal or delete a different one.
function detachGoal() {
  savedGoal = null;
  for (const label of document.querySelectorAll(".goal-label")) label.textContent = goalText();
  const keep = document.getElementById("study-keep");
  if (keep) {
    keep.checked = false;
    document.getElementById("study-notice").textContent =
      "本机目标已更改，本页保留当前预览。刷新可读取本机目标。";
  }
}
window.addEventListener("storage", event => {
  if (savedGoal === null || (event.key !== goalKey && event.key !== null)) return;
  try { if (localStorage.getItem(goalKey) === savedGoal) return; } catch {}
  detachGoal();
});

async function renderPlan(restoreFocus = "") {
  history.replaceState({...history.state, preview:{target:studyTarget, via:studyVia}}, "");
  const id = ++requestId;
  const response = await courseRequest("/api/plan?" + new URLSearchParams({target: studyTarget, via: studyVia}), {cache: "no-store"});
  const data = await response.json();
  if (id !== requestId) return;
  const box = document.getElementById("content");
  if (data.error) {
    box.textContent = data.error;
    return;
  }
  box.innerHTML = `
    <h1 class="page-title">我的路线</h1>
    <div class="study-header"><label for="study-target">学习目标</label><select aria-label="学习目标" id="study-target"></select>
      <select aria-label="指定分支" id="study-via" hidden></select></div>
    <div class="study-summary"><span id="study-count"></span><progress aria-label="已掌握" id="study-meter"></progress></div>
    <p class="study-note">先做到期复测，完成后在终端自评。</p>
    <div class="course-links">
      <button class="text-link" onclick="loadDoc('知识体系补全/验收与复测.md')">怎样记录成绩？</button>
      <button class="text-link" onclick="drills.open()">分步精练与回练清单</button>
      <button class="text-link" onclick="loadDoc('知识体系补全/阶段学习路线与综合任务.md')">完整路线</button>
    </div>
    <div id="study-list"></div>`;
  if (data.offline) {
    box.querySelector(".study-note").textContent = window.publishedReader ?
      "按课程顺序展示。浏览器记录可在「进度与备份」中导出。" :
      "离线显示原始学习顺序。连接本机阅读器后可读取终端的自评进度。";
  }
  const keep = node("input");
  keep.type = "checkbox";
  keep.id = "study-keep";
  keep.checked = savedGoal !== null;
  const label = node("label");
  label.append(keep, " 在此浏览器保存目标和分支");
  const controls = node("div", "study-note");
  const description = node("p");
  description.append(goalLabel(), " · 确认后切换目标");
  const notice = node("span");
  notice.id = "study-notice";
  notice.setAttribute("role", "status");
  controls.append(description, label,
    action("设为学习目标", () => {
      if (id !== requestId) return;
      const goal = {target:studyTarget, via:studyVia};
      try {
        if (keep.checked) {
          const current = localStorage.getItem(goalKey), next = JSON.stringify(goal);
          if (current !== savedGoal && current !== next) {
            if (!confirm("本机目标已在其他页面更改。要用当前预览替换并开启保存吗？") ||
                current !== localStorage.getItem(goalKey)) return detachGoal();
          }
          localStorage.setItem(goalKey, next);
          savedGoal = next;
        } else {
          if (savedGoal !== null && localStorage.getItem(goalKey) === savedGoal) localStorage.removeItem(goalKey);
          savedGoal = null;
        }
      } catch { savedGoal = null; alert("本机设置未更新，请检查存储权限。"); }
      learningGoal = goal;
      renderPlan();
    }), notice, diagnostic(data));
  box.querySelector(".study-summary").before(controls);
  if (studyTarget !== "all") {
    const hint = document.createElement("p");
    hint.className = "study-note";
    hint.textContent = "仅显示目标与先修。";
    const all = document.createElement("button");
    all.className = "study-full";
    all.textContent = "查看全部课程";
    all.onclick = () => {
      studyTarget = "all";
      studyVia = "";
      renderPlan("study-target");
    };
    hint.append(all);
    box.querySelector(".study-summary").before(hint);
  }
  const select = document.getElementById("study-target");
  for (const [code, title] of Object.entries(data.targets)) {
    select.add(new Option(code === "all" ? title : code + " · " + displayTitle(title), code));
  }
  select.value = studyTarget;
  select.onchange = () => { studyTarget = select.value; studyVia = ""; renderPlan("study-target"); };
  const via = document.getElementById("study-via");
  via.hidden = !data.choices.length;
  via.add(new Option("按学习记录自动选择", ""));
  for (const code of data.choices) via.add(new Option(code + " · " + displayTitle(data.targets[code]), code));
  via.value = studyVia;
  via.onchange = () => { studyVia = via.value; renderPlan("study-via"); };
  if (restoreFocus) document.getElementById(restoreFocus).focus();
  const master = data.rows.filter(r => r.status === "已掌握").length;
  const due = data.rows.filter(r => r.review).length;
  const meter = document.getElementById("study-meter");
  meter.max = data.rows.length;
  meter.value = master;
  document.getElementById("study-count").textContent =
    `已掌握 ${master} / ${meter.max}　到期 ${due} 项`;
  const list = document.getElementById("study-list");
  if (data.other_due.length) {
    const reviews = document.createElement("details");
    reviews.className = "other-due";
    const summary = document.createElement("summary");
    const first = data.other_due[0];
    summary.textContent = `其他路线到期 ${data.other_due.length} 项 · ${first.id} ${first.action}`;
    reviews.append(summary);
    for (const item of data.other_due) {
      const row = document.createElement("button");
      row.className = "study-step";
      row.textContent = `${item.due}　${item.id} · ${item.title}　${item.action}`;
      row.onclick = () => openTask(item);
      reviews.append(row);
    }
    list.before(reviews);
  }
  for (const item of data.rows) {
    const heading = data.headings[item.id];
    if (heading) {
      const title = document.createElement("h2");
      title.textContent = heading;
      list.append(title);
    }
    const button = document.createElement("button");
    button.className = "study-step";
    button.innerHTML = "<strong></strong><span></span><small></small>";
    const now = data.next?.id === item.id;
    if (now) button.dataset.now = "";
    button.children[0].textContent = item.id;
    button.children[1].textContent = displayTitle(item.title);
    if (item.action) {
      const action = document.createElement("span");
      action.className = "due-action";
      action.textContent = item.action;
      button.children[1].append(action);
    }
    button.children[2].textContent = (now ? "下一项 · " : "") + item.status +
      (item.due ? (item.review ? " · 已到期 " : " · 复测 ") + item.due : "");
    button.onclick = () => item.review ? openTask(item) : openUnit(item);
    list.append(button);
  }
  document.querySelector("main").scrollTop = 0;
}

function renderLibrary() {
  const content = document.getElementById("content");
  content.innerHTML = `
    <h1 class="page-title">全部讲义</h1>
    <div class="library">
      <div class="search-bar">
        <input type="search" aria-label="筛选讲义标题" placeholder="输入讲义标题或分组名称">
        <select aria-label="跳转到分组"></select>
      </div>
      <p class="study-note" role="status"></p>
      <div class="library-groups"></div>
    </div>`;
  const input = content.querySelector("input"), jump = content.querySelector("select");
  const groups = content.querySelector(".library-groups"), status = content.querySelector("[role=status]");
  const sections = [["Python 入门", treeData.beginners]];
  for (const course of treeData.source_courses) sections.push(["项目源码课 · " + course.title, course.lessons]);
  sections.push(["工程实战", treeData.workshops.map(row => ({title: row.code + " · " + row.title, path: row.path}))],
    ["起步实验", Object.values(treeData.labs)]);
  for (const [code, series] of Object.entries(treeData.series)) {
    sections.push([code + " · " + treeData.modules[code].title, [...series.lessons, series.project]]);
  }
  sections.push(["学习入口", treeData.entries], ...Object.entries(treeData.domains));
  const total = sections.reduce((sum, [, files]) => sum + files.length, 0);
  function filter() {
    const query = input.value.trim().toLowerCase();
    groups.replaceChildren();
    jump.replaceChildren(new Option("跳转到分组", ""));
    let count = 0;
    for (const [name, files] of sections) {
      const title = displayTitle(name);
      const matched = files.filter(item => [title, name, displayTitle(item.title), item.title].some(
        label => label.toLowerCase().includes(query)));
      if (!matched.length) continue;
      jump.add(new Option(title + " · " + matched.length, groups.childElementCount));
      const group = node("details", "nav-group");
      group.open = !!query || !count;
      const heading = node("summary", "nav-group-title", title);
      heading.append(node("span", "counter", matched.length));
      group.append(heading);
      for (const item of matched) {
        const button = action(displayTitle(item.title), () => loadDoc(item.path), "nav-item");
        button.classList.toggle("active", item.path === currentPath);
        button.dataset.path = item.path;
        group.append(button);
      }
      groups.append(group);
      count += matched.length;
    }
    const summary = (query ? count + " / " : "") + total + " 项 · " + groups.childElementCount + " 组";
    status.textContent = count ? summary : "没有匹配的讲义";
    if (!query && treeData.source_courses.length) status.append("　含项目源码课 " + sourceCourseCount());
  }
  jump.onchange = () => {
    if (!jump.value) return;
    const group = groups.children[jump.value];
    group.open = true;
    group.firstElementChild.focus({preventScroll: true});
    group.scrollIntoView({block: "start"});
    jump.value = "";
  };
  input.oninput = filter;
  filter();
}

function indexHeadings(prose) {
  const ids = new Set(Array.from(prose.querySelectorAll("[id]"), el => el.id));
  for (const heading of prose.querySelectorAll("h1,h2,h3,h4,h5,h6")) {
    if (heading.id) continue;
    const base = heading.textContent.trim().toLowerCase()
      .replace(/[^\p{L}\p{N}\p{M} _-]/gu, "").replace(/ /g, "-");
    if (!base) continue;
    let id = base;
    for (let n = 1; ids.has(id); n++) id = base + "-" + n;
    heading.id = id;
    ids.add(id);
  }
}

// Marked can put the empty anchor inside a paragraph before the disclosure.
function followingBlock(anchor) {
  return (anchor?.closest("p") || anchor)?.nextElementSibling;
}

// Work with actual headings, preserving the short anchors used by study.py.
function recordSolution(docPath, fragment) {
  if (docPath === "answers/study_minutes.md" && (!fragment || fragment === "独立任务与迁移题")) {
    // The earlier fill-in and file exercise links lead to separate solutions.
    window.insights?.seen("W1");
    window.insights?.seen("W1.peak");
  } else if (docPath === "answers/week2.md") {
    window.insights?.seen("W2");
    window.insights?.seen("W2.counts");
  } else if (docPath === "answers/week3.md") {
    window.insights?.seen("W3");
    window.insights?.seen("W3.max");
  } else if (docPath === "answers/week4.md") {
    window.insights?.seen("W4");
    window.insights?.seen("W4.batch");
  } else if (docPath === "answers/G1.md") {
    window.insights?.seen("G1");
    window.insights?.seen("G1.peaks");
  } else if (docPath === "answers/G3.md") {
    window.insights?.seen("G3");
    window.insights?.seen("G3.fast");
  } else if (docPath === "answers/M26.md") {
    window.insights?.seen("M26");
    window.insights?.seen("M26.pd");
  } else if (docPath === "answers/P1-c.md") {
    window.insights?.seen("P1.c");
  } else if (docPath === "answers/P3-native.md") {
    if (!fragment || fragment === "m17") window.insights?.seen("P3.rs");
    if (!fragment || fragment === "m18") window.insights?.seen("P3.cpp");
  }
}

function sectionMenu(prose, docPath, fragment) {
  const main = document.querySelector("main");
  main.onscroll = null;
  const headings = Array.from(prose.querySelectorAll("h2[id]")).filter(h => !h.closest("details"));
  const sections = headings.map(h => {
    const label = h.textContent.trim();
    const previous = h.previousElementSibling;
    const module = label.match(/^M(\d\d)(?:\s|$)/);
    const simple = previous?.querySelector("a[id]");
    const anchor = module ? previous?.querySelector("a[id='m" + module[1] + "']")
                          : /^(k[1-4]|[wgbrp]\d|case\d+)$/.test(simple?.id) ? simple : null;
    const sub = /^M\d\d$/.test(label) ? h.nextElementSibling?.querySelector("strong") : null;
    return {heading: h, id: anchor?.id || h.id, label: sub ? label + " · " + sub.textContent : label};
  });
  for (const anchor of prose.querySelectorAll("a[id]")) {
    if (!/^(day7|day30|k[1-4]|[wgbrp]\d)$/.test(anchor.id)) continue;
    const block = followingBlock(anchor);
    if (block?.tagName !== "DETAILS") continue;
    const heading = block.querySelector("summary");
    if (heading) sections.push({heading, id: anchor.id, label: heading.textContent.trim()});
  }
  if (sections.length < 2) return;
  const bar = document.createElement("nav");
  bar.className = "doc-nav";
  bar.setAttribute("aria-label", "正文导航");
  const select = document.createElement("select");
  select.setAttribute("aria-label", "本页目录");
  select.add(new Option("本页目录 · 开头", ""));
  for (const item of sections) select.add(new Option(item.label, item.id));
  const back = document.createElement("button"), next = document.createElement("button");
  back.textContent = "上一节";
  next.textContent = "下一节";
  const share = action("复制链接", () =>
    localPlaces.lesson(docPath, sections[select.selectedIndex - 1]?.heading));
  share.setAttribute("aria-label", "复制本节链接");
  if (docPath.startsWith("answers/")) bar.append(select, back, next);
  else bar.append(select, back, share, next);
  prose.before(bar);

  function update(index) {
    select.selectedIndex = index;
    back.disabled = index === 0;
    next.disabled = index === sections.length;
  }
  function jump(index) {
    if (index < 0 || index > sections.length) return;
    const item = sections[index - 1];
    const id = item?.id || "";
    if (id !== currentFragment) {
      leavePage();
      history.pushState({doc: docPath, fragment: id, course: history.state?.course}, "", location.pathname);
    }
    currentFragment = id;
    if (item) recordSolution(docPath, id);
    if (item?.heading.tagName === "SUMMARY") item.heading.parentElement.open = true;
    if (item) item.heading.scrollIntoView();
    else main.scrollTop = 0;
    update(index);
    const heading = item?.heading || prose.querySelector("h1") || prose;
    heading.tabIndex = -1;
    heading.focus({preventScroll: true});
  }
  select.onchange = () => jump(select.selectedIndex);
  back.onclick = () => jump(select.selectedIndex - 1);
  next.onclick = () => jump(select.selectedIndex + 1);
  update(sections.findIndex(item => item.id === fragment) + 1);
  let scheduled = false;
  main.onscroll = () => {
    if (scheduled) return;
    scheduled = true;
    requestAnimationFrame(() => {
      scheduled = false;
      if (!bar.isConnected || document.activeElement === select) return;
      const y = main.getBoundingClientRect().top + Math.max(100, bar.offsetHeight + 14);
      let index = 0;
      while (index < sections.length && sections[index].heading.getBoundingClientRect().top <= y) index++;
      if (main.scrollTop > 0 && main.scrollTop + main.clientHeight >= main.scrollHeight - 2) {
        // Several short final sections can fit in one viewport. Preserve an explicit jump.
        const selected = sections[select.selectedIndex - 1];
        index = selected?.heading === document.activeElement && selected.heading.getBoundingClientRect().top >= y - 50
          ? select.selectedIndex : sections.length;
      }
      update(index);
    });
  };
}

function styleModulePage(prose, docPath) {
  if (docPath.startsWith("books/")) {
    prose.classList.add("short-lesson");
    for (const p of prose.querySelectorAll(":scope > p")) {
      if (p.firstElementChild?.textContent === "自己试") p.classList.add("try-it");
    }
  }
  if (docPath === "README.md") prose.classList.add("home-page");
  if (docPath.endsWith("/随堂自测.md")) prose.classList.add("quiz-source");
  if (["阶段学习路线与综合任务", "实战选课指南", "故障复盘"].some(name => docPath.endsWith("/" + name + ".md"))) {
    for (const table of prose.querySelectorAll("table")) {
      const titles = table.tHead?.rows[0]?.cells;
      if (titles?.length !== 3) continue;
      table.classList.add("review-table", "stage-table");
      if (titles[0].textContent === "阶段") table.classList.add("full-route");
      for (const cell of table.querySelectorAll("td:not(:first-child)")) {
        cell.dataset.label = titles[cell.cellIndex]?.textContent || "";
      }
    }
  }
  if (docPath === "answers/drill-retries.md") {
    prose.querySelectorAll("table").forEach(table => table.classList.add("review-table", "retry-table"));
  }
  if (docPath.endsWith("/分步精练.md")) {
    prose.querySelectorAll("table").forEach(table => table.classList.add("review-table", "drill-table"));
  }
  if (docPath.endsWith("/结业演练.md")) {
    prose.querySelectorAll("table").forEach(table => table.classList.add("review-table", "finals-table"));
  }
  if (docPath.endsWith("/模块完成度复核.md")) {
    prose.querySelectorAll("table").forEach(table => table.classList.add("review-table"));
  }
  if (!docPath.endsWith("/30模块核心路线.md")) return;
  for (const p of prose.querySelectorAll("p")) {
    const label = p.firstElementChild?.textContent;
    if (label === "先想一想") p.classList.add("lead-question");
    if (label === "材料待补/待核" || label === "进阶选修") p.classList.add("module-limit");
    if (p.querySelector('a[href="#模块索引"]')) p.classList.add("module-next");
  }
  for (const h of prose.querySelectorAll("h3")) {
    if (h.textContent === "结业任务与通过标准") h.classList.add("module-actions");
  }
}

function addCopyTools(code) {
  const bar = document.createElement("div");
  bar.className = "code-tools";
  const message = document.createElement("span"), button = document.createElement("button");
  message.setAttribute("role", "status");
  button.type = "button";
  button.textContent = "复制代码";
  bar.append(message, button);
  if (window.lessonTutor && code.closest("#prose")) {
    bar.append(action("逐行解释", () => window.lessonTutor.open(code.textContent, "explain", [], {lang: code.className, path: currentPath})));
  }
  code.parentElement.before(bar);
  let reset;
  button.onclick = async () => {
    clearTimeout(reset);
    try {
      await navigator.clipboard.writeText(code.textContent);
      message.textContent = "已复制";
    } catch {
      const range = document.createRange();
      range.selectNodeContents(code);
      const selection = window.getSelection();
      selection.removeAllRanges();
      selection.addRange(range);
      message.textContent = "已选中，请手动复制";
    }
    reset = setTimeout(() => { message.textContent = ""; }, 3000);
  };
}

async function showSample(source, path) {
  const panel = document.getElementById("source-view");
  const status = panel.querySelector('[role="status"]');
  const pre = panel.querySelector("pre");
  const code = pre.querySelector("code");
  panel.querySelector("h2").textContent = path;
  status.textContent = "正在读取示例…";
  panel.querySelector(".code-tools")?.remove();
  code.textContent = "";
  pre.hidden = true;
  const controller = new AbortController();
  panel.onclose = () => controller.abort();
  panel.showModal();
  try {
    const response = await courseRequest("/api/example?" + new URLSearchParams({source, path}), {signal: controller.signal});
    if (!response.ok) throw new Error("sample unavailable");
    const data = await response.json();
    if (!panel.open || controller.signal.aborted) return;
    status.textContent = "只读预览。关闭后回到刚才的段落。";
    code.textContent = data.text;
    pre.hidden = false;
    pre.scrollTo(0, 0);
    addCopyTools(code);
    panel.querySelector(".code-tools button").textContent = "复制全文";
  } catch {
    if (!controller.signal.aborted) status.textContent = window.publishedReader ? "本页未打包此文件，请到公开仓库查看。" : "无法预览，请检查本地 knowledge-base 目录中的文件。";
  }
}


async function loadDoc(pathOrEncoded, isEncoded = false, fragment = "", push = true, view = null) {
  const docPath = isEncoded ? decodeURIComponent(pathOrEncoded) : pathOrEncoded;
  if (docPath === "知识体系补全/实例课/README.md" && !fragment) return switchTab("cases", push);

  if (push && (history.state?.tab || docPath !== currentPath || fragment !== currentFragment)) {
    leavePage();
    const course = treeData && moduleFor(docPath, history.state?.selection || history.state?.course);
    history.pushState({doc: docPath, fragment, course, fromRoad: algorithmRoadmap.isRoute()}, "", location.pathname);
  }
  selectTab("kb");
  currentPath = docPath;
  currentFragment = fragment;
  if (!treeData) return treeStatus();
  const id = requestId;
  if (docPath === "README.md" && !fragment) return renderHome(id);
  setReadingContext(docPath);
  if (history.state?.fromRoad) breadcrumb("阅读讲义", "返回专题路线", () => history.back());
  const res = await courseRequest("/api/doc?path=" + encodeURIComponent(docPath));
  if (id !== requestId) return;
  if (!res.ok) {
    document.getElementById("content").textContent = "无法读取文件：" + docPath;
    return;
  }
  const data = await res.json();
  if (id !== requestId) return;
  const contentEl = document.getElementById("content");
  formulaObserver.disconnect();
  contentEl.innerHTML = '<div class="doc-path"></div><div class="prose" id="prose"></div>';
  contentEl.firstElementChild.textContent = data.path;
  const proseEl = document.getElementById("prose");
  if (docPath === "第零课.md") proseEl.classList.add("setup-guide");
  contentEl.firstElementChild.hidden = true;
  if (window.marked) proseEl.innerHTML = marked.parse(data.markdown); else {proseEl.style.whiteSpace="pre-wrap"; proseEl.textContent=data.markdown;}

  window.lessonTutor?.attach(proseEl, docPath);
  proseEl.querySelectorAll("pre > code").forEach(addCopyTools);
  // Focus the actual question heading on deep links and keep the section menu in sync.
  if (/^(answers\/)?迁移题\/\d\d\.md$/.test(docPath)) {
    for (const anchor of proseEl.querySelectorAll("a[id]")) {
      const heading = followingBlock(anchor);
      if (!/^[qa]\d+$/.test(anchor.id) || heading?.tagName !== "H2") continue;
      heading.id = anchor.id;
      anchor.removeAttribute("id");
    }
    proseEl.classList.add("transfer-set");
  }
  indexHeadings(proseEl);
  recordSolution(docPath, fragment);
  styleModulePage(proseEl, docPath);
  quiz.addShortcuts(proseEl, docPath);
  showReadingOrder(proseEl, docPath);
  drills.enhance(proseEl, docPath);
  if (docPath === workshopIndex) workshopGuide(proseEl);
  else if (docPath.endsWith("/实战术语速查.md")) workshopGlossary(proseEl);
  else sectionMenu(proseEl, docPath, fragment);
  if (/^(知识体系补全|answers)\/工程实战\/[A-Z]\d{2}\.md$/.test(docPath)) {
    workshopExamples(proseEl, docPath);
  } else if (docPath.endsWith("/实战自测入门.md")) {
    workshopExamples(proseEl, docPath, "boxes");
  } else if (docPath.endsWith("/跨设备阅读时长.md")) {
    workshopExamples(proseEl, docPath, "reading");
  }
  if (docPath === "answers/拆分.md") splitSeen();
  enhanceLesson(proseEl, docPath);
  if (view) {
    proseEl.querySelectorAll("details:not(.today details)").forEach((fold, i) => {
      if (typeof view.folds?.[i] === "boolean") fold.open = view.folds[i];
    });
  }
  if (window.renderMathInElement) {
    renderMathInElement(proseEl, {
      delimiters: [
        {left: "$$", right: "$$", display: true},
        {left: "$", right: "$", display: false}
      ],
      throwOnError: false
    });
    watchFormulas(proseEl);
  }

  const sourceDoc = docPath === projectIndex || projectCourse(docPath);
  // Wrap the last row of course links as separate tap targets on small screens.
  const footer = sourceDoc && proseEl.querySelector(":scope > p:last-child");
  if (footer && footer.children.length > 1 && [...footer.childNodes].every(child =>
    child.nodeName === "A" || (child.nodeType === Node.TEXT_NODE && child.textContent.trim() === "·"))) {
    footer.replaceChildren(...footer.children);
    footer.classList.add("project-nav");
  }
  proseEl.querySelectorAll("a").forEach(a => {
    const href = a.getAttribute("href");
    if (sourceDoc && href?.startsWith("https://github.com/")) {
      a.target = "_blank";
      a.rel = "noopener noreferrer";
      a.title ||= "在新标签页查看 GitHub";
    }
    if (!href || a.hasAttribute("download") || href.startsWith("http://") || href.startsWith("https://")) return;
    a.onclick = (e) => {
      e.preventDefault();
      const [path, section = ""] = href.split("#", 2);
      const cleanHref = decodeURIComponent(path);
      const target = cleanHref ? resolveRelative(docPath, cleanHref) : docPath;
      if (target === "知识体系补全/实例课/README.md" && !section) return switchTab("cases");
      if (/^知识体系补全\/实例课\/M\d\d\/README\.md$/.test(target) && !section) return showMap(target.split("/")[2]);
      if (["examples/field_notes.html", "examples/four_weeks.html", "examples/lights.html",
           "examples/attention_lab.html", "examples/p1/replay.html", "examples/step_labs.html"].includes(target)) leavePage();
      if (target === "examples/step_labs.html") {
        location.assign(exercisePage("/step-labs") + (section === "bfs" ? "#bfs" : "#gradient"));
        return;
      }
      if (target === "examples/field_notes.html") {
        location.assign(exercisePage("/field-notes") + (section === "oral" ? "#oral" : "#trial"));
        return;
      }
      if (target === "examples/four_weeks.html") {
        location.assign(exercisePage("/four-weeks") + (/^w[1-4]$/.test(section) ? "#" + section : ""));
        return;
      }
      if (target === "examples/lights.html" || target === "examples/attention_lab.html") {
        location.assign(target === "examples/lights.html" ? exercisePage("/lights") : exercisePage("/attention") + (section === "leak" ? "#leak" : ""));
        return;
      }
      if (target === "examples/p1/replay.html") {
        location.assign(exercisePage("/p1-replay"));
        return;
      }
      if (cleanHref && !cleanHref.endsWith(".md")) {
        showSample(docPath, target);
        return;
      }
      loadDoc(target, false, decodeURIComponent(section));
    };
  });
  document.querySelector("main").scrollTop = 0;
  const target = fragment && Array.from(proseEl.querySelectorAll("[id]")).find(el => el.id === fragment);
  if (view && Number.isFinite(view.top)) {
    document.querySelector("main").scrollTop = view.top;
  } else if (target) {
    for (let parent = target.parentElement; parent; parent = parent.parentElement) {
      if (parent.tagName === "DETAILS") parent.open = true;
    }
    if (/^(day7|day30|k[1-4]|[wgbrp]\d|来源与边界)$/.test(fragment)) {
      const fold = followingBlock(target);
      if (fold?.tagName === "DETAILS") fold.open = true;
    }
    target.scrollIntoView();
  }
  if (push) {
    const entry = target || proseEl.querySelector("h1") || proseEl;
    entry.tabIndex = -1;
    entry.focus({preventScroll: true});
  }
}

function resolveRelative(basePath, rel) {
  const parts = basePath.split("/");
  parts.pop();
  for (const seg of rel.split("/")) {
    if (seg === "." || seg === "") continue;
    if (seg === "..") parts.pop();
    else parts.push(seg);
  }
  return parts.join("/");
}

let noteQuery = "", noteScope = "notes";
function renderSearchView() {
  document.getElementById("content").innerHTML = `
    <h1 class="page-title">搜索</h1>
    <div class="search-bar">
      <select id="scope" aria-label="检索范围"><option value="notes">全库课程</option>
        <option value="projects">项目源码课</option><option value="cases">实例课与项目</option><option value="workshops">工程实战</option><option value="books_short">自学小课</option><option value="topics">主题讲义</option>
        <option value="answers">答案</option></select>
      <input id="q" aria-label="检索词" placeholder="输入关键词，如动态规划或 Python" onkeydown="if(event.key==='Enter' && !event.isComposing)runSearch()">
      <button onclick="runSearch()">检索</button>
    </div>
    <div id="search-results" aria-live="polite"></div>
  `;
  const scope = document.getElementById("scope"), input = document.getElementById("q");
  const saved = history.state?.search;
  if (saved) {
    noteQuery = saved.q;
    noteScope = saved.scope;
  }
  scope.value = noteScope === "books" ? "notes" : noteScope;
  input.value = noteQuery;
  input.oninput = () => { noteQuery = input.value; };
  scope.onchange = () => runSearch();
  document.querySelector("main").scrollTop = 0;
  input.focus();
  if (treeData) enableSearch();
  else treeStatus();
}

function enableSearch() {
  const scope = document.getElementById("scope"), input = document.getElementById("q");
  if (treeData.book_search) {
    scope.add(new Option("本机原书索引", "books"));
    if (noteScope === "books") scope.value = "books";
  }
  if (input.value.trim()) runSearch(history.state?.search?.hit);
  else document.getElementById("search-results").textContent = "可搜主题、模块（M07）或课号（#8）。查参考解请选择「答案」。";
}

async function runSearch(restoreHit) {
  const q = document.getElementById("q").value.trim();
  const id = ++requestId;
  noteQuery = q;
  noteScope = document.getElementById("scope").value;
  history.replaceState({...history.state, search:{q, scope:noteScope}}, "");
  const status = document.getElementById("search-results");
  if (!treeData) return treeStatus();
  status.textContent = q ? "正在检索…" : "请输入关键词。";
  if (!q) return;
  let data;
  try {
    const res = await courseRequest("/api/search?" + new URLSearchParams({scope: noteScope, q}));
    data = await res.json();
    if (!res.ok && !data.offline) throw new Error("检索失败");
  } catch {
    if (id === requestId) status.replaceChildren("检索失败。", action("重试检索", runSearch, "text-link"));
    return;
  }
  const box = document.getElementById("search-results");
  if (!box || id !== requestId) return;
  box.onclick = e => {
    const index = e.target.dataset.note;
    const hit = data.hits[index];
    if (!hit) return;
    const place = data.offline ? JSON.stringify([hit.path, hit.fragment]) : hit.path;
    history.replaceState({...history.state, search:{q, scope:noteScope, hit:place}}, "");
    if (!hit.fragment && hit?.path?.endsWith("/README.md") && hit.path.includes("/实例课/")) {
      const code = hit.path.split("/")[2];
      return treeData.series[code] ? showMap(code) : switchTab("cases");
    }
    if (hit?.path) loadDoc(hit.path, false, hit.fragment || "");
  };
  if (data.offline) {
    if (!data.indexed) {
      box.replaceChildren("这个离线包没有目录索引。", action("打开课程地图", () => knowledgeMap.open("M02"), "text-link"));
      return;
    }
    if (!data.supported) {
      box.replaceChildren("此范围需要本机服务。", action("改查离线课程目录", () => {
        document.getElementById("scope").value = "notes";
        runSearch();
      }, "text-link"));
      return;
    }
    box.replaceChildren(node("p", "study-note", window.publishedReader ?
      "在本设备检索课程，优先显示编号、标题和小节，最多 60 条。" :
      "离线 · 只查课程编号、讲义标题和小节，最多显示 60 条。恢复本机服务后可全文检索。"));
    if (!data.hits.length) box.append(node("p", "", "没有结果，请缩短关键词或改用课程编号。"));
    let previous;
    for (const [i,h] of data.hits.entries()) {
      const line = node("div", "hit");
      const button = node("button", "", "打开");
      button.dataset.note = String(i);
      button.setAttribute("aria-label", "打开 " + h.title);
      const title = node("div", "hit-title", displayTitle(h.title));
      title.append(" ", button);
      line.append(title, node("div", "hit-meta", displayTitle(h.owner || "")));
      box.append(line);
      if (restoreHit === JSON.stringify([h.path, h.fragment])) previous = button;
    }
    if (previous) {
      previous.focus({preventScroll: true});
      previous.scrollIntoView({block:"center"});
    }
    return;
  }
  if (data.unavailable) { box.textContent="本机索引不可用，请选择全库课程。"; return; }
  if (!data.hits.length) {
    box.innerHTML = `<p style="color:var(--muted);">没有结果，可缩短关键词或切换到全库课程。</p>`;
    return;
  }
  box.innerHTML = data.hits.map((h,i) => `
    <div class="hit">
      <div class="hit-title">${displayTitle(h.title)} ${h.path ? '<button data-note="'+i+'">打开</button>' : ''}</div>
      <div class="hit-meta">${displayTitle(h.locator)} · ${displayTitle(h.source)}</div>
      <div class="hit-snippet">${h.snippet}</div>
    </div>
  `).join("");
  if (typeof restoreHit === "string") {
    const index = data.hits.findIndex(hit => hit.path === restoreHit);
    const button = box.querySelector('[data-note="' + index + '"]');
    if (button) {
      button.focus({preventScroll:true});
      button.scrollIntoView({block:"center"});
    }
  }
}

let lessonQuery = "", lessonModule = "";

async function renderCatalogView() {
  const id = ++requestId;
  const content = document.getElementById("content");
  content.textContent = "正在读取小课…";
  const res = await courseRequest("/api/catalog");
  const rows = await res.json();
  if (id !== requestId) return;
  if (rows.error) {
    content.textContent = rows.error;
    return;
  }
  content.innerHTML = `
    <div class="toolbar">
      <h1 class="page-title">自学小课</h1>
      <button class="guide-button">全部课题</button>
    </div>
    <p class="study-note">按课程路线排列。可选模块或输入课号，如 #8。</p>
    <div class="search-bar catalog-filters">
      <input type="search" id="cat-q" aria-label="找小课" placeholder="搜课题、练习、书名或 #课号">
      <select id="cat-module" aria-label="按模块筛选"><option value="">全部模块</option></select>
      <button id="cat-clear">重置</button>
    </div>
    <div class="study-note" role="status" id="cat-count"></div>
    <ul class="lesson-list" id="lessons"></ul>`;
  const order = Object.keys(treeData.modules);
  rows.sort((a, b) => order.indexOf(a.module) - order.indexOf(b.module) || Number(a.id) - Number(b.id));
  const query = document.getElementById("cat-q"), select = document.getElementById("cat-module");
  const count = document.getElementById("cat-count"), list = document.getElementById("lessons");
  document.querySelector(".guide-button").onclick = () => loadDoc(treeData.guide);
  for (const [code, section] of Object.entries(treeData.modules)) {
    select.add(new Option(code + " · " + section.title, code));
  }
  query.value = lessonQuery;
  select.value = lessonModule;
  function filterCatalog() {
    lessonQuery = query.value;
    lessonModule = select.value;
    if (history.state?.tab === "catalog") {
      history.replaceState({...history.state, selection: lessonModule, query: lessonQuery}, "");
    }
    const q = lessonQuery.trim().toLowerCase();
    const fragment = document.createDocumentFragment();
    for (const row of rows) {
      if (lessonModule && row.module !== lessonModule) continue;
      const domain = treeData.modules[row.module].title;
      const search = [row.lesson, row.module, domain, row.question, row.title_plain, ...row.topics.map(t => t.title)];
      if (q.startsWith("#") ? row.id !== q.slice(1) : !q.split(/\s+/).every(term =>
          search.some(s => s.toLowerCase().includes(term)))) continue;
      const item = document.createElement("li");
      item.innerHTML = '<span class="lesson-code"></span><div><button></button><p></p></div>';
      item.firstChild.textContent = "#" + row.id + " · " + row.module;
      const button = item.querySelector("button");
      button.textContent = row.lesson;
      button.dataset.book = row.id;
      button.onclick = () => loadDoc(row.path);
      item.querySelector("p").textContent = row.question;
      fragment.append(item);
    }
    const n = fragment.childElementCount;
    list.replaceChildren(fragment);
    count.textContent = n ? "显示 " + n + " / " + rows.length + " 节" : "没找到小课。可换一个关键词或重置筛选。";
    document.querySelector("main").scrollTop = 0;
  }
  query.oninput = select.onchange = filterCatalog;
  document.getElementById("cat-clear").onclick = () => {
    select.value = query.value = "";
    filterCatalog();
    query.focus();
  };
  filterCatalog();
}

history.scrollRestoration = "manual";
if (!localPlaces.active() && !history.state?.doc && !history.state?.tab) history.replaceState({doc: currentPath, fragment: ""}, "");
window.addEventListener("popstate", restorePage);
init();

// Diagnostic answers never enter the formal attempt log.
function diagnostic(plan) {
  const panel = node("details", "diagnostic");
  panel.append(node("summary", "", "已有基础？为 " + studyTarget + " 选起点"),
    node("p", "", "先写答案，再展开核对。这里只给补练建议，不改成绩。"));
  const questions = [
    ["预测 int('05') + 2 的值", "7，先把数字文字变成整数。", "02", "类型转换"],
    ["跟踪 [0, 3, 0] 的条数与总和", "3 条、总和 3。每个零也计一次。", "05", "循环累加"],
    ["解释 'a,,b' 按逗号切开后第二项的内容", "空字符串，两个逗号间没有字符。", "06", "字符串拆分"],
    ["独立写出可供其他表达式调用的加倍函数", "def twice(x): return x * 2，调用 twice(3) + 1 应为 7。只有打印不合格。", "08", "函数与作用域"]
  ];
  for (const [prompt, key, id, topic] of questions) {
    const field = node("textarea"), fold = node("details"), result = node("p");
    field.setAttribute("aria-label", prompt);
    fold.append(node("summary", "", "核对"), node("p", "", key));
    panel.append(node("p", "", prompt), field, fold);
    for (const choice of ["不会", "跳过", "答错", "独立答对"]) {
      panel.append(action(choice, () => {
        result.replaceChildren();
        if (choice === "独立答对" && !field.value.trim()) {
          result.textContent = "请先写下你的答案。";
        } else if (choice === "独立答对") {
          result.textContent = topic + " · 自评独立正确。可直接挑战 " + (plan.next?.id || studyTarget) + "，仍需正式验收。";
        } else {
          result.append(choice + (choice === "跳过" ? " · 能力未知，可稍后补测。" : " · 此题需要" + topic + "。"),
            action("补练" + topic, () => loadDoc("知识体系补全/启蒙.md", false, "u" + id)));
        }
      }));
    }
    panel.append(result);
  }
  return panel;
}
