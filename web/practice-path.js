// The optional calendar links existing lessons, locally cached traces and judge tasks.
// Only the chosen week lives in this page's history. Results belong to the review book.
const practicePath = (() => {
  const calendar = "零基础前四周学习路线.md";
  const revisit = "知识体系补全/基础复测.md";
  const weeks = [
    {
      title: "逐项统计", question: "零分钟和空记录，统计时有什么区别？",
      requires: "字符串与循环", lesson: "topics/Python 与数据科学/从输入到可验证的小程序.md",
      tasks: ["summarize", "first_peak"],
      art: '<path d="M7 34H95"/><rect x="13" y="19" width="19" height="15" rx="2"/><circle cx="51" cy="30" r="4"/><rect x="70" y="6" width="19" height="28" rx="2"/>'
    },
    {
      title: "数组扩容", question: "追加第 5 个元素，为什么要搬走前 4 个？",
      requires: "列表与下标", lesson: "topics/数据结构与算法基础/未下载教材学习单-复杂度与摊还分析.md",
      tasks: ["counts", "snapshot"],
      art: '<path d="M11 6h40v10H11zM21 6v10m10-10v10M41 6v10M11 25h50v10H11zM21 25v10m10-10v10m10-10v10m10-10v10"/><path fill="none" d="M61 25h30v10H61m10-10v10m10-10v10M57 10h14v9m-4-4 4 4 4-4"/>'
    },
    {
      title: "连续区间", question: "每天都在亏，必须选一段时该怎么选？",
      requires: "枚举与累加", lesson: "topics/竞赛算法与刷题/约束估算与暴力对照.md",
      tasks: ["max_nonempty", "brute_nonempty"],
      art: '<path fill="none" d="M5 22h92M10 22V11h12v11m5 0v13h12V22M78 22v8h12v-8"/><path d="M44 22V6h12v16m5 0V10h12v12M44 27v3h29v-3"/>'
    },
    {
      title: "二分边界", question: "中点恰好等于目标，应该移动哪一端？",
      requires: "有序列表与半开区间", lesson: "topics/数据结构与算法基础/二分边界与重复元素.md",
      tasks: ["equal_range", "batch"],
      art: '<path fill="none" d="M10 13h80v16H10zm16 0v16m48-16v16M26 8V5h48v3"/><path d="M26 13h48v16H26zm16 0v16m16-16v16M47 37l3-4 3 4z"/>'
    }
  ];
  const card = (name, label, handler) => action(label, handler, name);
  const practice = name => switchTab("lab", true, name);
  const openReview = i => loadDoc(revisit, false, "w" + (i + 1));

  // A hidden frame is created only on demand. Ignore unrelated windows and late resize events.
  window.addEventListener("message", event => {
    if (event.origin !== location.origin || event.data?.type !== "reading:trace-size") return;
    const frame = [...document.querySelectorAll("iframe.path-trace")].find(f => f.contentWindow === event.source);
    const height = event.data.height;
    if (frame && Number.isFinite(height) && height > 0) {
      frame.style.height = Math.min(5000, Math.ceil(height)) + "px";
    }
  });

  // Only the small literal inputs supported by the diagrams can be replayed.
  // Never evaluate Python expressions or put the example in the URL/history.
  function example(task, raw) {
    if (typeof raw !== "string" || raw.length > 512) return;
    if (task === "summarize") {
      if (raw.length <= 148 && raw.split(",").length <= 12 && !/[\r\n]/.test(raw)) return [raw];
      return;
    }
    if (task === "counts") return /^(?:[0-9]|1[0-6])$/.test(raw) ? [raw] : undefined;
    if (task !== "equal_range" && task !== "max_nonempty") return;
    const small = v => Number.isInteger(v) && Math.abs(v) < 10000;
    let args;
    try { args = JSON.parse("[" + raw + "]"); }
    catch { return; }
    const [a,x] = args;
    if (!Array.isArray(a) || !a.every(small) || a.length > 12) return;
    if (task === "max_nonempty") return args.length === 1 && a.length ? [a.join(",")] : undefined;
    if (args.length === 2 && small(x) && a.every((v,i) => i === 0 || a[i-1] <= v)) {
      return [a.join(","), String(x)];
    }
  }

  function compare(panel, task, raw) {
    const values = example(task,raw);
    if (!values) return;
    const index = weeks.findIndex(w => w.tasks[0] === task);
    const title = weeks[index].title;
    const slot = node("div","path-demo");
    slot.hidden = true;
    const toggle = action("推演这组错例 · "+title,()=>{
      slot.hidden = !slot.hidden;
      toggle.setAttribute("aria-expanded",String(!slot.hidden));
      if (slot.hidden || slot.firstChild) return;
      const frame = node("iframe","path-trace");
      frame.title = title+" · 错例参考推演";
      frame.src = exercisePage("/four-weeks") + "#w"+(index+1);
      frame.onload = () => {
        if (!frame.isConnected) return;
        const doc = frame.contentDocument;
        if (!doc?.getElementById("reset")) {
          slot.textContent = "参考推演暂不可用，仍可回看自己的代码。";
          return;
        }
        doc.getElementById("data").value = values[0];
        doc.getElementById("target").value = values[1] ?? "";
        doc.getElementById("reset").click();
        window.dispatchEvent(new CustomEvent("lab-hint",{detail:{task}}));
      };
      slot.append(frame);
    },"text-link path-compare");
    toggle.setAttribute("aria-expanded","false");
    panel.append(toggle,slot);
  }

  function trace(panel, topic, index) {
    const slot = node("div", "path-demo");
    slot.hidden = true;
    slot.id = "path-demo";
    const button = card("path-play", "逐步推演", () => {
      slot.hidden = !slot.hidden;
      button.setAttribute("aria-expanded", String(!slot.hidden));
      button.textContent = slot.hidden ? "逐步推演" : "收起推演";
      if (slot.hidden) return;
      if (!slot.firstChild) {
        const frame = node("iframe", "path-trace");
        frame.title = topic.title + " · 逐步推演";
        frame.src = exercisePage("/four-weeks") + "#w" + (index + 1);
        const foot = node("div", "path-bottom");
        const separate = node("a", "", "单独打开推演 ↗");
        separate.href = frame.src;
        separate.target = "_blank";
        separate.rel = "noopener noreferrer";
        foot.append(separate, card("path-write", "写 " + topic.tasks[0], () => practice(topic.tasks[0])));
        slot.append(frame, foot);
      }
      panel.scrollIntoView({block: "start"});
    });
    button.setAttribute("aria-expanded", "false");
    button.setAttribute("aria-controls", slot.id);
    return {button, slot};
  }

  function mountHome(parent) {
    const section = node("section", "practice-path");
    section.setAttribute("aria-label", "四周练习路线");
    const bar = node("div", "path-heading");
    const nav = node("div", "path-stops");
    nav.setAttribute("role", "group");
    nav.setAttribute("aria-label", "选择练习主题");
    const panel = node("div", "path-preview");
    const completed = name => reviewBook.labState(name) === "solo";
    const count = weeks.flatMap(w => w.tasks).filter(completed).length;
    bar.append(node("h2", "", "四周练习路线"),
      node("span", "path-score", "独立通过 " + count + " / 8"),
      card("path-calendar", "完整计划", () => loadDoc(calendar)));
    function select(index) {
      const topic = weeks[index];
      for (const [i, btn] of [...nav.children].entries()) {
        btn.setAttribute("aria-pressed", String(i === index));
      }
      const brief = node("div", "path-brief");
      const prompt = node("div", "path-prompt");
      prompt.setAttribute("aria-live", "polite");
      prompt.append(node("strong", "", topic.question),
        node("span", "", "先修 · " + topic.requires + "　建议 30–45 分钟"));
      const controls = node("div", "path-actions");
      const demo = trace(brief, topic, index);
      controls.append(card("path-read", "读讲义", () => loadDoc(topic.lesson)), demo.button,
        card("path-retry", "复测题", () => openReview(index)));
      brief.append(prompt, controls);
      const problems = node("div", "path-problems");
      for (const task of topic.tasks) {
        const status = reviewBook.labState(task);
        const label = completed(task) ? "独立通过" : status === "helped" ? "用过提示" : status ? "待重练" : "去练习";
        const btn = card("path-problem", "", () => practice(task));
        btn.append(node("span", "", firstLab.taskTitle(task)), node("small", "", label), icon("right"));
        problems.append(btn);
      }
      panel.replaceChildren(brief, demo.slot, problems);
    }
    for (const [i, topic] of weeks.entries()) {
      const btn = card("path-stop", "", () => {
        history.replaceState({...history.state, practiceWeek: i}, "");
        select(i);
      });
      const diagram = document.createElementNS("http://www.w3.org/2000/svg", "svg");
      diagram.setAttribute("viewBox", "0 0 100 42");
      diagram.setAttribute("aria-hidden", "true");
      diagram.innerHTML = topic.art;
      btn.append(node("small", "", pad(i + 1)), node("strong", "", topic.title), diagram);
      nav.append(btn);
    }
    const current = history.state?.practiceWeek;
    const next = weeks.findIndex(w => !w.tasks.every(completed));
    select(Number.isInteger(current) && weeks[current] ? current : Math.max(0, next));
    section.append(bar, nav, panel);
    parent.before(section);
  }

  function mountLesson(heading, path) {
    const index = weeks.findIndex(w => w.lesson === path);
    if (index < 0 || !heading) return;
    const topic = weeks[index];
    const box = node("section", "path-lesson");
    const tools = node("div", "path-actions");
    const demo = trace(box, topic, index);
    const task = topic.tasks[0];
    const hint = node("div", "path-question", topic.question);
    tools.append(demo.button, card("path-write", "写 " + task, () => practice(task)),
      card("path-retry", "复测题", () => openReview(index)));
    box.append(hint, tools, demo.slot);
    heading.after(box);
  }
  function addTraceHint(read, task) {
    const topic = weeks.find(w => w.tasks[0] === task);
    if (!topic) return;
    read.after(action("推演" + topic.title, async () => {
      await loadDoc(topic.lesson);
      if (currentTab !== "kb" || currentPath !== topic.lesson) return;
      const button = document.querySelector(".path-lesson .path-play");
      button?.focus({preventScroll: true});
      button?.click();
    }, "text-link"));
  }
  return {mountHome, mountLesson, addTraceHint, compare, tasksFor: path => weeks.find(w => w.lesson === path)?.tasks};
})();
