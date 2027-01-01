"use strict";

// The glossary remains a normal sequence of Markdown paragraphs without scripts.
function workshopGlossary(prose) {
  const groups = [...prose.querySelectorAll(":scope > h2")].map(heading => {
    const entries = [];
    for (let item = heading.nextElementSibling; item?.matches("p"); item = item.nextElementSibling) {
      entries.push({item, text: (heading.textContent + " " + item.textContent).toLowerCase()});
      item.classList.add("term-entry");
    }
    return {heading, entries};
  });
  if (!groups.length) return;
  const box = node("div", "case-filters workshop-filters");
  const input = node("input");
  input.type = "search";
  input.placeholder = "查中英文术语或课号，例如浅拷贝、FIFO、Z07";
  input.setAttribute("aria-label", "筛选中英术语");
  input.value = history.state?.termQuery || "";
  const count = node("p", "study-note");
  count.setAttribute("role", "status");
  function filter() {
    const words = input.value.toLowerCase().trim().split(/\s+/);
    let total = 0;
    for (const {heading, entries} of groups) {
      let shown = 0;
      for (const {item, text} of entries) {
        item.hidden = !words.every(word => text.includes(word));
        if (!item.hidden) shown++;
      }
      heading.hidden = !shown;
      total += shown;
    }
    count.textContent = total ? "共 " + total + " 条" : "没找到对应术语，试试简写、中文或课号。";
    history.replaceState({...history.state, termQuery: input.value}, "");
  }
  input.oninput = filter;
  box.append(input);
  groups[0].heading.before(box, count);
  filter();
}

// Keep the same catalog readable on GitHub and searchable without a network request.
function workshopGuide(prose, modulesByCode = treeData.modules) {
  const headings = [...prose.querySelectorAll(":scope > h2")].filter(heading =>
    heading.nextElementSibling?.nextElementSibling?.matches("table"));
  if (!headings.length) return;
  const guide = node("details", "workshop-intro");
  guide.append(node("summary", "", "选题建议与练习方法"));
  const title = prose.querySelector("h1");
  while (title.nextElementSibling?.matches("p")) guide.append(title.nextElementSibling);
  title.after(guide);
  const controls = node("div", "case-filters workshop-filters");
  const query = node("input");
  query.type = "search";
  query.placeholder = "编号、课程或关键词，如 D01、事务";
  query.setAttribute("aria-label", "筛选工程实战");
  query.value = history.state?.workshopQuery || "";
  const section = node("select");
  section.setAttribute("aria-label", "按实战主题筛选");
  section.add(new Option("全部主题", ""));
  const count = node("p", "study-note");
  count.setAttribute("role", "status");
  const groups = headings.map(heading => {
    const name = displayTitle(heading.textContent);
    heading.textContent = name;
    section.add(new Option(name, name));
    const description = heading.nextElementSibling;
    const table = description.nextElementSibling;
    table.classList.add("review-table", "stage-table", "workshop-table");
    const rows = Array.from(table.tBodies[0].rows, row => {
      const code = row.cells[0].textContent.split(" ")[0];
      if (Object.hasOwn(workshopModels, code)) {
        row.cells[1].append(node("span", "model-flag", "可调实验"));
      }
      const modules = row.cells[2].textContent.split("、");
      const courses = modules.map(code => modulesByCode[code]?.title || "");
      for (const cell of [...row.cells].slice(1)) {
        cell.dataset.label = table.tHead.rows[0].cells[cell.cellIndex].textContent;
      }
      const text = [name, row.textContent, ...courses].join(" ").toLowerCase();
      return {row, text};
    });
    return {name, heading, description, table, rows};
  });
  section.value = history.state?.workshopGroup || "";
  function filter() {
    const term = query.value.trim().toLowerCase();
    let total = 0;
    for (const group of groups) {
      const selected = !section.value || group.name === section.value;
      let shown = 0;
      for (const {row, text} of group.rows) {
        row.hidden = !selected || !text.includes(term);
        if (!row.hidden) shown++;
      }
      group.heading.hidden = group.description.hidden = group.table.hidden = !shown;
      total += shown;
    }
    count.textContent = total ? "共 " + total + " 项实战" : "未找到匹配的实战，试试更短的关键词或其他主题。";
    history.replaceState({...history.state, workshopQuery: query.value, workshopGroup: section.value}, "");
  }
  controls.append(query, section);
  headings[0].before(controls, count);
  query.oninput = section.onchange = filter;
  filter();
}

// The complete trace stays in the document for GitHub, printing and the table view.
function stepThroughTrace(fold) {
  const table = fold.querySelector("table");
  if (!table?.tBodies[0]) return;
  const rows = Array.from(table.tBodies[0].rows);
  if (!rows.length || rows.some(row => row.cells.length !== 4)) return;
  fold.classList.add("trace");
  const player = node("div", "trace-player");
  const card = node("div", "trace-step");
  card.setAttribute("aria-live", "polite");
  card.setAttribute("aria-atomic", "true");
  const progress = node("span");
  const track = node("div", "trace-progress");
  const meter = node("progress");
  meter.setAttribute("aria-label", "当前步骤");
  meter.max = rows.length;
  track.append(progress, meter);
  let index = 0, revealed = false;
  function draw() {
    progress.textContent = "第 " + (index + 1) + " 步，共 " + rows.length + " 步";
    meter.value = index + 1;
    previous.disabled = index === 0;
    advance.textContent = !revealed ? "核对这一步" : index === rows.length - 1 ? "再推一次" : "下一步";
    card.replaceChildren();
    for (const [i, cell] of Array.from(rows[index].cells).entries()) {
      if (i >= 2 && !revealed) break;
      const line = node("p");
      for (const part of cell.childNodes) line.append(part.cloneNode(true));
      card.append(line);
    }
  }
  const previous = action("上一步", () => { index--; revealed = true; draw(); });
  const advance = action("核对这一步", () => {
    if (revealed) index = (index + 1) % rows.length;
    revealed = !revealed;
    draw();
  });
  const showAll = action("查看全表", () => {
    const all = fold.classList.toggle("trace-all");
    showAll.textContent = all ? "返回分步" : "查看全表";
  });
  const actions = node("div", "case-actions");
  actions.append(previous, advance);
  player.append(track, card, actions);
  showAll.classList.add("trace-toggle");
  table.before(showAll, player);
  draw();
}

function workshopExamples(prose, path, exercise = "") {
  const lesson = exercise || path.split("/").pop().replace(/\.md$/, "");
  const solution = path.startsWith("answers/");
  for (const [index, code] of [...prose.querySelectorAll("pre > code.language-python")].entries()) {
    const block = code.parentElement;
    const bar = block.previousElementSibling;
    const starter = exercise ? !solution :
      block.closest("details")?.querySelector("summary")?.textContent === "练习文件 · " + lesson + ".py";
    const filename = starter ? lesson + ".py" : lesson + (solution ? "-answer" : "-demo") + "-" + (index + 1) + ".py";
    const save = action(starter ? "下载自测文件" : "下载程序", () => {
      const url = URL.createObjectURL(new Blob([code.textContent], {type: "text/plain;charset=utf-8"}));
      const link = node("a");
      link.href = url;
      link.download = filename;
      link.click();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
    });
    save.title = filename;
    bar.append(save);
    // Keep expected output out of sight until the learner has made a prediction.
    const tools = block.nextElementSibling;
    const output = tools?.nextElementSibling;
    if (tools?.matches(".code-tools") && output?.matches("pre:has(> code.language-text)")) {
      const fold = node("details", "expected-output");
      block.after(fold);
      fold.append(node("summary", "", "核对预期输出"), tools, output);
    }
  }
  if (solution || exercise) return;
  for (const summary of prose.querySelectorAll("details > summary")) {
    if (summary.textContent.startsWith("分步推演")) stepThroughTrace(summary.parentElement);
  }
  if (Object.hasOwn(workshopModels, lesson)) {
    const trace = prose.querySelector(".trace");
    if (trace) trace.before(workshopExperiment(lesson));
  }
  const answer = prose.querySelector('a[href^="../../answers/"][href$="/' + lesson + '.md"]');
  const paragraph = answer?.closest("p");
  if (paragraph) paragraph.before(practiceSpace(path, true));
}

// One model, one small table, with a textual result even when colors are unavailable.
const experimentInputs = new Map();
function workshopExperiment(code) {
  const model = workshopModels[code];
  const panel = node("details", "workshop-experiment");
  const controls = node("div", "model-inputs");
  const inputs = [], values = [];
  const previous = experimentInputs.get(code);
  for (const [index, [name, min, max, initial]] of model.fields.entries()) {
    const label = node("label");
    const value = node("strong");
    const slider = node("input");
    slider.type = "range";
    slider.setAttribute("aria-label", name);
    slider.min = min;
    slider.max = max;
    slider.step = 1;
    slider.value = previous?.[index] ?? initial;
    slider.oninput = draw;
    label.append(node("span", "", name), value, slider);
    inputs.push(slider);
    values.push(value);
    controls.append(label);
  }
  const visual = node("div", "model-grid");
  const caption = node("div", "model-result");
  caption.setAttribute("role", "status");
  caption.setAttribute("aria-atomic", "true");
  function grid(heads, rows, layout = "") {
    const table = node("table", layout);
    table.setAttribute("aria-label", model.title);
    const labels = table.createTHead().insertRow();
    labels.append(node("td"));
    for (const name of heads) {
      const th = node("th", "", String(name));
      th.scope = "col";
      labels.append(th);
    }
    const body = table.createTBody();
    for (const [label, row] of rows) {
      const tr = body.insertRow();
      const th = node("th", "", String(label));
      th.scope = "row";
      tr.append(th);
      for (const cell of row) {
        const [value, shade] = Array.isArray(cell) ? cell : [cell, ""];
        const data = tr.insertCell();
        data.className = shade;
        data.textContent = value;
      }
    }
    return table;
  }
  function draw() {
    const args = inputs.map(input => input.valueAsNumber);
    args.forEach((n, i) => { values[i].textContent = n; });
    experimentInputs.set(code, args);
    const {heads, rows, result, why} = model.run(...args);
    // On narrow screens, read long sequences top to bottom. Keep spatial
    // coordinates and bit fields in their original orientation.
    if (heads.length >= 6 && heads.length > rows.length && code !== "U04") {
      const labels = rows.map(([label]) => label);
      const steps = heads.map((heading, i) => [heading, rows.map(([, row]) => row[i])]);
      visual.replaceChildren(grid(heads, rows, "by-column"), grid(labels, steps, "by-row"));
    } else {
      visual.replaceChildren(grid(heads, rows));
    }
    caption.replaceChildren(node("strong", "", result), node("p", "", why));
  }
  function preset(index) {
    inputs.forEach((input, i) => { input.value = model.fields[i][index]; });
    draw();
  }
  const actions = node("div", "model-presets");
  actions.append(action("代入对照值", () => preset(4)), action("恢复原值", () => preset(3)));
  panel.append(node("summary", "", "改参数做实验 · " + model.title),
    node("p", "", model.context), node("p", "model-prompt", model.task),
    controls, actions, visual, caption);
  draw();
  return panel;
}
