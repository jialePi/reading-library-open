"use strict";

function caseStage(name) {
  const group = node("section", "case-stage");
  group.append(node("h2", "", name.replace(/^S(\d+) · /, "第 $1 阶段　")));
  return group;
}

function addIntroCases(results, intro, keyword) {
  const project = "学习时长统计器";
  const all = ["W1", intro.stage, "Python 入门", "零基础", "从第一行到统计器"]
    .some(label => label.toLowerCase().includes(keyword));
  const units = intro.units.filter(unit => all || (unit.number + " " + unit.title).includes(keyword));
  const showProject = all || ("入门项目 " + project).includes(keyword);
  if (!units.length && !showProject) return;

  const group = caseStage(intro.stage);
  const panel = node("div", "surface case-intro");
  const head = node("div", "case-intro-head");
  head.append(action("Python 入门", () => loadDoc(intro.path), "course-link", "right"));
  if (showProject) head.append(action("入门项目 · " + project, openIntroProject, "text-link", "arrow"));
  panel.append(head);
  if (units.length) {
    const list = node("div", "case-units");
    for (const {number, title} of units) {
      const button = action(title, () => loadDoc(intro.path, false, "u" + number), "case-unit");
      button.prepend(node("span", "", number));
      list.append(button);
    }
    panel.append(list);
  }
  group.append(panel);
  results.append(group);
}

// Use the order already checked by study.full_route. A course is also
// discoverable through the title of a single lesson or the project it builds.
function renderCases() {
  const content = document.getElementById("content");
  content.className = "dashboard case-index";
  const intro = treeData.intro;
  const courses = Object.entries(treeData.series);
  const count = courses.reduce((sum, [, series]) => sum + series.lessons.length, 0);
  const title = node("div", "map-header");
  title.append(node("h1", "", "实例课"), node("span", "counter",
    intro.units.length + " 个入门单元 · " + count + " 讲 · " + courses.length + " 个课程项目"));
  const search = node("input");
  search.type = "search";
  search.placeholder = "找一门课、一个问题或一个项目";
  search.setAttribute("aria-label", "筛选实例课");
  search.value = history.state?.keyword || "";
  const controls = node("div", "case-filters");
  const stage = node("select");
  stage.setAttribute("aria-label", "按学习阶段筛选");
  stage.add(new Option("全部阶段", ""));
  stage.add(new Option(intro.stage, intro.stage));
  for (const name of new Set(courses.map(([, series]) => series.stage))) {
    stage.add(new Option(name, name));
  }
  stage.value = history.state?.caseStage || "";
  controls.append(search, stage);
  const results = node("div", "case-groups");
  const empty = node("p", "empty-result", "没有找到相关的课。试试更短的词，或输入课程编号。");
  empty.setAttribute("role", "status");
  content.replaceChildren(title, node("p", "", "第一次写程序，从「运行与输出」开始。已有基础可以直接做入门项目，或按阶段选课。"),
    controls, results, empty);
  function filter() {
    const keyword = search.value.trim().toLowerCase();
    results.replaceChildren();
    if (!stage.value || stage.value === intro.stage) addIntroCases(results, intro, keyword);
    const grids = new Map();
    for (const [code, series] of courses) {
      if (stage.value && series.stage !== stage.value) continue;
      const name = treeData.modules[code].title;
      const match = series.lessons.find(item => (item.title + " " + item.goal).toLowerCase().includes(keyword));
      if (!match && ![code, name, series.project.title].some(s => s.toLowerCase().includes(keyword))) continue;
      if (!grids.has(series.stage)) {
        const group = caseStage(series.stage);
        const grid = node("div", "case-grid");
        group.append(grid);
        grids.set(series.stage, grid);
        results.append(group);
      }
      const first = match || series.lessons[0];
      const card = node("section", "surface case-card");
      const top = node("div", "case-code");
      top.append(node("span", "", code), node("span", "", series.lessons.length + " 讲"));
      const heading = node("h3");
      heading.append(action(name, () => showMap(code), "course-link", "right"));
      const link = itemLink(first.title, "", () => loadDoc(first.path), "case-direct", pad(series.lessons.indexOf(first) + 1));
      const project = itemLink(series.project.title, "", () => loadDoc(series.project.path), "project-direct", "项目");
      card.dataset.code = code;
      card.append(top, heading, link, project);
      grids.get(series.stage).append(card);
    }
    empty.hidden = results.childElementCount > 0;
  }
  search.oninput = stage.onchange = () => {
    history.replaceState({...history.state, keyword: search.value, caseStage: stage.value}, "");
    filter();
  };
  filter();
}

function addSeries(root, code) {
  const {lessons, project} = treeData.series[code];
  const title = sectionTitle(lessons.length + " 讲实例课", "直接做项目", () => loadDoc(project.path));
  const list = node("div", "surface case-list");
  for (const [i, lesson] of lessons.entries()) {
    list.append(itemLink(lesson.title, lesson.goal, () => loadDoc(lesson.path), "case-link", pad(i + 1)));
  }
  const build = itemLink(project.title, "独立完成，用样例和边界条件检查结果。", () => loadDoc(project.path), "case-project");
  build.querySelector(".item-text").prepend(node("span", "kicker", "独立项目"));
  list.append(build);
  root.append(title, list);
}

function seriesSidebar(sidebar, code, path) {
  const {lessons, project} = treeData.series[code];
  highlightTab("cases");
  breadcrumb(treeData.modules[code].title, "返回课程", () => showMap(code));
  sidebar.append(node("h2", "", lessons.length + " 讲实例课"));
  for (const [i, entry] of [treeData.labs[code], ...lessons, project].entries()) {
    const link = action(entry.title, () => loadDoc(entry.path), "rail-lesson");
    link.prepend(node("span", "", i === 0 ? "试" : entry === project ? "做" : pad(i)));
    if (path === entry.path) link.setAttribute("aria-current", "page");
    sidebar.append(link);
  }
  const advanced = treeData.series[code].advanced;
  if (advanced) sidebar.append(action("进阶实例", () => loadDoc(advanced), "rail-lesson", "right"));
  sidebar.append(action("全部进阶讲义", () => showMap(code), "rail-lesson", "right"));
}

// Every model has a fixed parameter list. Leave the two worked rows available
// as regular Markdown for printing, disabled scripts and GitHub.
function experiment(model) {
  const form = node("form", "experiment");
  const controls = node("div", "case-controls");
  const actions = node("div", "case-actions");
  const output = node("output", "case-result");
  output.setAttribute("aria-live", "polite");
  const fields = model.fields.map(([label, low, high, initial], i) => {
    const field = node("label");
    const input = node("input");
    input.type = "number";
    input.min = low;
    input.max = high;
    input.defaultValue = initial;
    input.required = true;
    input.step = 1;
    input.id = "case-field-" + i;
    input.setAttribute("aria-label", label);
    field.append(node("span", "", label), input, node("small", "", low + " 至 " + high + " 的整数"));
    controls.append(field);
    return input;
  });
  function calculate() {
    if (!form.reportValidity()) return;
    const values = fields.map(input => input.valueAsNumber);
    const base = model.fields.map(field => field[3]);
    const changed = values.some((v, i) => v !== base[i]);
    function showValues(inputs) {
      return node("small", "", inputs.map((n, i) => model.fields[i][0] + " " + n).join("　·　"));
    }
    const baseline = node("div");
    baseline.append(node("strong", "", "原例"), showValues(base), node("p", "", model.run(...base)));
    output.replaceChildren(baseline);
    if (changed) {
      const current = node("div");
      current.append(node("strong", "", "本次结果"), showValues(values), node("p", "", model.run(...values)));
      output.append(current);
    }
  }
  function preset(column) {
    fields.forEach((input, i) => { input.value = model.fields[i][column]; });
    calculate();
  }
  const run = node("button", "", "查看结果");
  run.type = "submit";
  const compare = action("换成对照组", () => preset(4));
  const reset = action("还原示例", () => preset(3));
  reset.type = compare.type = "button";
  actions.append(run, compare, reset);
  form.append(controls, actions, output);
  form.onsubmit = event => {
    event.preventDefault();
    calculate();
  };
  form.oninput = () => output.replaceChildren();
  return form;
}

// Notes are kept only for the current tab's lifetime. Browser Back can take
// readers back from a solution without discarding the work they typed.
const caseDrafts = new Map();
function practiceSpace(path, project, questionTitle) {
  const area = node("section", "practice-space");
  const label = node("label", "", project ? "我的交付记录" : "写下你的推理");
  const input = node("textarea");
  label.htmlFor = input.id = "my-solution-" + path.split("/").pop();
  input.rows = project ? 6 : 3;
  input.placeholder = project ? "记录样例、预期结果、测试输出与解释…" : "先独立作答，再展开下方解析…";
  input.value = caseDrafts.get(path) || "";
  const footer = node("div");
  const download = action("下载作答", () => {
    const heading = questionTitle || document.querySelector("#prose h1").textContent;
    const url = URL.createObjectURL(new Blob([heading + "\n\n" + input.value + "\n"], {type:"text/plain;charset=utf-8"}));
    const link = document.createElement("a");
    link.href = url;
    link.download = path.split("/").slice(-2).join("-").replace(/\.md$/, "-作答.txt");
    link.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  });
  download.disabled = !input.value.trim();
  input.oninput = () => {
    caseDrafts.set(path, input.value);
    download.disabled = !input.value.trim();
  };
  footer.append(node("small", "", "只在当前页面暂存，刷新后清空。"), download);
  area.append(label, input, footer);
  return area;
}

// Let a learner try a forbidden move. A failed prerequisite leaves the prefix intact.
function festivalCards() {
  const panel = node("section", "experiment festival");
  panel.setAttribute("aria-label", "试排三张卡");
  const tasks = ["录音", "剪辑", "海报"];
  const done = [], found = new Set();
  const controls = node("div", "case-actions");
  const status = node("p");
  const path = node("strong");
  const history = node("ul");
  status.setAttribute("role", "status");
  const cards = tasks.map(task => action(task, () => {
    if (task === "剪辑" && !done.includes("录音")) {
      status.textContent = "还不能剪辑。先想想，需要哪一份录音？这一步没有记入顺序。";
      return;
    }
    done.push(task);
    draw();
  }));
  const undo = action("退一步", () => { done.pop(); draw(); });
  const clear = action("重新排", () => { done.length = 0; draw(); });
  controls.append(...cards, undo, clear);
  panel.append(path, controls, status, history);
  function draw() {
    const sequence = done.join(" → ");
    path.textContent = sequence || "任选一张卡开头";
    cards.forEach((card, i) => { card.disabled = done.includes(tasks[i]); });
    undo.disabled = clear.disabled = !done.length;
    if (done.length < tasks.length) {
      status.textContent = "第 " + (done.length + 1) + " 步，哪些前置任务都做完了？";
      return;
    }
    const repeated = found.has(sequence);
    if (!repeated) {
      found.add(sequence);
      history.append(node("li", "", sequence));
    }
    status.textContent = (repeated ? "已经排过这一种。" : "这条顺序可行。") +
      (found.size === 3 ? "三种都找到了！按第一张卡分组，哪一组有两种排法？" :
       "已找到 " + found.size + " 种。试试退一步或重新排，找出其他顺序。");
  }
  draw();
  return panel;
}

function enhanceCase(prose, path, code) {
  const {lessons, project, solution} = treeData.series[code];
  const index = lessons.findIndex(entry => entry.path === path);
  const heading = prose.querySelector("h1");
  function kicker(text) {
    heading.before(action(code + "　/　" + text, () => showMap(code), "kicker", "right"));
  }
  if (path === treeData.series[code].advanced) {
    kicker("进阶实例");
    for (const [n, fold] of prose.querySelectorAll("details").entries()) {
      fold.before(practiceSpace(path + "-" + (n + 1), false));
    }
    return;
  }
  if (path === project.path) {
    kicker("独立项目");
    heading.nextElementSibling.remove();
    if (code === "M05") prose.querySelector("details")?.before(festivalCards());
    const checklist = prose.querySelector("h2#交付前自查");
    if (checklist) {
      checklist.before(practiceSpace(path, true));
      const list = checklist.nextElementSibling;
      list.classList.add("handoff");
      for (const li of list.querySelectorAll("li")) {
        const box = li.querySelector("input");
        if (!box) continue;
        const label = node("label");
        label.append(...li.childNodes);
        li.append(label);
        box.disabled = false;
      }
    }
    prose.lastElementChild.classList.add("reading-footer");
    return;
  }
  if (path === solution) {
    kicker("项目参考实现");
    const examples = prose.querySelectorAll("pre > code:not(.language-text)");
    for (const snippet of examples) {
      const ext = {python:"py", c:"c", rust:"rs", cpp:"cpp", bash:"sh", sql:"sql"}[snippet.className.replace("language-", "")];
      const bar = snippet.parentElement.previousElementSibling;
      if (!ext || !bar?.classList.contains("code-tools")) continue;
      const link = node("a", "source-download", "下载源码");
      link.href = "data:text/plain;charset=utf-8," + encodeURIComponent(snippet.textContent);
      link.download = code + (examples.length > 1 ? "-" + ([...examples].indexOf(snippet) + 1) : "") + "." + ext;
      bar.append(link);
    }
    prose.append(action("回到项目要求", () => loadDoc(project.path), "primary continue-lesson", "arrow"));
    return;
  }
  if (index < 0) return;
  kicker("实例课　第 " + (index + 1) + " 讲，共 " + lessons.length + " 讲");
  const goal = heading.nextElementSibling;
  goal.classList.add("lesson-goal");
  goal.nextElementSibling.remove();
  enhancePrediction(prose);
  // Explanatory paragraphs may precede the input table. Stay in this section.
  let paper = prose.querySelector("h2#换数据试试")?.nextElementSibling;
  while (paper?.matches("p")) paper = paper.nextElementSibling;
  if (paper?.matches("table") && typeof caseModels !== "undefined" && caseModels[code]?.[index]) {
    paper.classList.add("on-paper");
    paper.nextElementSibling.classList.add("on-paper");
    const form = experiment(caseModels[code][index]);
    paper.before(form);
    if (code === "M02" && index === 4) {
      const compare = action("对照推演 · 最少路段与最快时间", () => {
        if (form.reportValidity()) {
          compareRoads([...form.querySelectorAll("input")].map(field => field.valueAsNumber));
        }
      });
      compare.type = "button";
      form.querySelector(".case-actions").append(compare);
    }
  }
  const independent = [...prose.querySelectorAll("details")].find(d => d.querySelector("summary")?.textContent === "核对独立练习");
  independent?.before(practiceSpace(path, false));
  const footer = prose.lastElementChild;
  footer.remove();
  const nav = node("nav", "series-nav");
  nav.setAttribute("aria-label", "实例课顺序");
  const previous = lessons[index-1] || treeData.labs[code];
  const next = lessons[index+1] || project;
  nav.append(action(index ? "上一讲" : "起步实验", () => loadDoc(previous.path), "text-link"),
    action((next === project ? "做项目 · " : "下一讲 · ") + next.title, () => loadDoc(next.path), "primary continue-lesson", "arrow"));
  prose.append(nav);
}
