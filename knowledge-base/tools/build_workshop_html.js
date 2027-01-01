"use strict";

// The exporter supplies a verified Marked bundle and public, already remapped pages.
const fs = require("node:fs");
const {marked} = require(process.argv[2]);
const katex = require(process.argv[3]);
const {pages, entries} = JSON.parse(fs.readFileSync(0, "utf8"));
const out = {};
const title = s => s.replaceAll("&", "&amp;").replaceAll("<", "&lt;")
  .replaceAll(">", "&gt;").replaceAll('"', "&quot;");
const filename = path => path === "README.md" ? "index.html" : path.replace(/\.md$/, ".html");
const links = new Map(entries.map((entry, i) => ["lessons/" + entry.code + ".md", i]));

function catalog() {
  const rows = ["# 工程实战", "", "先选一讲，写下判断再展开推演。用 Python 3.11 或更新版本运行程序。" +
    "独立练习的起始文件在 practice 目录，核对用的输出在 expected 目录。「见主库」指未随包附带的材料。", ""];
  const guides = ["[第一次运行自测](start.md)"];
  if (pages["choose.md"]) guides.push("[十五道自查题](choose.md)", "[六次故障复盘](incidents.md)", "[中英术语速查](terms.md)");
  if (pages["reading.md"]) guides.push("[综合练习 · 跨设备阅读时长](reading.md)");
  rows.push(guides.join(" · "), "");
  if (pages["answers/start.md"]) {
    rows.push("写完后可以在答案页核对思路。想让参考实现也跑一遍题目的自测，在解压目录运行 " +
      "`python3 answers/" + entries[0].code + "-checked.py`，把课号换成你选的那一讲。", "");
  }
  let group;
  for (const item of entries) {
    if (group !== item.group) {
      group = item.group;
      rows.push("", "## " + group, "", item.description, "", "|实战|练习重点|关联课程|", "|---|---|---|");
    }
    rows.push(`|[${item.code} ${item.title}](lessons/${item.code}.md)|${item.focus}|${item.modules.join("、")}|`);
  }
  return rows.join("\n");
}

// Render to native MathML so the archive needs no font requests or math scripts.
marked.use({extensions: [{
  name: "formula",
  level: "inline",
  start(src) { return src.indexOf("$"); },
  tokenizer(src) {
    const match = /^(\$\$)([^$]+)\$\$|^(\$)([^$\n]+)\$/.exec(src);
    if (match) return {type: "formula", raw: match[0], tex: match[2] || match[4], display: !!match[1]};
  },
  renderer({tex, display}) {
    return katex.renderToString(tex, {displayMode: display, output: "mathml", trust: false, strict: false});
  },
}], renderer: {
  link(token) {
    if (/^https?:\/\//i.test(token.href)) return false;
    if (!/^(?:\.\.\/)?[A-Za-z0-9_/.-]*\.md(?:#.*)?$|^#/.test(token.href)) {
      throw new Error("无法转换练习包链接 " + token.href);
    }
    token.href = token.href.replace(/README\.md(?=#|$)/, "index.html").replace(/\.md(?=#|$)/, ".html");
    return false;
  },
  heading({depth, text, tokens}) {
    return `<h${depth} id="${title(text)}">${this.parser.parseInline(tokens)}</h${depth}>\n`;
  },
}});

pages["README.md"] = catalog();
for (const [name, markdown] of Object.entries(pages)) {
  const position = links.get(name);
  const base = name.includes("/") ? "../" : "";
  const assets = base + "assets/";
  const navigation = [`<a href="${base}index.html">工程实战 · 目录</a>`];
  if (position !== undefined) {
    const entry = entries[position];
    navigation.push(`<span>${entry.code}</span>`);
    if (position > 0) navigation.push(`<a href="${entries[position - 1].code}.html">上一讲</a>`);
    if (position + 1 < entries.length) navigation.push(`<a href="${entries[position + 1].code}.html">下一讲</a>`);
  }
  const heading = title(markdown.split("\n", 1)[0].replace(/^# /, ""));
  out[filename(name)] = `<!doctype html>
<html lang="zh-CN" class="day"><head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'self' file:; script-src 'self' file:; base-uri 'none'; form-action 'none'">
<title>${heading} · Reading Library</title>
<link rel="stylesheet" href="${assets}workshop-pack.css">
<link rel="stylesheet" href="${assets}workshops.css">
<script defer src="${assets}workshop-models.js"></script>
<script defer src="${assets}workshops.js"></script>
<script defer src="${assets}workshop-pack.js"></script>
</head><body data-page="${name}">
<nav>${navigation.join("")}</nav>
<main id="prose">${marked.parse(markdown)}</main>
</body></html>\n`;
}
process.stdout.write(JSON.stringify(out));
