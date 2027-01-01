"use strict";

// A practice round is kept in memory so the reader can visit a lesson and return.
// Saving is opt-in. Only the IDs to retry are ever stored, separately from study.py.
const quiz = (() => {
  const storageKey = "reading-library/retry/v1";
  const directory = "知识体系补全/";
  const letters = "ABC";
  let questions, selected = "", requested = "", round;
  let remember = false, snapshot = null, storageNote = "";
  const mistakes = new Set();

  function el(tag, text, cls) {
    const node = document.createElement(tag);
    if (text) node.textContent = text;
    if (cls) node.className = cls;
    return node;
  }

  function button(text, run, cls) {
    const node = el("button", text, cls);
    node.type = "button";
    node.onclick = run;
    return node;
  }

  function documentLink(label, target) {
    const [path, section = ""] = target.split("#");
    return button(label, () => loadDoc(path, false, section), "quiz-link");
  }

  function openModule(code) {
    requested = code;
    switchTab("quiz");
  }

  function addShortcuts(prose, path) {
    if (path === directory + "随堂自测.md") {
      let moduleId;
      for (const el of prose.querySelectorAll("h2, details")) {
        if (el.tagName === "H2") moduleId = el.textContent.match(/^M\d\d\b/)?.[0];
        else {
          const number = el.querySelector("summary")?.textContent.match(/核对第 ([123]) 题/)?.[1];
          if (!moduleId || !number) continue;
          const id = moduleId + "-" + number;
          el.addEventListener("toggle", () => { if (el.open) window.insights?.seen(id); });
        }
      }
      for (const title of prose.querySelectorAll("h2")) {
        const code = title.textContent.match(/^M\d\d\b/)?.[0];
        if (code) title.after(button("互动自测 · " + code, () => openModule(code), "quiz-start"));
      }
    }
    if (path === treeData.route) {
      for (const link of prose.querySelectorAll('a[href*=".md#m"]')) {
        const href = decodeURIComponent(link.getAttribute("href"));
        if (!/^随堂自测\.md#m\d\d$/.test(href)) continue;
        const code = href.split("#")[1].toUpperCase();
        link.textContent = "纸笔版";
        link.before(button("三题自测", () => openModule(code), "quiz-start"), " ");
      }
    }
  }

  function savedIds() {
    const raw = localStorage.getItem(storageKey);
    if (raw === null) return null;
    const ids = JSON.parse(raw);
    // An unreadable or newer format is not an empty queue we can replace.
    if (!Array.isArray(ids) || ids.some(id => !questions.has(id))) throw new Error("invalid retry list");
    snapshot = raw;
    return ids;
  }

  function restore() {
    try {
      const ids = savedIds();
      if (!ids) {
        if (remember) storageNote = "已停止保留错题，当前页仍可回练。";
        remember = false;
        return;
      }
      remember = true;
      storageNote = "";
      mistakes.clear();
      for (const id of ids) mistakes.add(id);
    } catch {
      remember = false;
      storageNote = "无法读取本机错题编号。原记录未改，仍可在本页回练。";
    }
  }

  window.addEventListener("progress-merged", ({detail}) => {
    if (questions && !remember && !mistakes.size && detail.changed.includes(storageKey)) restore();
  });

  // A different tab may have removed consent or corrected another question.
  window.addEventListener("storage", event => {
    if (!remember || (event.key !== storageKey && event.key !== null)) return;
    restore();
    const check = document.querySelector(".quiz input[type=checkbox]");
    if (check) check.checked = remember;
    const notice = document.querySelector(".quiz [role=status]");
    if (notice) notice.textContent = storageNote;
    const retry = document.querySelector(".quiz-retry");
    if (retry) {
      retry.textContent = "错题回练 · " + mistakes.size;
      retry.disabled = !mistakes.size;
    }
  });

  function save(enable = false) {
    try {
      if (enable) {
        for (const id of savedIds() || []) mistakes.add(id);
      }
      snapshot = JSON.stringify([...mistakes]);
      localStorage.setItem(storageKey, snapshot);
      window.dispatchEvent(new CustomEvent("progress-local-change", {detail: {key: storageKey}}));
      storageNote = "";
    } catch {
      remember = false;
      storageNote = "无法更改本机记录，旧记录可能仍在。当前错题仅在本页更新。";
    }
  }

  // Share the question bank with the notebook. Reading a question never starts a round.
  async function bank() {
    if (!questions) {
      const data = await (await fetch("/api/quiz")).json();
      if (data.error) throw new Error(data.error);
      if (questions) return questions;
      const index = new Map();
      for (const [code, items] of Object.entries(data)) {
        items.forEach((item, i) => {
          const key = code + "-" + (i + 1);
          index.set(key, {...item, code, key});
        });
      }
      questions = index;
      restore();
    }
    return questions;
  }

  async function show(id) {
    const launch = requested;
    requested = "";
    const box = document.getElementById("content");
    const sidebar = document.getElementById("sidebar");
    sidebar.replaceChildren(
      documentLink("纸笔版 · 全部自测", directory + "随堂自测.md"),
      documentLink("按阶段选结业演练", directory + "结业演练.md"),
      documentLink("自评与延迟复测", directory + "验收与复测.md")
    );
    if (!questions) {
      box.textContent = "正在准备自测…";
      try {
        await bank();
        if (id !== requestId) return;
      } catch {
        if (id === requestId) box.replaceChildren(
          el("p", "自测暂时无法打开。请检查阅读器是否仍在运行。"),
          button("重新载入", () => openModule(launch), "quiz-start"),
          documentLink("查看纸笔版", directory + "随堂自测.md")
        );
        return;
      }
    }
    if (launch) {
      selected = questions.get(launch)?.code || launch;
      start(launch);
    } else draw();
  }

  function shuffled(items) {
    const result = [...items];
    for (let i = result.length - 1; i > 0; --i) {
      const j = Math.floor(Math.random() * (i + 1));
      [result[i], result[j]] = [result[j], result[i]];
    }
    return result;
  }

  function start(mode) {
    const keys = [...questions.keys()];
    let ids;
    if (mode === "missed") ids = shuffled(mistakes);
    else if (mode === "mix") {
      const codes = shuffled(Object.keys(treeData.modules)).slice(0, 5);
      ids = codes.map(code => shuffled(keys.filter(k => k.startsWith(code)))[0]);
    } else ids = questions.has(mode) ? [mode] : keys.filter(k => k.startsWith(mode));
    if (!ids.length) return;
    round = {mode, ids, index: 0, picks: [], order: ids.map(() => shuffled([0, 1, 2]))};
    draw();
  }

  function menu() {
    round = null;
    draw();
  }

  function draw() {
    const main = document.querySelector("main");
    const page = el("section", "", "quiz");
    document.getElementById("content").replaceChildren(page);
    if (!round) choose(page);
    else if (round.index === round.ids.length) summary(page);
    else question(page);
    if (round && storageNote) page.append(el("p", storageNote, "study-note"));
    main.scrollTop = 0;
    const focus = page.querySelector(".quiz-feedback") || page.querySelector("h1");
    focus.tabIndex = -1;
    focus.focus({preventScroll: true});
    if (focus.classList.contains("quiz-feedback")) {
      const last = page.querySelector(".quiz-actions");
      const bottom = main.getBoundingClientRect().bottom;
      // Keep the selected row, feedback and the next action in view on a phone.
      if (last.getBoundingClientRect().bottom > bottom) {
        main.scrollTop += Math.min(last.getBoundingClientRect().bottom - bottom + 15,
                                   focus.getBoundingClientRect().top - main.getBoundingClientRect().top - 10);
      }
    }
  }

  function worksheet() {
    // Keep the source order so paper choices match the Markdown answer key.
    document.getElementById("worksheet")?.remove();
    const sheet = el("article");
    sheet.id = "worksheet";
    sheet.hidden = true;
    sheet.append(el("h1", selected + " · " + treeData.modules[selected].title),
      el("p", "三题自测　　　　日期 ____________　　　　复做日期 ____________"));
    for (const item of questions.values()) {
      if (item.code !== selected) continue;
      const section = el("section");
      section.append(el("h2", item.key.split("-")[1] + " · " + item.concept), el("p", item.prompt));
      item.options.forEach((option, i) => section.append(el("div", letters[i] + ".  " + option)));
      section.append(el("p", "我的选择 ______　　理由", "write-here"));
      sheet.append(section);
    }
    sheet.append(el("footer", "用「随堂自测」纸笔版的 " + selected + " 核对。互动版会打乱选项顺序。"));
    document.body.append(sheet);
    window.addEventListener("afterprint", () => sheet.remove(), {once: true});
    window.print();
  }

  function choose(page) {
    const select = el("select");
    select.setAttribute("aria-label", "自测模块");
    for (const [code, module] of Object.entries(treeData.modules)) {
      select.add(new Option(code + " · " + module.title, code));
    }
    selected ||= select.value;
    select.value = selected;
    select.onchange = () => { selected = select.value; };
    const byModule = el("div", "", "quiz-actions");
    byModule.append(select, button("开始三题", () => start(selected), "primary"),
      button("打印三题", worksheet), button("本模块分步精练", () => drills.open(selected)),
      button("换数据练", () => variants.open(selected)));
    const practice = el("div", "", "quiz-actions");
    const retry = button("错题回练 · " + mistakes.size, () => start("missed"), "quiz-retry");
    retry.disabled = !mistakes.size;
    practice.append(button("跨模块混练五题", () => start("mix")), retry);
    const label = el("label");
    const check = el("input");
    check.type = "checkbox";
    check.checked = remember;
    check.onchange = () => {
      remember = check.checked;
      if (remember) save(true);
      else storageNote = removePracticeRecords(storageKey, snapshot);
      retry.textContent = "错题回练 · " + mistakes.size;
      retry.disabled = !mistakes.size;
      check.checked = remember;
      notice.textContent = storageNote || (remember ? "已在本机保留错题编号。" : "本机记录已移除，当前页仍可回练。");
    };
    const notice = el("p", storageNote, "study-note");
    notice.setAttribute("role", "status");
    label.append(check, "在这个浏览器保留错题编号");
    page.append(el("h1", "随堂自测"),
      el("p", "先选答案，再看理由。答错的题会留在回练里，答对后自动移出。"), byModule,
      el("h2", "换一组练习"), practice,
      button("查看精练进度和待回练的知识点", () => drills.open(), "quiz-link"), el("hr"), label,
      el("p", "默认只在当前页面记错题。取消勾选会移除已保存的编号。自测不写入学习记录。", "study-note"),
      documentLink("查看全部题目和折叠解析", directory + "随堂自测.md"), notice);
  }

  function question(page) {
    const {ids, index, picks, order} = round;
    const item = questions.get(ids[index]);
    const done = picks[index] !== undefined;
    const next = button(index + 1 === ids.length ? "查看小结" : "下一题", () => {
      round.index++;
      draw();
    }, "primary");
    const meter = el("progress");
    meter.max = ids.length;
    meter.value = picks.length;
    meter.setAttribute("aria-label", "本轮已答");
    const header = el("div", "", "quiz-heading");
    header.append(el("span", "第 " + (index + 1) + " / " + ids.length + " 题"), meter,
      button("回到选题", menu, "quiz-link"));
    page.append(header, el("h1", item.code + " · " + item.concept), el("p", item.prompt, "quiz-prompt"));
    const choices = el("div", "", "quiz-choices");
    for (const [pos, option] of order[index].entries()) {
      const row = button("", () => {
        if (picks[index] !== undefined) return;
        picks[index] = option;
        if (remember) restore();
        const newSuccess = option === item.answer && !mistakes.has(item.key);
        window.insights?.attempt(item.key, option === item.answer);
        window.reviewBook?.mark(item.key, option === item.answer ? "solo" : "retry", newSuccess);
        if (option === item.answer) mistakes.delete(item.key);
        else mistakes.add(item.key);
        if (remember) save();
        draw();
      });
      row.append(el("b", letters[pos]), el("span", item.options[option]));
      row.disabled = done;
      if (done && (option === item.answer || option === picks[index])) {
        const correct = option === item.answer;
        row.className = correct ? "correct" : "incorrect";
        row.append(el("strong", correct ? (option === picks[index] ? "答对" : "答案") : "你的选择"));
      }
      choices.append(row);
    }
    page.append(choices);
    if (!done) {
      page.append(el("p", "选一项就能核对理由。短测不计入掌握记录。", "study-note"));
      return;
    }
    const right = picks[index] === item.answer;
    const feedback = el("div", "", "quiz-feedback");
    const letter = letters[order[index].indexOf(item.answer)];
    feedback.append(el("h2", (right ? "答对了" : "再想一步") + " · 答案 " + letter));
    if (!right) feedback.append(el("p", item.feedback[picks[index]]));
    feedback.append(el("p", item.feedback[item.answer]));
    const extra = el("details");
    extra.append(el("summary", "其他选项错在哪里？"));
    order[index].forEach((option, i) => {
      if (option !== item.answer && option !== picks[index]) {
        extra.append(el("p", letters[i] + " · " + item.feedback[option]));
      }
    });
    feedback.append(extra);
    const actions = el("div", "", "quiz-actions");
    actions.append(next, documentLink("复习 · " + item.review, item.target));
    page.append(feedback, actions);
  }

  function summary(page) {
    const {ids, picks, mode} = round;
    const items = ids.map(key => questions.get(key));
    const missed = items.filter((item, i) => item.answer !== picks[i]);
    page.append(el("h1", "本轮答对 " + (ids.length - missed.length) + " / " + ids.length));
    if (missed.length) {
      page.append(el("p", "点开下列小节，找出漏掉的条件。回来时点「自测」，可以继续回练。"));
      for (const item of missed) {
        page.append(documentLink(item.code + " · " + item.review, item.target));
      }
    } else {
      page.append(el("p", "合上解析，试着举一个让错误选项成立的例子。再选一个完整案例独立完成。"));
    }
    const actions = el("div", "", "quiz-actions");
    if (mistakes.size) actions.append(button("错题回练 · " + mistakes.size, () => start("missed"), "primary quiz-retry"));
    if (mode !== "missed") actions.append(button(mode === "mix" ? "再抽五题" : "重做本组", () => start(mode)));
    actions.append(button("回到选题", menu));
    page.append(actions, el("hr"), el("h2", "下一步 · 结业演练"));
    for (const code of new Set(items.map(item => item.code))) {
      page.append(button(code + " · 分步精练", () => drills.open(code), "quiz-link"),
        documentLink(code + " · " + treeData.modules[code].title, directory + code + ".md"));
    }
    page.append(el("p", "自测只检查几个判断。独立完成案例后，再按模块清单自评和复测。", "study-note"));
  }

  return {show, addShortcuts, openModule, bank, retryIds: () => [...mistakes]};
})();
