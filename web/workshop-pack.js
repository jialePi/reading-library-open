"use strict";

// File-based edition. The text, links, code and step tables also work without JavaScript.
function node(tag, cls, label) {
  const el = document.createElement(tag);
  if (cls) el.className = cls;
  if (label != null) el.textContent = label;
  return el;
}
function action(label, run) {
  const button = node("button", "", label);
  button.onclick = run;
  return button;
}

const path = document.body.dataset.page;
const prose = document.getElementById("prose");
if (matchMedia("(prefers-color-scheme: dark)").matches) {
  document.documentElement.classList.remove("day");
}
if (path === "README.md") {
  workshopGuide(prose, {});
} else if (path === "terms.md") {
  workshopGlossary(prose);
} else if (/^(lessons|answers)\/[A-Z]\d{2}\.md$/.test(path) || /^(answers\/)?(start|reading)\.md$/.test(path)) {
  for (const block of prose.querySelectorAll("pre")) block.before(node("div", "code-tools"));
  const exercise = path.endsWith("start.md") ? "boxes" : path.endsWith("reading.md") ? "reading" : "";
  workshopExamples(prose, path, exercise);
}
for (const table of prose.querySelectorAll("table:not(.workshop-table)")) {
  if (table.closest(".trace, .model-grid")) continue;
  const container = node("div", "scroll-table");
  table.before(container);
  container.append(table);
}
