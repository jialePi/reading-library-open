"use strict";

// Keep daily first attempts separate from the mutable review schedule and formal scores.
window.insights = (() => {
  const {today, add, validId} = reviewBook;
  const key = "reading-library.insights.v1";
  let days = {}, saving = false, snapshot = null, warning = "", refresh;

  function week(end) {
    return Array.from({length: 7}, (_, i) => add(end, i - 6));
  }

  function read() {
    try {
      const raw = localStorage.getItem(key);
      saving = raw !== null;
      if (!saving) return;
      const data = JSON.parse(raw);
      if (!data || typeof data !== "object" || Array.isArray(data)) throw Error();
      const clean = {};
      for (const date of week(today())) {
        const row = data[date];
        if (!row) continue;
        const {minutes, first, hints} = row;
        if (!(minutes === null || Number.isInteger(minutes) && minutes >= 0 && minutes <= 1440) ||
            !Number.isSafeInteger(hints) || hints < 0 || !first || typeof first !== "object" ||
            Array.isArray(first) || Object.entries(first).some(([id, value]) =>
              !validId(id) || !["seen", "solo", "other"].includes(value))) throw Error();
        clean[date] = {minutes, first, hints};
      }
      days = clean;
      snapshot = raw;
      if (Object.keys(data).length !== Object.keys(clean).length) save();
    } catch {
      saving = false;
      warning = "无法读取本机统计。当前记录暂存于本页。";
    }
  }

  function save() {
    const start = add(today(), -6);
    for (const day of Object.keys(days)) if (day < start) delete days[day];
    if (!saving) return;
    try {
      const raw = JSON.stringify(days);
      localStorage.setItem(key, raw);
      snapshot = raw;
    }
    catch {
      saving = false;
      warning = "保存失败。刷新前请检查浏览器存储空间。";
    }
  }

  function editDay(date, edit) {
    const row = days[date] ??= {minutes: null, first: {}, hints: 0};
    edit(row);
    save();
  }

  function change(date, edit) {
    if (saving) read();
    editDay(date, edit);
  }

  function attempt(id, passed) {
    if (!validId(id) || typeof passed !== "boolean") return;
    change(today(), ({first}) => {
      if (!first[id] || first[id] === "seen") first[id] = passed && !first[id] ? "solo" : "other";
    });
  }

  function seen(id) {
    if (!validId(id)) return;
    const day = today();
    change(day, row => {
      // A shared answer page may cover both a failed task and another
      // solved independently. Keep the immutable first result separate
      // from the most recent correction, including untracked quiz wins.
      const latest = reviewBook.stateOn(id, day);
      if (latest === "solo" || (!latest && row.first[id] === "solo")) return;
      row.first[id] ??= "seen";
      reviewBook.mark(id, "helped");
    });
  }

  function hint(id) {
    if (!validId(id)) return;
    change(today(), row => {
      row.first[id] ??= "seen";
      row.hints++;
    });
  }

  read();
  window.addEventListener("storage", event => {
    // Enabling storage elsewhere must not opt this tab in or discard its local attempts.
    if (!saving || (event.key !== null && event.key !== key)) return;
    warning = "";
    read();
    if (!saving && !warning) days = {};
    refresh?.();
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
  const labId = task => labTasks[task] || "W1";
  window.addEventListener("lab-attempt", ({detail}) => {
    if (detail?.reason === "unsupported") return;
    if (detail?.mode === "test") attempt(labId(detail.task), detail.passed);
  });
  window.addEventListener("lab-hint", ({detail}) => hint(labId(detail.task)));

  function count(date) {
    const {minutes = null, first = {}, hints = 0} = days[date] || {};
    const results = Object.values(first);
    return {date, minutes, hints, solo: results.filter(v => v === "solo").length,
      total: results.filter(v => v !== "seen").length};
  }

  function summary(root, rows) {
    const sum = prop => rows.reduce((n, row) => n + (row[prop] ?? 0), 0);
    const logged = rows.filter(row => row.minutes !== null).length;
    const n = sum("total"), solo = sum("solo"), hints = sum("hints");
    const totals = root.querySelector(".insight-totals");
    totals.replaceChildren();
    function metric(label, value, note) {
      const group = node("div");
      group.append(node("dt", "", label), node("dd", "", value), node("dd", "insight-note", note));
      totals.append(group);
    }
    metric("学习时间", logged ? sum("minutes") + " 分钟" : "—", logged ? "已填写 " + logged + " 天" : "尚未填写");
    metric("首次独立通过率", n ? Math.round(100 * solo / n) + "%" : "—", n ? solo + " / " + n + " 题次" : "尚无提交");
    metric("查看提示", n || hints ? hints + " 次" : "—", "编程与精练");
    const chart = root.querySelector(".insight-week");
    chart.replaceChildren();
    const max = Math.max(1, ...rows.map(row => row.minutes ?? 0));
    for (const row of rows) {
      const entry = node("li");
      const bar = node("span", "insight-bar");
      bar.style.height = 68 * (row.minutes || 0) / max + "px";
      entry.append(node("strong", "", row.minutes === null ? "—" : String(row.minutes)), bar,
        node("span", "", row.date === today() ? "今天" : row.date.slice(5).replace("-", "/")));
      chart.append(entry);
    }
  }

  function practice(root, tasks, now) {
    const weak = tasks.filter(t => t.state && t.state !== "solo");
    const due = tasks.filter(t => t.due && t.due <= now);
    const ordered = [...new Set([...due, ...weak])];
    const section = node("section", "insight-tasks");
    section.append(sectionTitle("到期 " + due.length + " 项 · 薄弱 " + weak.length + " 项", "全部复习", () => switchTab("review")));
    if (!ordered.length) {
      section.append(node("p", "", "当前没有待练记录。先完成一次自测，再根据结果选题。"),
        action("练第 1 周统计题", () => switchTab("lab"), "text-link", "arrow"));
    } else {
      const panel = node("div", "surface");
      for (const t of ordered) {
        const label = t.state === "missed" ? "复测失误" : t.state === "retry" ? "需要重做" :
          t.state === "helped" ? "用过提示" : "独立复测";
        const dueText = t.due <= now ? "到期 " + t.due : "下次 " + t.due;
        const formalDue = t.formal?.review;
        const go = formalDue || !t.go ? () => openTask(t.formal) : t.go;
        const row = formalDue
          ? itemLink(t.formal.title, [t.id + " 路线", t.formal.action, dueText].join(" · "), go)
          : itemLink(t.title, [t.type, label, dueText].join(" · "), go);
        row.dataset.task = t.id;
        panel.append(row);
        if (formalDue && t.go && t.state !== "solo") {
          panel.append(itemLink(t.title, t.type + " · " + label, t.go));
        }
      }
      section.append(panel);
    }
    root.querySelector(".insight-tasks").replaceWith(section);
  }

  async function open() {
    const id = requestId, root = document.getElementById("content");
    const now = today();
    root.className = "dashboard insights";
    root.innerHTML = `
      <h1 tabindex="-1">学习统计</h1>
      <p class="insight-period"></p>
      <section class="surface insight-report" aria-label="最近七天">
        <dl class="insight-totals"></dl>
        <ol class="insight-week" aria-label="每天学习的分钟数，横线表示未填写"></ol>
        <form>
          <select aria-label="记录日期"></select>
          <label>净学习时间 <input aria-label="净学习时间" type="number" min="0" max="1440" step="1" placeholder="未填"> 分钟</label>
          <button type="submit" class="primary">记下时间</button>
        </form>
      </section>
      <div class="insight-options">
        <div>
          <label><input type="checkbox" aria-describedby="stat-status"> 在此浏览器保留近七天统计</label>
          <p class="insight-message" id="stat-status" role="status"></p>
        </div>
        <details>
          <summary>统计口径与隐私</summary>
          <p>按本地日期汇总。每天填扣除休息后的总分钟数，重复填写会替换，留空提交可清除。横线表示缺记录。</p>
          <p>自测和编程关卡的整组自测都计入题次。同一天同一题只算首次提交，一组自测无论有多少用例都只算一题。首次提交答对，且当天提交前没在这里看过该题答案或提示，才算独立通过。单次运行、精练自评和只看答案不计题次。每次打开编程或精练提示各计一次。</p>
          <p>到期和薄弱项取自「错题与复习」和「我的路线」，可能重合。旧记录无法还原历史首答。统计不会改动正式成绩。</p>
          <p>默认刷新即清。勾选后只在本机保留日期、分钟数、题号、首答状态和提示次数，随本机档案加密退出，不加入导出副本。取消会删除已保存的统计。复习安排需单独保存。</p>
        </details>
      </div>
      <p class="insight-warning"></p>
      <div class="insight-tasks">正在读取复习安排…</div>`;
    const select = root.querySelector("select"), minutes = root.querySelector("input[type=number]");
    const keep = root.querySelector("input[type=checkbox]"), message = root.querySelector(".insight-message");
    const dates = week(now);
    for (const date of [...dates].reverse()) select.add(new Option(date === now ? "今天" : date, date));
    root.dataset.day = now;
    root.querySelector(".insight-period").textContent = dates[0] + " 至 " + now + "　·　近 7 天";
    let original, editing;
    function render(note = "", preserve = false) {
      summary(root, dates.map(count));
      if (!preserve || !editing) {
        editing = null;
        delete minutes.dataset.editing;
        original = days[select.value]?.minutes ?? null;
        minutes.value = original ?? "";
      }
      keep.checked = saving;
      message.textContent = warning || note;
    }
    // The date of the first edit stays attached to a draft typed before midnight.
    minutes.oninput = () => {
      if (editing) return;
      editing = select.value === now ? today() : select.value;
      if (editing !== select.value) original = null; // The new day's value has not been displayed.
      minutes.dataset.editing = editing;
    };
    select.onchange = () => render();
    root.querySelector("form").onsubmit = event => {
      event.preventDefault();
      const value = minutes.value === "" ? null : minutes.valueAsNumber;
      const date = editing || select.value;
      if (!week(today()).includes(date)) {
        message.textContent = date + " 已不在近七天内，未记录。请记下输入后重新打开学习统计。";
        return;
      }
      if (saving) read();
      const current = days[date]?.minutes ?? null;
      if (saving && current !== original && current !== value) {
        const describe = n => n === null ? "未填写" : n + " 分钟";
        if (!confirm(date + " 的记录已更改。要把本机的「" + describe(current) +
                     "」替换为「" + describe(value) + "」吗？")) {
          return render("未替换，输入仍在本页。切换日期可重新读取已保存的用时。", true);
        }
        read();
        if (!saving || current !== (days[date]?.minutes ?? null)) {
          return render("确认期间记录再次更改，未替换。请核对后再提交。", true);
        }
      }
      editDay(date, row => { row.minutes = value; });
      if (today() !== now) return open();
      render(select.value + (value === null ? " 已清除用时" : " 已记下 " + value + " 分钟"));
    };
    keep.onchange = () => {
      warning = "";
      if (keep.checked) {
        let exists;
        try { exists = localStorage.getItem(key) !== null; }
        catch { return render("无法核对本机记录，仍仅在本页统计。", true); }
        if (exists) {
          if (!confirm("本机已有统计。载入后将替换本页的临时统计。要载入并继续保存吗？")) {
            return render("已保留本页临时统计，未改动本机记录。", true);
          }
          read();
        } else {
          saving = true;
          save();
        }
      } else {
        saving = false;
        warning = removePracticeRecords(key, snapshot);
      }
      render(saving ? "已开启本机保存。" : "已停止保存，刷新后统计清空。", true);
    };
    render(saving ? "" : "目前仅在本页统计，刷新后清空。");
    root.querySelector("h1").focus({preventScroll: true});
    async function updatePractice() {
      const [bank, plan] = await Promise.allSettled([quiz.bank(), readPlan()]);
      if (id !== requestId || !minutes.isConnected) return;
      const notes = [];
      if (!plan.value?.rows || plan.value.offline) notes.push("无法读取终端成绩，当前仅列浏览器练习。");
      if (!bank.value) notes.push("自测题库暂不可用。");
      root.querySelector(".insight-warning").textContent = notes.join(" ");
      practice(root, reviewBook.collect(bank.value, plan.value?.rows || [], now), now);
    }
    refresh = () => {
      if (!minutes.isConnected) return;
      render((saving ? "其他页面已更新统计。" : "其他页面已停止保存。") +
             (editing ? "本页输入已保留，尚未提交。" : ""), true);
      updatePractice();
    };
    await updatePractice();
  }
  window.addEventListener("focus", () => {
    const root = document.querySelector(".insights");
    if (root && root.dataset.day !== today() && !root.querySelector("form:focus-within, input[data-editing]")) open();
  });
  // Expose only fresh copies of submitted first results. Hints without an
  // attempt are neither a submission nor evidence of independent success.
  function firstAttempts(end = today()) {
    return week(end).flatMap(day => Object.entries(days[day]?.first || {})
      .filter(([, state]) => state !== "seen")
      .map(([id, state]) => ({id, day, state})));
  }
  return {open, attempt, seen, hint, firstAttempts};
})();
