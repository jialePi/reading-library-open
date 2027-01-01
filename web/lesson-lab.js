"use strict";

// Only keep drafts within this tab. No saved source, inputs or traces in progress events.
window.lessonLab = (() => {
  const assignments = {
    window: ["最短长度", "shortest(a, target)", "正整数连续段的和至少为 target，返回最短长度。无解返回 0。"],
    window_extra: ["定位区间", "shortest_span(a, target)", "返回最短达标段的下标元组 (start, stop)，左闭右开，从 0 开始。同长取最左，无解返回 None。"],
    list: ["反转链表", "reverse(head)", "原地反转并返回新头，空链返回 None。沿 .next 改指向，保留原节点和只读的 .value。"],
    list_extra: ["反转前缀", "reverse_prefix(head, k)", "原地反转前 k 个节点并接回余下部分。k 超长时全部反转。返回新头，空链返回 None。只能改 .next。"],
    tree: ["最大深度", "depth(node)", "求根到最远叶子的节点数。空树深度为 0，子树由 .left、.right 访问。"],
    tree_extra: ["最近叶子", "min_depth(node)", "求根到最近叶子的节点数。空树返回 0。检查 .left 和 .right，只有两个孩子都为空才是叶子。"],
    graph: ["最短路径", "shortest_path(adj, start, goal)", "给定按编号升序的邻接表，按此顺序广搜，返回首次找到的最短路径（含起终点的列表）。不可达返回 []。"],
    graph_extra: ["数最短路", "route_count(adj, start, goal)", "给定有序邻接表，返回 (最少边数, 最短路线条数)。不可达返回 (-1, 0)，同点返回 (0, 1)。"],
    dp: ["最少枚数", "min_coins(coins, amount)", "面值可重复使用，返回刚好凑出金额的最少枚数，无解返回 -1。"],
    dp_extra: ["还原方案", "coin_plan(coins, amount)", "返回任意一种最优面值列表，可重复，顺序不限。金额为零返回 []，无解返回 None。预期仅展示一例。"]
  };
  const drafts = new Map(), selections = new Map();
  const gapLesson = "知识体系补全/从错例补读.md";
  const worked = new Map();
  function reference(id) { worked.set(id, reviewBook.today()); }
  let cancel;
  const close = () => { cancel?.(); cancel = null; };
  const chapter = id => id.split("_")[0];
  function open(id) {
    if (!Object.hasOwn(assignments, id)) return;
    const path = "知识体系补全/算法推演/" + chapter(id) + ".md";
    selections.set(path, id);
    return loadDoc(path, false, "editor");
  }
  function spec(task, model) {
    if (!model) {
      const week = firstLab.lessonSpec(task);
      const rules = {
        W1:" 用英文逗号分隔，去掉项首尾空白后只允许 1–9 位半角数字。零和前导零有效，空项等非法输入抛出 ValueError。",
        W2:task === "counts" ? " 容量从 1 开始，满时翻倍，只统计搬移的旧元素。" : " 原列表不能改变。",
        W3:" 保留原列表。",
        W4:task === "batch" ? " 容量须为正且能容纳初始队列，配额不能为负，否则抛出 ValueError。" : " 输入有序，可含重复值。"
      };
      return {...week, goal:week.goal+rules[week.week], fields:[{label:"函数输入",hint:week.sample}],
        presets:week.presets.map(([label,value]) => ({label, values:[value]}))};
    }
    const [title, sig, goal] = assignments[task];
    const starter = (model.id === "graph" ? "from collections import deque\n\n" : "") +
      "def " + sig + ":\n    # 在这里写你的解法\n    return None\n";
    const prefix = task === "list_extra";
    const fields = prefix ? [...model.fields, {label:"反转个数 k",hint:"0–9999"}] : model.fields;
    const presets = model.presets.map(({label, values},i) =>
      ({label, values:prefix ? [...values, ["3","2","0","8"][i]] : values}));
    return {title, sig, goal, starter, fields, presets};
  }
  function selectLine(code, n) {
    const rows = code.value.split("\n");
    const at = rows.slice(0,n-1).join("\n").length + (n > 1 ? 1 : 0);
    code.focus();
    code.setSelectionRange(at, at + (rows[n-1]?.length || 0));
    code.scrollTop = Math.max(0, (n-3)*parseFloat(getComputedStyle(code).lineHeight));
  }

  // Each frame belongs to the function about to execute this statement.
  function replay(host, code, data) {
    const frames = data.trace;
    if (!frames?.length) return;
    const rows = code.value.split("\n");
    const box = node("section","ll-replay");
    const position = node("span","ll-position");
    const head = node("div","ll-row");
    head.append(node("strong","","我的代码回放"),position);
    const line = action("",() => selectLine(code,frames[index].line),"ll-line");
    line.title = "定位到编辑器中的这一行";
    const locals = node("div","ll-locals");
    const tools = node("div","ll-row");
    const slider = node("input");
    slider.type = "range";
    slider.min = 0;
    slider.max = frames.length - 1;
    slider.setAttribute("aria-label","执行步骤");
    const prev = action("上一步",()=>move(index-1)), next = action("下一步",()=>move(index+1));
    tools.append(prev,slider,next);
    box.append(head, line, locals, tools, node("div","ll-note","显示执行该行前的局部变量，最多 10 项。点代码行可回到编辑器。" +
      (data.traceTruncated ? "仅保留前 32 步和最后 160 步，中间步骤已省略。" : "")));
    host.append(box);
    let index;
    function move(i) {
      index = i;
      const f = frames[i];
      position.textContent = (data.traceTruncated && i >= 32 ? "…  " : "") + (i+1) + " / " + frames.length;
      line.textContent = f.line + "  " + rows[f.line-1]?.trim();
      locals.replaceChildren();
      for (const [key,value] of Object.entries(f.vars)) {
        locals.append(node("span","",key+" = "+value));
      }
      if (!locals.childNodes.length) locals.textContent = "尚无局部变量";
      slider.value = i;
      slider.setAttribute("aria-valuetext", "第 "+(i+1)+" 帧，代码第 "+f.line+" 行");
      prev.disabled = i === 0;
      next.disabled = i === frames.length-1;
    }
    slider.oninput = () => move(slider.valueAsNumber);
    move(0);
  }

  function grade(task, model, data) {
    if (["unsupported","unavailable","input"].includes(data.reason)) return;
    if (model) {
      if (worked.get(task) === reviewBook.today()) window.learningGuide?.algorithm(task, "helped");
      worked.delete(task);
      window.learningGuide?.algorithm(task, data.passed ? "solo" : "retry");
    } else {
      reviewBook.gradeLesson(task, data);
    }
  }
  function mount(heading, path) {
    const answer = path.match(/^answers\/算法推演\/(\w+)\.md$/);
    if (answer && assignments[answer[1]]) {
      window.learningGuide?.algorithm(answer[1]+"_extra","helped");
      heading.after(action("返回独立题写代码",()=>open(answer[1]+"_extra"),"text-link"));
    }
    const model = algorithmModels.find(m => path === "知识体系补全/算法推演/"+m.id+".md");
    // Some traces offer a paper exercise and a separate answer, without a grader.
    if (model && (!Object.hasOwn(assignments, model.id) ||
                  !Object.hasOwn(assignments, model.id+"_extra"))) return;
    const tasks = model ? [model.id, model.id+"_extra"] : practicePath.tasksFor(path);
    if (!tasks) return;
    if (model) {
      const sample = heading.parentElement.querySelector("pre > code.language-python")?.parentElement;
      if (sample) {
        const controls = sample.previousElementSibling;
        const answer = node("details","ll-example");
        answer.append(node("summary","","查看基础题示例代码"));
        sample.before(answer);
        if (controls?.matches(".code-tools")) answer.append(controls);
        answer.append(sample);
        answer.ontoggle = () => {
          if (answer.open && answer.isConnected) window.learningGuide?.algorithm(model.id,"helped");
        };
      }
    }
    const box = node("details","lesson-code");
    box.id = "editor";
    const body = node("div","ll-body"), tabs = node("div","ll-tabs");
    const summary = node("summary","","在讲义里写代码");
    summary.append(node("span","","Python  ·  两道练习"));
    box.append(summary,tabs,body);
    const tools = heading.nextElementSibling;
    (tools?.matches(".alg-links,.path-lesson") ? tools : heading).after(box);
    const buttons = tasks.map((task,i) => {
      const title = spec(task,model).title;
      const btn = action((i ? "独立题" : "基础题")+" · "+title,()=>choose(task,true));
      btn.dataset.task = task;
      tabs.append(btn);
      return btn;
    });
    function choose(task, focus) {
      close();
      selections.set(path,task);
      buttons.forEach(b=>b.setAttribute("aria-pressed",String(task === b.dataset.task)));
      body.replaceChildren();
      render(body, task, model, spec(task,model));
      if (focus) box.open = true;
    }
    choose(selections.get(path) || tasks[0]);
    if (currentFragment === "editor") box.open = true;
    const practice = heading.parentElement.querySelector("#practice");
    if (model && practice) {
      const write = action("在讲义里写独立题",()=>{
        choose(tasks[1],true);
        box.scrollIntoView();
        body.querySelector("textarea").focus({preventScroll:true});
      },"text-link ll-write");
      const title = practice.nextElementSibling;
      (title?.matches("h2") ? title : practice).after(write);
    }
  }

  function render(body, task, model, info) {
    if (!drafts.has(task)) drafts.set(task, {code:info.starter,values:info.presets[0].values.slice()});
    const state = drafts.get(task);
    const code = node("textarea"), lines = node("div","ll-numbers");
    const editor = node("div","ll-editor");
    code.setAttribute("aria-label",info.sig+" 代码");
    code.autocomplete = "off";
    code.setAttribute("autocapitalize","off");
    code.spellcheck = false;
    code.wrap = "off";
    code.maxLength = 12000;
    code.rows = Math.max(6,Math.min(14,state.code.split("\n").length+1));
    code.value = state.code;
    lines.setAttribute("aria-hidden","true");
    code.onscroll = () => { lines.scrollTop = code.scrollTop; };
    function number() {
      lines.textContent = code.value.split("\n").map((_,i)=>i+1).join("\n");
      code.onscroll();
    }
    number();
    editor.append(lines,code);
    const goal = node("div","ll-goal",info.goal +
      (model && model.id !== "list" ? " 请保留原输入。" : "") +
      (["list","tree"].includes(model?.id) ? " 已提供节点，只需填写函数。" : ""));
    const form = node("div","ll-form" + (model?.id === "graph" ? " ll-graph" : ""));
    const fields = info.fields.map((field,i) => {
      const label = node("label","",field.label);
      const input = node("input");
      input.type = "text";
      input.maxLength = 512;
      input.value = state.values[i];
      input.autocomplete = "off";
      input.spellcheck = false;
      input.title = field.hint;
      input.placeholder = field.hint;
      input.oninput = () => { state.values[i] = input.value; reset(); };
      label.append(input);
      form.append(label);
      return input;
    });
    const presets = node("div","ll-row ll-presets");
    function setInputs(values) {
      state.values = values.slice();
      fields.forEach((field,i) => { field.value = values[i]; });
    }
    for (const sample of info.presets) {
      presets.append(action(sample.label,()=>{ setInputs(sample.values); reset(); }));
    }
    const run = action("运行示例",()=>submit("run"),"ll-run");
    const test = action("提交自测",()=>submit("test"),"ll-test");
    const controls = node("div","ll-row ll-actions");
    controls.append(run,test);
    const output = node("div","ll-output");
    output.setAttribute("aria-live","polite");
    const note = node("div","ll-note","本页使用离线 Python 教学子集。Ctrl / ⌘ + 回车运行当前输入。草稿仅保留到刷新，提交自测会检查整套用例。");
    body.append(node("div","ll-signature",info.sig),goal,editor,presets,form,controls,note,output);
    function reset() {
      close();
      delete state.result;
      run.disabled = test.disabled = false;
      output.replaceChildren();
    }
    code.oninput = () => { state.code = code.value; number(); reset(); };
    code.onkeydown = event => {
      if (event.isComposing || event.key !== "Enter") return;
      event.preventDefault();
      if (event.ctrlKey || event.metaKey) return submit("run");
      const row = code.value.slice(0,code.selectionStart).split("\n").at(-1);
      const indent = row.match(/^ */)[0] + (row.trimEnd().endsWith(":") ? "    " : "");
      if (code.value.length + indent.length + 1 > code.maxLength) return;
      // Native insertion keeps the browser's undo stack when available.
      if (!document.execCommand?.("insertText",false,"\n"+indent)) {
        code.setRangeText("\n"+indent,code.selectionStart,code.selectionEnd,"end");
        code.oninput();
      }
    };
    function submit(mode) {
      if (run.disabled) return;
      if (!code.value.trim()) { code.focus(); return; }
      reset();
      run.disabled = test.disabled = true;
      output.textContent = "正在本页运行…";
      const input = model ? state.values : state.values[0];
      cancel = firstLab.lessonAttempt({task, mode, input, code:code.value, trace:true}, data => {
        if (!output.isConnected) return;
        cancel = null;
        run.disabled = test.disabled = false;
        if (mode === "test") grade(task,model,data);
        state.result = {mode,data};
        show(state.result);
      });
    }
    function show({mode,data}) {
      const full = mode === "test";
      const status = data.passed ? (full ? data.total+" 组全部通过" : "当前示例通过") :
        (data.running && full ? "第 "+(data.passedCount+1)+" 组未通过" : "请检查本次运行");
      output.replaceChildren(node("strong",data.passed ? "ll-pass" : "ll-fail",status));
      if (data.running && !(data.passed && full)) {
        const list = node("dl","ll-diff");
        const values = model ? data.input : [data.input];
        const input = values.map((v,i) => info.fields[i].label+" "+(v || "（空）")).join(" · ");
        for (const [name,value] of [["输入",input],["预期",data.expected],["实际",data.actual]]) {
          list.append(node("dt","",name),node("dd","",String(value)));
        }
        output.append(list);
        if (full) output.append(action("填入这组错例",()=>{
          setInputs(values);
          fields[0].focus();
        },"text-link ll-retry"));
        if (model) {
          output.append(action(task.endsWith("_extra") ? "用相同数据推演基础题" : "用相同输入看参考推演",()=>{
            if (task !== model.id) reference(task);
            algorithmStudio.replay(model.id,values,task);
          },"text-link ll-reference"));
        }
      }
      if (!model && data.running && data.reason === "wrong") practicePath.compare(output,task,data.input);
      if (data.message) output.append(node("div","ll-message",data.message));
      if (["unsupported","unavailable"].includes(data.reason)) {
        output.append(node("div","ll-note","本次未判定，不计成绩。请检查浏览器支持或改用本机 Python。"));
      }
      if (data.line) output.append(action("定位到第 "+data.line+" 行",()=>selectLine(code,data.line),"text-link"));
      if (data.stdout) output.append(node("pre","ll-print",data.stdout));
      if (!data.passed || !full) replay(output, code, data);
      if (full && !data.passed && data.running) {
        const retry = model ? () => loadDoc(gapLesson,false,model.id) :
          () => loadDoc("知识体系补全/基础复测.md",false,info.week.toLowerCase());
        output.append(action(model ? "从错例补读 · 换道题再验证" : "换一道复测题",retry,"text-link ll-gap"));
      }
      if (data.passed && full && model && task === model.id) {
        output.append(action("试试独立题",()=>open(task+"_extra"),"text-link"));
      }
    }
    if (state.result) show(state.result);
  }
  return {mount, close, open, replay, reference, title: id => assignments[id]?.[0]};
})();
