"use strict";

// Local line icons keep the navigation available in the offline reader.
const symbols = {
  trace: '<rect x="3" y="4" width="18" height="16" rx="3"/><path d="m10 8 6 4-6 4z"/>',
  bench: '<path d="M4 6h16v14H4zM9 6V3h6v3M4 12h16M10 12v2h4v-2"/>',
  review: '<path d="M4 6v5h5M4 11a8 8 0 1 1 2 7M12 8v5l3 2"/>',
  chart: '<path d="M3 4v16h18M8 15v-4m5 4V5m5 10V8"/>',
  sync: '<path d="M4 8h16l-4-4m4 12H4l4 4"/>',
  device: '<rect x="3" y="3" width="18" height="14" rx="2"/><path d="M8 21h8m-4-4v4M9 10l2 2 4-5"/>',
  logo: '<path fill="currentColor" stroke="none" d="M2 3h4v18H2zM8 3h4v18H8zm6 1 4-1 5 17-4 1z"/>',
  home: '<path d="M3 10 12 3l9 7v9a2 2 0 0 1-2 2h-5v-7h-4v7H5a2 2 0 0 1-2-2z"/>',
  map: '<path d="m3 5 6-2 6 2 6-2v16l-6 2-6-2-6 2zM9 3v16M15 5v16"/>',
  route: '<circle cx="6" cy="18" r="3"/><circle cx="18" cy="6" r="3"/><path d="M9 18h9a3 3 0 0 0 0-6H6a3 3 0 0 1 0-6h9"/>',
  quiz: '<rect x="5" y="4" width="14" height="17" rx="2"/><rect fill="white" x="9" y="2" width="6" height="4" rx="1"/><path d="m9 13 2 2 4-5"/>',
  case: '<rect x="3" y="4" width="18" height="16" rx="3"/><path d="m7 9 3 3-3 3m6 0h4"/>',
  layers: '<path d="m2 7 10-5 10 5-10 5zM2 12l10 5 10-5M2 17l10 5 10-5"/>',
  library: '<path d="M4 4v16M8 4v16M12 6v14M16 4l5 15M3 6h2M7 16h2"/>',
  bookmark: '<path d="M5 5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2v16l-7-5-7 5z"/>',
  search: '<circle cx="10.5" cy="10.5" r="7.5"/><path d="m16 16 5 5"/>',
  close: '<path d="m6 6 12 12M6 18 18 6"/>',
  menu: '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M9 4v16"/>',
  settings: '<path d="M3 7h3m5 0h10M3 17h10m5 0h3"/><circle cx="8.5" cy="7" r="2.5"/><circle cx="15.5" cy="17" r="2.5"/>',
  help: '<circle cx="12" cy="12" r="9"/><path d="M9 9a3 3 0 1 1 4 2.8q-1 .4-1 2M12 17v.1"/>',
  arrow: '<path d="M4 12h16m-7-7 7 7-7 7"/>',
  right: '<path d="m9 6 6 6-6 6"/>',
  prompt: '<path d="m5 6 6 6-6 6M13 18h6"/>',
};

function icon(name) {
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.setAttribute("viewBox", "0 0 24 24");
  svg.setAttribute("aria-hidden", "true");
  svg.innerHTML = symbols[name];
  return svg;
}
function node(tag, className, label) {
  const el = document.createElement(tag);
  if (className) el.className = className;
  if (label) el.textContent = label;
  return el;
}
function action(label, run, cls = "", glyph) {
  const button = node("button", cls, label);
  button.onclick = run;
  if (glyph) button.append(icon(glyph));
  return button;
}
document.querySelectorAll("[data-icon]").forEach(el => el.append(icon(el.dataset.icon)));
if (/Mac/.test(navigator.platform)) document.querySelector(".find kbd").textContent = "⌘ K";
document.addEventListener("keydown", event => {
  if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === "k" && !document.querySelector("dialog[open]")) {
    event.preventDefault();
    switchTab("search");
  }
});

const viewNames = {systems: "系统推演", algorithms: "算法推演", lab: "编程练习", review: "错题与复习", insights: "学习统计", progress: "进度与备份", home: "学习首页", map: "课程地图", study: "我的路线", quiz: "自测",
  cases: "实例课", catalog: "自学小课", library: "全部讲义", search: "搜索", kb: "阅读讲义"};
const pad = n => String(n).padStart(2, "0");

function breadcrumb(label, parent, goBack) {
  const trail = document.getElementById("crumbs");
  trail.replaceChildren();
  if (parent) {
    const back = action(parent, goBack);
    back.setAttribute("aria-label", parent);
    trail.append(back, icon("right"));
  }
  trail.append(node("strong", "", label));
  document.title = label + " · Reading Library";
}
function updateShell(tab) {
  highlightTab(tab);
  breadcrumb(viewNames[tab]);
  const rail = document.querySelector(".rail-body");
  const sidebar = document.getElementById("sidebar");
  sidebar.replaceChildren();
  // Keep the chapter index above general navigation only while reading.
  if (tab === "kb") rail.prepend(sidebar);
  else rail.append(sidebar);
  rail.scrollTop = 0;
  const content = document.getElementById("content");
  content.className = "container";
  document.querySelector("main").scrollTop = 0;
}
function openCatalog(code = "") {
  switchTab("catalog", true, code);
}
function showMap(selection = "") {
  switchTab("map", true, selection);
}
function sectionTitle(title, label, run) {
  const header = node("div", "section-head");
  header.append(node("h2", "", title));
  if (label) header.append(action(label, run, "text-link", "right"));
  return header;
}
function itemLink(title, subtitle, run, cls = "", symbol = "") {
  const button = action("", run, "item-link " + cls);
  const text = node("span", "item-text");
  text.append(node("strong", "", title));
  if (subtitle) text.append(node("small", "", subtitle));
  if (symbol) button.append(node("span", "number", symbol));
  button.append(text, icon("right"));
  return button;
}

const stageGoals = {
  W1: "写出统计器，区分缺失和零", G1: "从一行记录到文件和版本",
  B1: "推导并复算梯度", W2: "用枚举检验算法",
  M01: "跟踪消息与进程", M16: "验证预约服务的故障恢复",
  M26: "选一个方向做项目", M30: "复现、改动并答辩"
};
function stages(plan) {
  const groups = [];
  for (const row of plan.rows) {
    if (plan.headings[row.id]) {
      groups.push({id: row.id, name: plan.headings[row.id].replace(/^S\d+ · /, ""), rows: []});
    }
    groups.at(-1).rows.push(row);
  }
  return groups;
}
function stageMenu(groups, selected) {
  const menu = node("div", "stage-menu");
  groups.forEach((group, i) => {
    const button = itemLink(group.name, stageGoals[group.id], () => showMap("stage-" + group.id),
      "stage-link", pad(i + 1));
    if (group === selected) button.setAttribute("aria-current", "step");
    menu.append(button);
  });
  return menu;
}

async function readPlan() {
  const result = await (await fetch("/api/plan?target=all", {cache: "no-store"})).json();
  if (result.error) throw new Error(result.error);
  const params = new URLSearchParams(learningGoal);
  const focus = learningGoal.target === "all" ? result :
    await (await fetch("/api/plan?" + params, {cache:"no-store"})).json();
  if (focus.error) throw Error(focus.error);
  result.focus = {rows:focus.rows, next:focus.next};
  return result;
}

// Compact index of the Python constructs used by the six introductory lessons.
const introSyntax = ["print()", "str · int", "split()", "for · in", "def · raise", "if · >"];

function openIntroProject() {
  return loadDoc("topics/Python 与数据科学/从输入到可验证的小程序.md", false, "第-3-次-独立验收");
}

async function renderHome(id) {
  const content = document.getElementById("content");
  content.className = "dashboard";
  highlightTab("home");
  breadcrumb(viewNames.home);
  content.innerHTML = `
    <div id="prose" class="today">
      <button class="resume" hidden></button>
      <section class="hero">
        <div class="hero-text">
          <div class="overline"><span class="intro-tag">Python 入门</span>第 1 周 · 共 ${treeData.beginners.length} 讲</div>
          <h1>写个程序，统计学习时长</h1>
          <p>输入每次学习的分钟数，0 分钟也算一条。</p>
          <div class="minute-example">
            <div><code>10, 0, 25</code><span aria-hidden="true">→</span><span>3 条，共 35 分钟，最长 25 分钟</span></div>
            <div><code>10,,25</code><span aria-hidden="true">→</span><span>第 2 条漏填，提示输入错误</span></div>
          </div>
          <div class="hero-actions"></div>
        </div>
        <img src="/workstation.svg" alt="">
      </section>
      <section class="due-list" hidden></section>
      <div class="home-columns">
        <section class="course-panel"></section>
        <section class="path-panel"></section>
      </div>
    </div>`;
  const hero = content.querySelector(".hero");
  const start = action("第 1 讲 · 输出记录", () => loadDoc(treeData.beginners[0].path), "primary", "arrow");
  const practice = action("动手写代码", () => switchTab("lab", true, "summarize"), "home-lab");
  practice.prepend(icon("prompt"));
  const split = action(pilot.active ? "继续拆分自测" : "字符串拆分自测", splitChallenge, "split-direct");
  const actions = hero.querySelector(".hero-actions");
  actions.append(start, split, practice);
  const splitStatus = splitProgress();
  if (splitStatus) actions.after(splitStatus);
  updateResume();

  if (treeData.source_courses.length) {
    hero.after(itemLink("项目源码课", treeData.source_courses.length + " 门 · 读源码、做练习、练面试",
      () => loadDoc(projectIndex), "project-link"));
  }

  const shortcuts = node("div", "alg-entrances");
  const atlas = itemLink("知识地图", "从数据结构与算法出发", () => knowledgeMap.open("M02"), "atlas-entry");
  const studio = itemLink("算法推演", "改输入，逐行看变化", () => algorithmStudio.open("window"), "trace-entry");
  const systems = itemLink("系统推演", "调度、网络与事务", () => window.systemStudio.open("os"), "systems-entry");
  for (const [link, glyph] of [[atlas, "map"], [studio, "trace"], [systems, "layers"]]) {
    const badge = node("span", "number");
    badge.append(icon(glyph));
    link.prepend(badge);
    shortcuts.append(link);
  }
  hero.after(shortcuts);
  practicePath.mountHome(content.querySelector(".home-columns"));
  const course = content.querySelector(".course-panel");
  const lessons = node("div", "intro-list");
  const title = sectionTitle("Python 基础", "统计器验收", openIntroProject);
  course.append(title, action("从零开始 · 十个单元", () => loadDoc(treeData.intro.path), "text-link"),
    action("按目标选课", () => switchTab("study"), "text-link"), lessons);
  treeData.beginners.forEach((entry, i) => {
    const row = itemLink(entry.title, introSyntax[i], () => loadDoc(entry.path), "intro-link", pad(i + 1));
    lessons.append(row);
  });

  const path = content.querySelector(".path-panel");
  path.append(sectionTitle("学习阶段", "查看地图", () => showMap()));
  const footer = node("div", "home-footer");
  footer.append(action("打开错题本", () => switchTab("review"), "text-link", "right"),
    action("薄弱项 · 精练回练", () => drills.review(), "text-link", "right"),
    action("梯度与图搜索", () => loadDoc("知识体系补全/梯度与图搜索.md"), "text-link", "right"),
    action("研读书目索引", () => loadDoc("研读书目索引.md"), "text-link", "right"));
  content.querySelector(".today").append(footer);

  let plan;
  try { plan = await readPlan(); }
  catch {
    if (id === requestId) window.learningGuide?.mount(content.querySelector(".due-list"), null);
    if (id === requestId) path.append(action("暂时无法获取路线，查看文字版", () => loadDoc("课程地图.md"), "text-link"));
    return;
  }
  if (id !== requestId) return;
  const groups = stages(plan), next = plan.focus.next;
  const firstWeek = next?.id === "W1" && !next.review;
  if (!firstWeek) {
    hero.querySelector(".minute-example").remove();
    actions.replaceChildren(start);
    course.append(split);
    if (splitStatus) course.append(splitStatus);
  } else if (savedGoal !== null || learningGoal.target !== "G1" || learningGoal.via) {
    hero.querySelector(".overline").append(" · ", goalLabel());
  }
  if (!next) {
    hero.querySelector(".overline").replaceChildren(goalLabel());
    hero.querySelector("h1").textContent = "当前目标已通过";
    hero.querySelector("p").textContent = "可选新目标，或到期再复测。";
    start.firstChild.textContent = "选择目标";
    start.onclick = () => switchTab("study");
  }
  const timeline = node("div", "timeline");
  timeline.append(stageMenu(groups, groups.find(g => g.rows.some(row => row.id === next?.id))));
  path.append(timeline);
  if (next && !firstWeek) {
    hero.querySelector(".overline").replaceChildren(goalLabel(), " · " + (next.review ? "优先复测" : "当前任务") + " · " + next.id);
    hero.querySelector("h1").textContent = next.title;
    const reason = next.review ? next.action : next.id === learningGoal.target ?
      "先修已满足，开始目标任务。" : "这是目标路线中尚未通过的第一项。";
    const check = treeData.labs[next.id]?.goal || ({
      B2:"从损失函数写出梯度，独立复核一步更新。",
      G1:"按学科汇总记录，末行有错时不输出半份报告。",
      G2:"重现一次误改，恢复文件并复跑测试。"
    })[next.id] || "独立完成验收题，用新输入解释结果和失败边界。";
    hero.querySelector("p").textContent = reason + " " + check;
    start.firstChild.textContent = next.review ? "开始复测" : "继续学习";
    start.onclick = () => next.review ? openTask(next) : openUnit(next);
    actions.append(action("查看我的路线", () => switchTab("study"), "text-link", "right"));
  }
  const due = plan.focus.rows.filter(r => r.review).sort((a, b) => a.due.localeCompare(b.due));
  if (due.length) {
    const box = content.querySelector(".due-list"), details = node("details");
    details.append(node("summary", "", "到期复测 · " + due.length + " 项"));
    for (const row of due) details.append(action(row.due + " · " + row.id + " " + row.action, () => openTask(row)));
    box.append(details);
    box.hidden = false;
  }
  window.learningGuide?.mount(content.querySelector(".due-list"), plan);
}

function openUnit(row) {
  if (treeData.modules[row.id]) showMap(row.id);
  else openTask(row);
}
async function renderMap(selection) {
  if (selection === algorithmRoadmap.course) return algorithmRoadmap.open(document.getElementById("content"));
  const id = requestId, content = document.getElementById("content");
  content.className = "dashboard";
  content.textContent = "正在读取课程…";
  let plan;
  try { plan = await readPlan(); }
  catch {
    if (id === requestId) content.replaceChildren(action("暂时无法读取进度，查看文字版课程地图", () => loadDoc("课程地图.md"), "text-link"));
    return;
  }
  if (id !== requestId) return;
  const groups = stages(plan);
  if (!selection && plan.focus.next) {
    selection = "stage-" + groups.find(g => g.rows.some(row => row.id === plan.focus.next.id)).id;
  }
  const group = groups.find(g => g.id === selection.replace("stage-", "")) ||
    groups.find(g => g.rows.some(row => row.id === selection.replace(/^atlas-/, ""))) || groups[0];
  content.replaceChildren();
  if (treeData.modules[selection]) {
    modulePage(content, plan, group, selection);
    return;
  }
  const title = node("div", "map-header");
  title.append(node("h1", "", "课程地图"), action("按目标规划", () => switchTab("study"), "text-link", "arrow"));
  title.append(action("AI 开发路线", () => loadDoc("AI开发路线.md"), "text-link", "arrow"));
  const focus = plan.focus.next;
  const routeLink = action("", () => focus ? openTask(focus) : switchTab("study"), "text-link");
  routeLink.append(goalLabel(), focus ? " · 下一项 " + focus.id : " · 已通过");
  title.append(action("课程实验", () => loadDoc("课程实验.md"), "text-link", "arrow"));
  title.append(routeLink);
  const layout = node("div", "map-layout");
  const nav = node("div", "surface timeline");
  nav.append(stageMenu(groups, group));
  const article = node("section", "surface units");
  const heading = sectionTitle(group.name);
  heading.append(node("span", "counter", group.rows.length + " 项"));
  article.append(heading);
  article.append(node("p", "description", stageGoals[group.id]));
  for (const [i, row] of group.rows.entries()) {
    const mod = treeData.modules[row.id];
    const label = ({W: "第 " + row.id[1] + " 周", G: "基础任务", B: "数学准备", P: "综合项目", R: "研究训练"})[row.id[0]];
    const series = treeData.series[row.id];
    const desc = series ? "项目 · " + series.project.title : mod ? treeData.labs[row.id].title : label + "　·　" + row.status;
    const link = itemLink(row.title, desc, () => openUnit(row), "unit-link", pad(i + 1));
    link.dataset.code = row.id;
    link.querySelector("svg").before(node("span", "code-label", series ? series.lessons.length + " 讲实例" : mod ? mod.items.length + " 讲" : row.id));
    article.append(link);
  }
  const next = groups[groups.indexOf(group) + 1];
  if (next) article.append(action("下一阶段 · " + next.name, () => showMap("stage-" + next.id), "assignment", "arrow"));
  layout.append(nav, article);
  content.append(title, layout);
  window.knowledgeMap.mount(content, plan);
}

function modulePage(content, plan, group, code) {
  const mod = treeData.modules[code], lab = treeData.labs[code];
  const root = node("div", "module-page");
  breadcrumb(mod.title, group.name, () => showMap("stage-" + group.id));
  const heading = node("section", "module-head");
  heading.append(node("span", "kicker", group.name + "　/　" + code), node("h1", "", mod.title));
  const required = node("div", "requires", "先修");
  for (const dependency of treeData.requires[code].split(/\s+/)) {
    const choices = dependency.split("|");
    for (const [index, choice] of choices.entries()) {
      const row = plan.rows.find(r => r.id === choice);
      if (!row) continue;
      if (index) required.append("或");
      required.append(action(row.title, () => openUnit(row)));
    }
  }
  heading.append(required);
  if (code === "M02") heading.append(action("COMP9024 · 按教学周复习", () => loadDoc("COMP9024.md"), "text-link", "arrow"));
  const labLink = itemLink(lab.title, lab.goal, () => loadDoc(lab.path), "open-lab");
  labLink.querySelector(".item-text").prepend(node("span", "kicker", "起步实验"));
  root.append(heading, labLink);
  if (code === "M02") root.append(algorithmRoadmap.entry());
  algorithmStudio.addTraces(root, code);
  window.systemStudio?.addTraces(root, code);
  if (code === "M29") {
    const quant = treeData.source_courses.find(course => course.path === "知识体系补全/量化研究/README.md");
    if (quant) root.append(itemLink(quant.title, "项目源码课", () => loadDoc(quant.path)));
  }
  if (treeData.series[code]) addSeries(root, code);
  root.append(sectionTitle("进阶讲义", "选修小课", () => openCatalog(code)));
  const list = node("div", "surface lecture-list");
  let goal;
  for (const [i, lesson] of mod.items.entries()) {
    if (goal !== lesson.goal) {
      goal = lesson.goal;
      list.append(node("h3", "", goal));
    }
    const row = node("div", "lecture-pair");
    row.append(itemLink(lesson.title, "", () => loadDoc(lesson.path), "lecture-link", pad(i + 1)));
    if (treeData.series[code]?.advanced) {
      const sample = action("配套实例", () => loadDoc(treeData.series[code].advanced, false, "case" + (i + 1)), "text-link");
      sample.setAttribute("aria-label", "配套实例 · " + lesson.title);
      row.append(sample);
    }
    list.append(row);
  }
  root.append(list);
  root.append(sectionTitle("独立练习与验收"));
  const tasks = node("div", "surface exercises");
  tasks.append(itemLink("分步精练", "跟着算一次，再换条件独立完成。", () => drills.open(code), "", "01"),
    itemLink("三题自测", "逐题作答，定位还没弄懂的地方。", () => quiz.openModule(code), "", "02"),
    itemLink("结业演练", "独立处理新需求，按清单检查结果。", () => loadDoc("知识体系补全/" + code + ".md"), "", "03"));
  root.append(tasks, action("查看补练与复测要求", () => loadDoc(treeData.route, false, code.toLowerCase()), "assignment", "arrow"));
  const related = treeData.workshops.filter(entry => entry.modules.includes(code));
  if (related.length) {
    const workshops = node("div", "surface exercises");
    const recommended = treeData.series[code]?.recommended || [];
    const picks = recommended.map(key => related.find(item => item.code === key)).filter(Boolean);
    for (const entry of picks.length ? picks : related.slice(0, 3)) {
      workshops.append(itemLink(entry.title, entry.focus, () => loadDoc(entry.path), "workshop-link", entry.code));
    }
    const more = async () => {
      await loadDoc(workshopIndex);
      const query = document.querySelector(".workshop-filters input");
      if (query) {
        query.value = code;
        query.dispatchEvent(new Event("input"));
        query.scrollIntoView({block: "center"});
      }
    };
    root.append(sectionTitle("工程实战", "查看相关 " + related.length + " 讲", more), workshops);
  }
  content.append(root);
}

// Some lectures belong to two modules. Keep the route the reader came from.
function moduleFor(path, preferred = history.state?.course) {
  const part = path.match(/^(?:知识体系补全|answers)\/实例课\/(M\d{2})(?:\/|\.md$)/);
  if (part && treeData.series[part[1]]) return part[1];
  const matches = code => treeData.labs[code]?.path === path ||
    treeData.modules[code].items.some(item => item.path === path) ||
    ["知识体系补全/精练/", "知识体系补全/"].some(folder => path === folder + code + ".md");
  if (treeData.modules[preferred] && matches(preferred)) return preferred;
  if (path === treeData.modules.M26.items[0].path) return null; // Also the first week's project
  return Object.keys(treeData.modules).find(matches);
}
const workshopIndex = "知识体系补全/工程实战/README.md";
const projectIndex = "知识体系补全/项目源码课.md";

function projectCourse(path) {
  const chapter = path.replace(/^answers\//, "知识体系补全/");
  return treeData.source_courses.find(course =>
    chapter === course.path || course.lessons.some(lesson => lesson.path === chapter));
}

function setReadingContext(path) {
  const sidebar = document.getElementById("sidebar");
  const lab = path.match(/^(知识体系补全|answers)\/系统推演\/(os|net|db)\.md$/);
  if (lab) {
    highlightTab("systems");
    breadcrumb(lab[1] === "answers" ? "参考答案" : "推演讲义", "回到推演", () => window.systemStudio.open(lab[2]));
    sidebar.append(node("h2", "", "系统推演"));
    for (const [id, title] of Object.entries({os:"时间片轮转", net:"TCP 累计确认", db:"事务与写偏差"})) {
      const link = action(title, () => loadDoc("知识体系补全/系统推演/" + id + ".md"), "rail-lesson");
      if (lab[2] === id) link.setAttribute("aria-current", "page");
      sidebar.append(link);
    }
    return;
  }
  const trace = path.match(/^(知识体系补全|answers)\/算法推演\/(\w+)\.md$/);
  if (trace && algorithmModels.some(m => m.id === trace[2])) {
    const id = trace[2];
    highlightTab("algorithms");
    breadcrumb(trace[1] === "answers" ? "参考答案" : "推演讲义", "回到推演", () => algorithmStudio.open(id));
    sidebar.append(node("h2", "", "算法推演"));
    for (const item of algorithmModels) {
      const link = action(item.title, () => loadDoc("知识体系补全/算法推演/" + item.id + ".md"), "rail-lesson");
      if (item.id === id) link.setAttribute("aria-current", "page");
      sidebar.append(link);
    }
    return;
  }
  const course = projectCourse(path);
  if (path === projectIndex || course) {
    const chapter = path.replace(/^answers\//, "知识体系补全/");
    const lesson = course?.lessons.find(item => item.path === chapter);
    if (lesson) {
      breadcrumb(path === chapter ? lesson.title : "参考答案", "课程目录", () => loadDoc(course.path));
    } else if (course) {
      breadcrumb(course.title, "项目源码课", () => loadDoc(projectIndex));
    } else {
      breadcrumb("项目源码课", "回到首页", () => loadDoc("README.md"));
    }
    sidebar.append(node("h2", "", course ? course.title : "项目源码课"));
    for (const item of course ? course.lessons : treeData.source_courses) {
      const link = action(item.title, () => loadDoc(item.path), "rail-lesson");
      if (item.path === chapter) link.setAttribute("aria-current", "page");
      sidebar.append(link);
    }
    return;
  }
  if (path === workshopIndex) {
    highlightTab("workshops");
    breadcrumb("工程实战");
    return;
  }
  const supplement = path.match(/\/(实战选课指南|故障复盘|实战术语速查|实战自测入门|跨设备阅读时长)\.md$/);
  if (supplement) {
    highlightTab("workshops");
    breadcrumb(supplement[1] + (path.startsWith("answers/") ? " · 参考" : ""), "工程实战", () => loadDoc(workshopIndex));
    return;
  }
  const workshop = path.match(/^(知识体系补全|answers)\/工程实战\/([A-Z]\d{2})\.md$/);
  if (workshop) {
    const entry = treeData.workshops.find(row => row.code === workshop[2]);
    if (entry) {
      highlightTab("workshops");
      breadcrumb(entry.code + (workshop[1] === "answers" ? " · 参考答案" : " · " + entry.group.slice(4)),
        "工程实战", () => loadDoc(workshopIndex));
      sidebar.append(node("h2", "", entry.group));
      for (const row of treeData.workshops.filter(row => row.group === entry.group)) {
        const link = action(row.title, () => loadDoc(row.path), "rail-lesson");
        link.prepend(node("span", "", row.code));
        if (row === entry) link.setAttribute("aria-current", "page");
        sidebar.append(link);
      }
      return;
    }
  }
  const intro = treeData.beginners.findIndex(item => item.path === path);
  const code = moduleFor(path);
  if (code && (path.includes("/实例课/") || treeData.labs[code]?.path === path) && treeData.series[code]) {
    seriesSidebar(sidebar, code, path);
    return;
  }
  const firstWeek = !code && (path === treeData.modules.M26.items[0].path || path === "零基础前四周学习路线.md");
  const items = intro >= 0 || firstWeek ? treeData.beginners :
    code ? [treeData.labs[code], ...treeData.modules[code].items] : [];
  if (items.length) {
    const name = code ? treeData.modules[code].title : firstWeek ? "前四周" : "编程第一步";
    if (code) highlightTab("map");
    breadcrumb(name, code ? "返回课程" : "回到首页", () => code ? showMap(code) : loadDoc("README.md"));
    sidebar.append(node("h2", "", firstWeek ? "回顾编程第一步" : name));
    items.forEach((item, i) => {
      const link = action(item.title, () => loadDoc(item.path), "rail-lesson");
      link.prepend(node("span", "", code && !i ? "试" : pad(code ? i : i + 1)));
      if (item.path === path) link.setAttribute("aria-current", "page");
      sidebar.append(link);
    });
  } else {
    breadcrumb("阅读讲义", "回到首页", () => loadDoc("README.md"));
  }
}

// In GitHub's Markdown viewer the same exercise works with a folded answer.
// Enhance only structured prediction questions, leaving other disclosures intact.
function enhanceLesson(prose, path) {
  const intro = treeData.beginners.findIndex(item => item.path === path);
  const code = moduleFor(path);
  const heading = prose.querySelector("h1");
  if (!heading) return;
  learningAtlas.enhance(prose, path);
  practicePath.mountLesson(heading, path);
  algorithmStudio.mountLesson(heading, path);
  window.systemStudio?.mountLesson(heading, path);
  window.lessonLab?.mount(heading, path);
  if (path === projectIndex) heading.nextElementSibling?.classList.add("project-summary");
  document.title = heading.textContent + " · Reading Library";
  if (path === "课程地图.md") window.knowledgeMap.mount(prose);
  if (["课程实验", "AI开发路线", "跨学科研读"].some(group =>
      path.startsWith("知识体系补全/" + group + "/"))) courseComparison(prose, path);
  if (path.endsWith("/从输入到可验证的小程序.md")) {
    mountWeekDemos(prose);
    const assignment = prose.querySelector("h2[id^=第-3-次]");
    if (assignment) assignment.after(action("在这里写程序并自测", () => switchTab("lab"), "primary", "prompt"));
  }
  if (path === "零基础前四周学习路线.md") {
    for (const [headingId, label, taskName] of [
      ["第-2-周", "在这里写第 2 周程序并自测", "snapshot"],
      ["第-3-周", "在这里写第 3 周程序并自测", "brute_nonempty"],
      ["第-4-周", "在这里写第 4 周程序并自测", "equal_range"],
    ]) {
      const target = prose.querySelector(`h2[id^="${headingId}"]`);
      if (target) target.after(action(label, () => switchTab("lab", true, taskName), "primary", "prompt"));
    }
  }
  const extraLabs = {
    "知识体系补全/G1.md": [["独立任务", "在这里写 G1 表格程序并自测", "parse_minutes"]],
    "知识体系补全/G3.md": [["第-3-次", "在这里写 G3 图论程序并自测", "brute_routes"]],
    "知识体系补全/M26.md": [
      ["2-发布", "在这里写 M26 数据程序并自测", "summarize_activity"],
      ["3-", "用 NumPy / pandas 在沙箱复算", "m26_pandas"]
    ],
    "知识体系补全/P1-c.md": [["m01", "在这里写 C11 解析程序并自测", "p1_c"]],
    "知识体系补全/P3-native.md": [
      ["m17", "在这里写 Rust 栈机并自测", "p3_rust"],
      ["m18", "在这里写 C++17 栈机并自测", "p3_cpp"]
    ]
  };
  if (Object.hasOwn(extraLabs, path)) {
    for (const [headingId, label, taskName] of extraLabs[path]) {
      const target = prose.querySelector(`h2[id="${headingId}"], h2[id^="${headingId}"]`);
      if (target) target.after(action(label, () => switchTab("lab", true, taskName), "primary", "prompt"));
    }
  }
  const exercise = treeData.transfer?.[path];
  if (exercise) {
    const next = action("换一道题，独立试试", () => loadDoc(exercise.path, false, exercise.fragment), "primary continue-lesson", "arrow");
    const footer = prose.querySelector(".reading-footer");
    if (footer) footer.before(next);
    else prose.append(next);
  }
  if (/^迁移题\/\d\d\.md$/.test(path)) {
    for (const answer of prose.querySelectorAll('a[href^="../answers/"][href*="#a"]')) {
      const number = answer.getAttribute("href").split("#a").pop();
      const title = prose.querySelector("#q" + number)?.textContent;
      const area = practiceSpace("迁移题/" + number + ".md", false, title);
      area.querySelector("textarea").placeholder = "先写下你的判断和理由，再点「核对本题」…";
      answer.closest("p").before(area);
    }
  }
  if (code && path.includes("/实例课/")) {
    enhanceCase(prose, path, code);
    return;
  }
  if (intro < 0) {
    if (code && treeData.labs[code]?.path === path) {
      heading.before(action("起步实验　/　" + treeData.modules[code].title, () => showMap(code), "kicker", "right"));
      const footer = prose.lastElementChild;
      if (footer.matches("p") && footer.querySelector("a")) footer.remove();
      const first = treeData.series[code]?.lessons[0] || treeData.modules[code].items[0];
      prose.append(action("进入第一讲 · " + first.title, () => loadDoc(first.path), "primary continue-lesson", "arrow"));
    }
    return;
  }
  heading.before(node("div", "kicker", "编程第一步　/　第 " + (intro + 1) + " 讲，共 " + treeData.beginners.length + " 讲"));
  heading.nextElementSibling.classList.add("lesson-goal");
  const footer = prose.lastElementChild;
  if (footer.matches("p") && footer.querySelector("a")) {
    footer.className = "reading-footer";
    footer.replaceChildren(...[...footer.querySelectorAll("a")].filter(a => !a.textContent.startsWith("下一讲")));
  }
  const next = treeData.beginners[intro + 1];
  prose.append(action(next ? "下一讲 · " + next.title : "进入第一周任务", () => {
    if (next) return loadDoc(next.path);
    loadDoc("零基础前四周学习路线.md", false, "第-1-周独立写出一个小程序");
  }, "primary continue-lesson", "arrow"));

  if (intro === 2) splitLesson(prose);
  if (intro === 0) window.firstLab?.mountPrint?.(prose);
  enhancePrediction(prose, tryData(intro + 1));
}

function enhancePrediction(prose, widget) {
  const prompt = [...prose.querySelectorAll("p")].find(p => p.firstElementChild?.textContent === "动手预测");
  const list = prompt?.nextElementSibling, answer = list?.nextElementSibling;
  const correct = answer?.querySelector("p")?.textContent.match(/^正确答案是 ([ABC])/);
  if (!correct || list.tagName !== "UL" || list.children.length !== 3) return;
  const hints = new Map();
  for (const paragraph of answer.querySelectorAll("p")) {
    const match = paragraph.textContent.match(/^选 ([ABC]) 时想一想　(.+)/);
    if (match) {
      hints.set(match[1], match[2]);
      paragraph.remove();
    }
  }
  const summary = answer.querySelector("summary");
  if (summary?.textContent === "核对预测") {
    answer.addEventListener("toggle", () => {
      summary.textContent = answer.open ? "核对预测 · 收起解释" : "核对预测 · 展开解释";
    });
  }
  if (widget) answer.after(widget);
  const practice = node("section", "prediction");
  const status = node("div", "feedback");
  status.setAttribute("role", "status");
  prompt.before(practice);
  practice.append(prompt);
  for (const option of list.children) {
    const letter = option.textContent[0];
    const choice = action("", () => {
      const ok = letter === correct[1];
      practice.querySelectorAll("button").forEach(button => { button.className = ""; });
      choice.className = ok ? "correct" : "incorrect";
      status.textContent = ok ? "答对了！对照下面的解释，看看你的理由是否相同。" : "再试一次。" + (hints.get(letter) || "按顺序走一遍上面的例子。");
      answer.open = ok;
    });
    option.firstChild.textContent = option.firstChild.textContent.replace(/^[ABC]\.\s*/, "");
    const text = node("span");
    text.append(...option.childNodes);
    choice.append(node("b", "", letter), text);
    practice.append(choice);
  }
  list.remove();
  practice.append(status);
}

// Use the same isolated interpreter for the two stepping stones before the graded functions.
function mountWeekDemos(prose) {
  if (!window.firstLab?.runPrint || typeof Worker === "undefined") return;
  const setup = prose.querySelector("h2[id^=第-1-次] ~ pre code.language-python");
  const loop = prose.querySelector("h2[id^=第-2-次] ~ pre code.language-python");
  const question = document.getElementById("填空与修改");
  function editor(before, id, title, initial, caption) {
    if (!before) return;
    const area = node("section","mini-lab");
    const label = node("label","",title), code = node("textarea");
    label.htmlFor = code.id = id;
    code.rows = id === "week-add" ? 3 : 16;
    code.spellcheck = false;
    code.autocapitalize = "off";
    code.maxLength = 12000;
    code.value = initial;
    code.wrap = "off";
    const output = node("pre");
    output.setAttribute("role","status");
    output.tabIndex = 0;
    let stop;
    function clear() {
      stop?.();
      run.disabled = false;
      output.textContent = "";
    }
    function execute() {
      clear();
      if (code.value.includes("____")) {
        output.textContent = "还有空没有填。请把横线换成你想累加的量。";
        return;
      }
      run.disabled = true;
      stop = firstLab.runPrint(code.value, result => {
        run.disabled = false;
        const line = result.line ? "第 " + result.line + " 行  " : "";
        output.textContent = result.passed ? result.stdout || "没有显示结果。检查文件末尾有没有调用 print。" :
          (result.stdout || "") + line + (result.actual || "") + "  " + result.message;
      });
    }
    const run = action("运行这段代码", execute, "primary","prompt");
    code.oninput = clear;
    code.onkeydown = e => {
      if ((e.ctrlKey || e.metaKey) && e.key === "Enter") { e.preventDefault(); execute(); }
    };
    const indent = action("插入缩进", () => {
      code.setRangeText("    ", code.selectionStart, code.selectionEnd, "end");
      code.focus();
      clear();
    }, "text-link");
    const lines = node("span","mini-lines");
    lines.setAttribute("aria-hidden","true");
    const pane = node("div","mini-pane");
    const number = () => {
      lines.textContent = code.value.split("\n").map((_,i) => i+1).join("\n");
      lines.scrollTop = code.scrollTop;
    };
    code.addEventListener("input", number);
    code.onscroll = () => { lines.scrollTop = code.scrollTop; };
    indent.addEventListener("click", number);
    pane.append(lines, code);
    number();
    area.append(label, node("small","",caption + " 练习只留在当前页。"), pane, run, indent, output);
    before.before(area);
    if (id === "week-loop") {
      const questions = [...prose.querySelectorAll("p")].find(p => p.firstElementChild?.textContent === "四道自测");
      for (const item of [before, questions].filter(Boolean)) {
        item.append(" ", action("回到编辑框", () => {
          code.focus({preventScroll:true});
          area.scrollIntoView({block:"start"});
        }, "text-link", "prompt"));
      }
    }
  }
  const solutions = [...prose.querySelectorAll("details")];
  if (setup) editor(solutions.find(el => el.querySelector("summary")?.textContent.includes("核对第一段程序")),
    "week-add", "直接试一试", setup.textContent.trim(), "先预测两行输出，再把两个 2 都换成 02。");
  if (question && loop) {
    const source = loop.textContent.trim().replace("count += 1", "count += ____").replace("total += minutes","total += ____");
    editor([...prose.querySelectorAll("p")].find(p => p.firstElementChild?.textContent === "修改"), "week-loop", "补全两处横线，再试着修改",
      source + '\n\nprint(summarize_minutes("8,0,0"))', "这里相当于 demo.py。先对照手算，再按下面的要求改成找第一次出现零的位置。");
  }
}

// A data walkthrough, never a Python REPL. Only the displayed inputs change.
// Use the same decimal grammar and whitespace as parse() in lesson five.
function tryData(lesson) {
  const examples = [
    ["换一句想显示的话，看看引号出现在什么地方。", "今天读了 10 页"],
    ["填两个分钟数，用英文逗号分开。试着在开头加一个零。", "010,25"],
    ["在两个逗号中间添一个零，再删掉它。比较切开的结果。", "10,,25"],
    ["用英文逗号分开分钟数。哪一步只增加了条数？", "10, 0, 25"],
    ["试着把全角的 ３ 换成半角的 3。还会报错吗？", "10, ３, 25"],
    ["改动最后一项，比较用 > 和 >= 会留下哪一次。", "8, 12, 5, 12"]
  ];
  const [task, initial] = examples[lesson - 1];
  const form = node("form", "try-data");
  const label = node("label", "", task), input = node("input");
  const output = node("output");
  const run = node("button", "", "查看结果");
  const reset = node("button", "", "还原示例");
  run.type = "submit";
  reset.type = "reset";
  label.htmlFor = input.id = "sample-value";
  input.defaultValue = initial;
  input.maxLength = 80;
  input.autocomplete = "off";
  form.append(node("strong", "", "换个数据试试"), label, input, run, reset, output);
  form.oninput = form.onreset = () => { output.textContent = ""; };
  form.onsubmit = event => {
    event.preventDefault();
    output.textContent = traceData(lesson, input.value);
  };
  return form;
}

function traceData(lesson, raw) {
  const quote = JSON.stringify;
  if (lesson === 1) return "程序　print(" + quote(raw) + ")\n输出　" + raw + (raw ? "" : "（空行）");
  const parts = raw.split(",");
  const fields = parts.map(x => x.replace(/^[\p{White_Space}\x1c-\x1f]+|[\p{White_Space}\x1c-\x1f]+$/gu, ""));
  if (lesson === 3) return parts.map((x, i) =>
    "第 " + (i + 1) + " 项　" + quote(x) + "　→　" + quote(fields[i]) + (fields[i] ? "" : "（空项）")).join("\n");
  if (lesson === 2 && fields.length !== 2) return "请填两个数，两数之间放一个英文逗号。";
  const invalid = fields.findIndex(x => !/^[0-9]{1,9}$/.test(x));
  if (invalid >= 0) {
    const x = fields[invalid];
    const error = !x ? "是空项，和数字 0 不同" : x.length > 9 ? "超过了 9 位" : "含有半角数字以外的字符";
    return "第 " + (invalid + 1) + " 项 " + quote(x) + " " + error + "。请改成 1 到 9 位半角数字后再试。";
  }
  const nums = fields.map(Number);
  if (lesson === 2) return "文字拼接　" + quote(fields.join("")) + "\n整数相加　" + (nums[0] + nums[1]);
  if (lesson === 5) return "全部通过　" + nums.join("、") + "。现在才可以统计这一整行。";
  let total = 0, first = 0, last = 0;
  const lines = nums.map((n, i) => {
    total += n;
    if (n > nums[first]) first = i;
    if (n >= nums[last]) last = i;
    return lesson === 4 ? "第 " + (i + 1) + " 条　加 " + n + " 分钟，共 " + total + " 分钟" :
      "读到 " + n + "　最长 " + nums[first] + " 分钟，首次在第 " + (first + 1) + " 条";
  });
  lines.push(lesson === 4 ? "最后输出　" + nums.length + " " + total :
    "用 > 留下第 " + (first + 1) + " 条，用 >= 留下第 " + (last + 1) + " 条。");
  return lines.join("\n");
}

// Keep pilot work separate from W1 and the terminal's assessment log.
const pilotKey = "reading-library.split.v1";
let pilot = {attempts: [], index: 0};
let savePilot = false, pilotTouched = false, observedPilot = null, pilotNotice = "";

function describePilot() {
  const opt = document.querySelector(".split-exam input");
  if (!opt) return;
  opt.checked = savePilot;
  document.getElementById("split-storage").textContent = pilotNotice || (savePilot ?
    "仅本机保存。终端 W1 是整个统计器的成绩，分开记录。" :
    "仅本页有效，刷新或关闭后丢失。没有本机记录时，学习经历未知。");
}

function pausePilot(message) {
  savePilot = false;
  pilotNotice = message;
  describePilot();
}

// A saved index, its answers and the retest schedule belong together. Never
// mix a changed index from another tab with the text of the current question.
function checkPilotCopy() {
  let raw;
  try { raw = localStorage.getItem(pilotKey); }
  catch {
    pausePilot("无法读取本机记录。本页作答请先复制。");
    return false;
  }
  if (raw === observedPilot) return true;
  observedPilot = raw;
  if (pilotTouched) {
    pausePilot(raw === null ? "其他页面已关闭保存。本页作答仅临时保留。" :
      "其他页面已更新拆分记录。本页暂停保存，请复制需要的作答后刷新。");
    return false;
  }
  try {
    const old = raw === null ? {attempts: [], index: 0} : JSON.parse(raw);
    if (!Array.isArray(old?.attempts) || old.attempts.some(item => !Array.isArray(item?.answer)) ||
        !Number.isSafeInteger(old.index) || old.index < 0 ||
        (old.checked && !old.attempts.at(-1)?.correct) ||
        (old.aids !== undefined && (!Array.isArray(old.aids) || old.aids.some(a => !a)))) {
      throw Error();
    }
    pilot = old;
    savePilot = raw !== null;
    pilotNotice = "";
  } catch {
    pausePilot("本机拆分记录无法读取，已保留原副本。当前只在本页作答。");
  }
  return false;
}
checkPilotCopy();
window.addEventListener("storage", event => {
  if (event.key === pilotKey || event.key === null) checkPilotCopy();
});

function persistPilot(requested) {
  // Only an explicit checkbox change can turn persistence on or delete a copy.
  if (requested === undefined && !savePilot) return;
  const enable = requested ?? savePilot;
  if (!checkPilotCopy()) return;
  if (enable && !savePilot && observedPilot !== null) {
    const previous = observedPilot;
    if (!window.confirm("保存本页会替换已有的拆分草稿、首答和复测日期。继续吗？") ||
        !checkPilotCopy() || previous !== observedPilot) {
      describePilot();
      return;
    }
  }
  try {
    const value = enable ? JSON.stringify(pilot) : null;
    if (enable) localStorage.setItem(pilotKey, value);
    else localStorage.removeItem(pilotKey);
    observedPilot = value;
    savePilot = enable;
    pilotNotice = "";
    describePilot();
  } catch {
    pausePilot(enable ? "保存失败，请先复制首答。当前只保留在此页面。" :
      "未能清除本机副本，请检查浏览器设置。");
  }
}
function splitSeen() {
  checkPilotCopy();
  pilotTouched = true;
  if (pilot.index <= 1) {
    pilot.help = "查看答案";
    pilot.checked = false;
    pilot.message = "已查看参考解，请换题独立完成。";
  }
  persistPilot();
}
function splitProgress() {
  if (pilot.review) return node("small", "split-status", "字符串拆分需要复习");
  if (!pilot.pass) return null;
  const result = pilot.pass >= 3 ? "拆分已掌握" : "拆分暂通过";
  return node("small", "split-status", result + " · 复测 " + pilot.due);
}
function splitLesson(prose) {
  const out = node("pre");
  out.setAttribute("aria-live", "polite");
  const panel = node("div");
  panel.append(action("运行两行", () => {
    out.textContent = ["10,0,25", "10,,25"].map(raw => JSON.stringify(raw.split(","))).join("\n");
  }), out, action("合上示例，独立作答", () => splitChallenge(), "primary"));
  prose.querySelector("pre").after(panel);
}

function splitChallenge() {
  checkPilotCopy();
  pilotTouched = true;
  if (!history.state?.split) history.pushState({tab:"home", split:true}, "");
  selectTab("home");
  const root = document.getElementById("content");
  const box = node("article", "split-exam");
  box.id = "prose";
  root.className = "container";
  root.replaceChildren(box);
  document.querySelector("main").scrollTop = 0;
  breadcrumb("独立验收 · 拆分");
  pilot.active = true;
  const i = pilot.index;
  const historyBox = node("details");
  historyBox.append(node("summary", "", "查看作答依据"));
  function evidence() {
    while (historyBox.children.length > 1) historyBox.lastChild.remove();
    for (const aid of pilot.aids || []) {
      historyBox.append(node("p", "", "题 " + (aid.i + 1) + " · " + aid.kind));
    }
    for (const item of pilot.attempts) {
      historyBox.append(node("p", "", "题 " + (item.i + 1) + " · " +
        (item.correct ? "字段正确" : "表达式或列表需复查") +
        (item.self ? " · 解释自评通过" : "") + (item.help ? " · " + item.help : "")),
        node("pre", "", item.answer.join("\n")));
    }
  }
  const sep = ["|", ":", ";", "/", ","][i % 5];
  const raw = (5 + 2 * i) + sep + "0" + sep;
  const heading = node("h1", "", "独立验收 · 拆分");
  heading.tabIndex = -1;
  const opt = node("input");
  opt.type = "checkbox";
  opt.checked = savePilot;
  const consent = node("label");
  consent.append(opt, " 在此浏览器保存拆分草稿、首答与复测日期（关闭保存会清除此副本）");
  const scope = node("p");
  scope.id = "split-storage";
  scope.setAttribute("role", "status");
  opt.onchange = () => persistPilot(opt.checked);
  const source = node("p");
  let terminal = "正在核对终端记录…";
  function showStatus() {
    const local = pilot.review ? "需复习" : pilot.pass ? "已独立通过，复测 " + pilot.due : "尚无独立通过记录";
    source.textContent = terminal + " 浏览器拆分 · " + local + "。两者考查范围不同，分别保留。";
  }
  fetch("/api/plan?target=W1", {cache:"no-store"}).then(r => r.json()).then(plan => {
    const row = plan.rows?.[0];
    terminal = plan.offline || !row ? "离线或终端不可用，无法核对终端成绩。" :
      "终端 W1 · " + row.status + (row.due ? " · 复测 " + row.due : "");
    showStatus();
  }).catch(() => { terminal = "无法读取终端记录，仍可在本页练习。"; showStatus(); });
  box.append(heading, consent, scope, source, node("p", "", '将 "' + raw + '" 按 ' + sep + ' 分隔。先写表达式，再预测列表，解释最后一格。'));
  describePilot();
  const fields = ["Python 表达式", "预测列表", "末项的原因"].map((title, n) => {
    const label = node("label", "", title);
    const input = node("textarea");
    input.maxLength = 800;
    input.value = pilot.draft?.[n] || "";
    label.append(input);
    box.append(label);
    return input;
  });
  const feedback = node("p");
  feedback.setAttribute("role", "status");
  const retry = action("换题重试", () => {
    pilot.index++;
    pilot.help = pilot.draft = pilot.message = "";
    pilot.checked = false;
    splitChallenge();
  });
  const next = action("下一步 · 循环与累加", () => loadDoc(treeData.beginners[3].path), "primary");
  function report(message) {
    evidence();
    showStatus();
    pilot.message = feedback.textContent = message;
    retry.hidden = !pilot.help && !pilot.pass && !pilot.attempts.some(item => item.i === i);
    next.hidden = !pilot.pass;
    persistPilot();
  }
  function help(kind, text) {
    pilot.help = kind;
    (pilot.aids ||= []).push({i,kind,time:Date.now()});
    pilot.checked = false;
    report(text + "　本题只作练习，请换题独立作答。");
  }
  const expected = JSON.stringify(raw.split(sep));
  const mark = action("我确认解释了末尾分隔符右侧没有字符，并保留这个位置", () => {
    if (!pilot.checked || pilot.help) return;
    const day = new Date();
    const today = day.toLocaleDateString("sv-SE");
    if (!pilot.pass || (today >= pilot.due && pilot.pass < 4)) {
      pilot.review = false;
      pilot.start ||= today;
      pilot.pass = (pilot.pass || 0) + 1;
      const due = new Date(pilot.start + "T12:00:00");
      due.setDate(due.getDate() + [0, 1, 7, 30, 30][pilot.pass]);
      day.setDate(day.getDate() + 1);
      pilot.due = pilot.pass === 4 ? "已完成" : (due > day ? due : day).toLocaleDateString("sv-SE");
    }
    pilot.checked = false;
    mark.hidden = true;
    pilot.attempts.at(-1).self = true;
    report((pilot.pass >= 3 ? "已掌握" : "暂通过") + " · 复测 " + pilot.due + "。到期后换题。");
  });
  const submit = action("核对首答", () => {
    const answer = fields.map(f => f.value.trim());
    if (answer.some(s => !s)) return report("请写完三项，或单独索取线索。");
    const expr = answer[0].match(/^(['"])([^'"]+)\1\s*\.\s*split\s*\(\s*(['"])(.)\3\s*\)$/);
    let prediction;
    try { prediction = JSON.parse(answer[1].replaceAll("'", '"')); } catch {}
    const correct = expr && expr[2] === raw && expr[4] === sep && JSON.stringify(prediction) === expected;
    pilot.attempts.push({i, answer, help: pilot.help || "", correct: !!correct, time: Date.now()});
    if (!correct) {
      if (expr && pilot.pass && pilot.pass < 4 && new Date().toLocaleDateString("sv-SE") >= pilot.due) {
        pilot.pass = 0;
        pilot.start = "";
        pilot.review = true;
      }
      mark.hidden = true;
      return help("反馈", !expr ? "仅检查带引号的原文直接调用 split 的单行表达式。其他写法请在本机 Python 核对。" :
        expr[2] !== raw || expr[4] !== sep ? "对照原文和分隔符。" : "回看「先画格，再运行」。末尾分隔符的右边也有一格。");
    }
    pilot.checked = !pilot.help && !pilot.attempts.slice(0,-1).some(a => a.i === i);
    mark.hidden = !pilot.checked;
    report(pilot.checked ? "程序已核对表达式与列表。解释由你自评，未说明原因请换题。" : "练习正确。请换题再验收。");
  }, "primary");
  mark.hidden = !pilot.checked;
  for (const field of fields) field.addEventListener("input", () => {
    pilot.draft = fields.map(f => f.value);
    if (pilot.checked) { pilot.checked = false; mark.hidden = true; report("首答已改动，请换题。"); }
    else persistPilot();
  });
  box.append(submit, action("第一条线索", () => {
    mark.hidden = true;
    help("提示", "在每个分隔符两侧画格。");
  }), action("查看参考答案", () => {
    mark.hidden = true;
    help("答案", JSON.stringify(raw) + '.split("' + sep + '") → ' + expected + "。末尾分隔符后没有字符。");
  }), feedback, mark, retry, next, historyBox, action("回看先画格，再运行", () => {
    pilot.help = "回补";
    pilot.checked = false;
    persistPilot();
    loadDoc(treeData.beginners[2].path, false, "先画格再运行");
  }), action("返回首页", () => loadDoc("README.md")));
  report(pilot.message || (pilot.help ? "已看过提示或答案，请换题。" : ""));
  heading.focus();
}
