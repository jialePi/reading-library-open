"use strict";

// One row per problem. A second topic is a cross-reference, not another attempt.
window.algorithmRoadmap = (() => {
  const course = "M02-route";
  const topics = [
    {id:"scan", name:"数组遍历", before:null, path:"scan",
      why:"从左到右读一遍，想清楚处理完前 i 项后，哪些信息可以留下。",
      goal:"找出首次刷新纪录的位置", prompt:"依次读 4、4、2、6、6。只算严格刷新最高值，第一条也算。写出刷新时的下标，从 0 开始，用逗号分隔。",
      answer:"0,3", hint:"分清当前位置与历史最大值。相等时，之前的下标还有效。"},
    {id:"pair", name:"双指针", before:"scan", path:"pair",
      why:"遍历能追踪一个位置。现在让两个位置夹住候选区间，每一步都要证明可以舍弃一端。",
      goal:"给两本书配重", prompt:"书重已升序排列为 1、3、4、6、9。两本恰好重 9，按两端向内的顺序，第一对命中的下标是什么？从 0 开始，用逗号分隔。",
      answer:"1,3", hint:"先试最轻和最重的组合。总重超标时，哪本书再也配不到伙伴？"},
    {id:"window", name:"滑动窗口", before:"pair", path:"window",
      why:"沿用两个端点，把相向移动改成同向移动。正数保证右端扩张时总和只增，左端收缩时只减。",
      goal:"找出最短达标阅读区间", prompt:"连续五天读了 2、1、4、3、2 页。总数至少 7 页的最短连续区间是哪段？写出从 0 开始的起点和不含的终点，用逗号分隔。",
      answer:"2,4", hint:"第一次达标还可以继续向右探索。区间 [i,j) 含第 i 项，不含第 j 项。"}
  ];
  const lesson = name => "知识体系补全/算法推演/" + name + ".md";
  const extra = [
    // id, name, prerequisite, reading, decision to explain, numeric challenge, key, feedback, trace
    ["hash","哈希","scan","知识体系补全/实例课/M02/03.md","相同桶号的键仍需核对原值。","容量 5，按余数定位，线性探测。依次插入 4、9、14，最后一个落在下标几？","1","从 4 起向后绕回 0，再到 1。"],
    ["matrix","矩阵","scan","知识体系补全/实例课/M06/01.md","把一维位置换回行列，再检查边界。","每行 4 格，按行从下标 0 展开。第 2 行第 3 列（行列均从 0 开始）的下标是多少？","11","跳过两整行，再走三格。"],
    ["binary","二分","pair","topics/数据结构与算法基础/二分边界与重复元素.md","每次丢弃一半前先确认谓词有序。","在 1、4、4、7 中，第一个严格大于 4 的下标是多少？从 0 开始。","3","等于 4 时还要往右找。"],
    ["greedy","贪心","pair","知识体系补全/实例课/M02/06.md","用交换论证说明局部决定为何安全。","半开区间 [1,5)、[2,3)、[3,4) 中最多能选几个互不重叠的区间？","2","先取结束最早的，端点相接可以共存。"],
    ["list","链表","scan",lesson("list"),"修改引用前要保留通向未处理部分的入口。","原链编号 0→1→2。整链反转后，编号 1 的下一站是几号？","0","跟踪节点编号，原先的前驱变成后继。","list"],
    ["stack","栈","scan","知识体系补全/工程实战/I03.md","保持栈深，避免提前消耗尚未产生的值。","从空栈依次压入 2、3，弹出两数相加后压回，再压入 4。现在栈深是多少？","2","相加净减少一个位置，随后增加一个。"],
    ["tree","树","stack",lesson("tree"),"把返回值放回正确的父节点。","根带两个子节点，左子节点再带一片叶子。按节点数算的最大深度是多少？","3","根到最深叶子要经过三个节点。","tree"],
    ["heap","堆","tree","知识体系补全/实例课/M02/04.md","用完全二叉树的下标找到父子，再恢复堆序。","最小堆 [2,5,4] 追加 1，要和父节点交换几次？","2","先与 5 交换，再与 2 交换。"],
    ["trie","字典树","tree","知识体系补全/工程实战/N04.md","让多个键共享路径，用终止标记区分完整键。","逐字符插入 ab、ac、a，含空根一共需要几个节点？","4","有根、a、ab、ac。终止标记无需再开节点。"],
    ["graph","图","tree",lesson("graph"),"有多条路径通向同一点时，入队就登记。","边为 A–B、A–C、B–D、C–D。A 到 D 的最少边数是多少？","2","两条最短路线都经一个中间点。","graph"],
    ["backtrack","回溯","stack","topics/数据结构与算法基础/子集和回溯与安全剪枝-双语.md","返回上一层时恢复当前选择。","从 1、2、3 中取两个不同数，顺序不同也算不同，共几条结果？","6","每个首选还有两个后继。"],
    ["dp","动态规划","graph",lesson("dp"),"把已支付的金额看成节点，相同金额可以共用结果。","面值 1、3、4 可重复，凑出 6 最少用几枚？","2","两枚 3 比 4 加两个 1 更少。","dp"]
  ].map(([id,name,before,reading,why,prompt,answer,hint,trace]) =>
    ({id,name,before,reading,why,prompt,answer,hint,trace}));
  const all = [...topics, ...extra];
  const byId = id => all.find(t => t.id === id);
  const routes = [
    ["查找与选择","hash","matrix","binary","greedy"],
    ["结构与关系","list","stack","tree","heap","trie"],
    ["状态与路径","graph","backtrack","dp"]
  ];
  const questions = window.hot100.map(([id,slug,level,...tags]) => ({id,slug,level,tags}));
  const levels = ["简单","中等","困难"];
  const tags = [...new Set(questions.flatMap(q => q.tags))];
  const key = "reading-library.m02.quick.v1";
  let records = {};
  try { records = JSON.parse(sessionStorage.getItem(key)) || {}; } catch {}
  function save() {
    try { sessionStorage.setItem(key, JSON.stringify(records)); } catch {}
  }
  function entry() {
    return itemLink("算法专题路线", "数组遍历 → 双指针 → 滑动窗口 · Hot 100 题号索引",
      () => showMap(course), "road-entry", "arrow");
  }
  function isRoute() {
    return history.state?.tab === "map" && history.state.selection === course;
  }
  function remember() {
    history.replaceState({...history.state, road:{...state}}, "");
  }
  let state;
  function open(root) {
    state = {topic:"scan", tag:"数组遍历", level:"", pending:false, query:"", ...history.state?.road};
    breadcrumb("算法专题路线","M02 数据结构与算法",() => showMap("M02"));
    root.className = "dashboard road";
    render(root);
  }
  function branches(root) {
    const nav = node("nav","road-branches");
    nav.setAttribute("aria-label","选修专题");
    const filter = node("label","road-filter");
    const untried = node("input");
    untried.type = "checkbox";
    untried.checked = !!state.remaining;
    untried.onchange = () => {
      state.remaining = untried.checked;
      remember();
      render(root);
      root.querySelector(".road-filter input").focus();
    };
    filter.append(untried," 只看尚未独立通过的选修");
    const count = node("span");
    const head = node("div","road-title");
    head.append(node("h2","","选修专题"),filter,count);
    nav.append(head);
    for (const [title,...ids] of routes) {
      const row = node("div","road-track");
      row.append(node("strong","",title));
      for (const id of ids) {
        const t = byId(id);
        const b = action(t.name,() => {
          Object.assign(state,{topic:id,tag:t.name,query:""});
          remember();
          render(root,id);
          root.querySelector(".road-area").scrollIntoView({block:"nearest"});
        });
        b.id = "road-" + id;
        b.append(node("small","",status(t)));
        if (state.topic === id) b.setAttribute("aria-current","step");
        row.append(b);
      }
      nav.append(row);
    }
    const none = node("p","road-note","这组已全部独立通过。取消上方筛选可以复习。");
    nav.append(none);
    root.append(nav);
    return () => {
      const passed = extra.filter(t => records[t.id] === "passed").length;
      count.textContent = "独立通过 " + passed + " / " + extra.length;
      none.hidden = !untried.checked || passed !== extra.length;
      for (const t of extra) {
        const b = nav.querySelector("#road-" + t.id);
        b.hidden = untried.checked && records[t.id] === "passed";
        b.lastElementChild.textContent = status(t);
      }
    };
  }
  function render(root, focusId) {
    const current = byId(state.topic) || topics[0];
    const passed = topics.filter(t => records[t.id] === "passed").length;
    const title = node("div","road-title");
    title.append(node("h1","","算法专题路线"), node("span","", "主线独立通过 " + passed + " / " + topics.length));
    title.append(action("区间混练", () => intervalDrill.open(), "text-link"));
    const steps = node("nav","road-steps");
    steps.setAttribute("aria-label","专题先修顺序");
    topics.forEach((t,i) => {
      const b = action("",() => {
        Object.assign(state,{topic:t.id,tag:t.name,query:""});
        remember();
        render(root,t.id);
      });
      b.id = "road-" + t.id;
      b.append(node("span","road-no",records[t.id] === "passed" ? "✓" : "0"+(i+1)),
        node("strong","",t.name),node("small","",status(t)));
      if (current === t) b.setAttribute("aria-current","step");
      steps.append(b);
    });
    const area = node("div","road-area"), study = node("section","road-study");
    const i = topics.indexOf(current);
    study.append(node("span","kicker",current.before ? "先修 · " + byId(current.before).name : "起点 · 会写 for 循环"),
      node("h2","",current.goal || current.name), node("p","",current.why));
    const tools = node("div","road-tools");
    function doc(answer,fragment="") {
      const path = (answer ? "answers/" : "知识体系补全/") + "算法推演/" + current.path + ".md";
      loadDoc(path,false,fragment);
    }
    if (current.reading) {
      tools.append(action("读讲义与练习",() => loadDoc(current.reading)));
      if (current.trace) tools.append(action("逐步推演",() => algorithmStudio.open(current.trace,"M02")));
    } else {
      tools.append(action("读讲义",() => doc(false)),action("做独立题",() => doc(false,"practice")));
      if (current.id === "window") tools.append(action("逐步推演",() => algorithmStudio.open("window","M02")));
      tools.append(action("参考解",() => doc(true)));
    }
    const trace = {scan:"prefix", stack:"stack", backtrack:"backtrack"}[current.id];
    const model = globalThis.algorithmModels?.find(item => item.id === trace);
    if (model) tools.append(action("推演" + model.title, () => algorithmStudio.open(trace,"M02")));
    study.append(tools);
    if (i < 0) {
      const prior = byId(current.before);
      study.append(action("补先修 · " + prior.name, () => {
        Object.assign(state, {topic:prior.id, tag:prior.name, query:""});
        remember();
        render(root,prior.id);
      }, "text-link"));
    } else if (i+1 < topics.length) study.append(action("下一步 · " + topics[i+1].name + " →",
      () => steps.children[i+1].click(),"text-link"));
    else study.append(action("可选分支 · 反转链表 →",() => algorithmStudio.open("list","M02"),"text-link"));
    const quiz = node("form","road-quiz");
    const input = node("input");
    input.placeholder = i < 0 ? "填写一个整数" : "下标，例如 1,5";
    input.autocomplete = "off";
    input.id = "road-input";
    const prompt = node("label","",current.prompt);
    prompt.htmlFor = input.id;
    const submit = node("button","","核对");
    const result = node("div","road-feedback",status(current));
    result.setAttribute("role","status");
    const reveal = action("查看答案",() => {
      if (!records[current.id]) records[current.id] = "seen";
      save();
      update("答案为 " + current.answer + "。"+current.hint);
    });
    reveal.type = "button";
    function update(msg) {
      if (i >= 0) steps.children[i].lastElementChild.textContent = status(current);
      updateBranches();
      title.lastElementChild.textContent = "主线独立通过 " + topics.filter(t => records[t.id] === "passed").length + " / " + topics.length;
      result.textContent = msg;
    }
    quiz.onsubmit = e => {
      e.preventDefault();
      if (input.value.trim().replace(/[，,]\s*/,",").replace(/\s+,/,",") !== current.answer)
        return update("再试一次。"+current.hint);
      if (!records[current.id]) records[current.id] = "passed";
      save();
      update(records[current.id] === "passed" ? "独立通过。" + current.hint : "核对正确。已看答案，本次不计独立通过。");
    };
    const row = node("div","road-row");
    row.append(input,submit,reveal);
    quiz.append(node("h2","","随堂自测"),prompt,row,result);
    area.append(study,quiz);
    root.replaceChildren(title,steps,area,node("p","road-note","仅记录本标签页的自测和站外自报。看过自测答案后再答对不计独立通过。不会修改正式验收或复测。"));
    const updateBranches = branches(root);
    updateBranches();
    index(root);
    if (focusId) document.getElementById("road-"+focusId).focus({preventScroll:true});
  }
  function status(t) {
    return {seen:"已看答案",passed:"独立通过"}[records[t.id]] || "未作答";
  }
  function index(root) {
    const section = node("section","road-index"), head = node("div","road-title");
    const count = node("span");
    count.setAttribute("aria-live","polite");
    head.append(node("h2","","Hot 100 · 站外选练"),count);
    const controls = node("div","road-controls");
    function select(label,values,name) {
      const s = node("select");
      s.setAttribute("aria-label",label);
      s.add(new Option("全部"+label,""));
      for (const v of values) s.add(new Option(v,v));
      s.value = state[name];
      s.onchange = () => {state[name] = s.value; refresh();};
      return s;
    }
    const tag = select("专题",tags,"tag"), level = select("难度",levels,"level");
    const query = node("input");
    query.type = "search";
    query.placeholder = "题号或英文名";
    query.setAttribute("aria-label","反查题目");
    query.value = state.query;
    query.oninput = () => {
      state.query = query.value;
      if (state.query) state.tag = tag.value = "";
      refresh();
    };
    const pending = node("input");
    pending.type = "checkbox";
    pending.checked = state.pending;
    pending.onchange = () => {state.pending = pending.checked; refresh();};
    const label = node("label");
    label.append(pending,"未完成");
    const list = node("div","road-list");
    const source = node("a","","力扣官方学习计划");
    source.href = "https://leetcode.com/studyplan/top-100-liked/";
    source.target = "_blank";
    source.rel = "noreferrer";
    const note = node("p","road-note","已索引 100 / 100 题 · 2027-01-01 核对 · ");
    note.append(source,"。点专题名查看先修和练习。站外自报按题号去重。");
    function clear() {
      state.tag = tag.value = state.level = level.value = state.query = query.value = "";
      state.pending = pending.checked = false;
      refresh();
      query.focus();
    }
    function refresh() {
      remember();
      const q = state.query.trim().toLowerCase().replace(/^#/,"").replace(/\s+/g,"-");
      const matches = questions.filter(item =>
        (!state.tag || item.tags.includes(state.tag)) && (!state.level || item.level === state.level)
        && (!state.pending || !records[item.id]) && (!q || String(item.id) === q || item.slug.includes(q)));
      count.textContent = "自报完成 " + matches.filter(p => records[p.id]).length + " / " + matches.length;
      list.replaceChildren();
      if (!matches.length) list.append(node("p","","没有匹配的题目。"),action("清除筛选",clear,"text-link"));
      for (const p of matches) {
        const line = node("div","road-problem");
        const link = node("a","","#" + p.id + "  " + p.slug.replaceAll("-"," ") + " ↗");
        link.href = "https://leetcode.com/problems/" + p.slug + "/";
        link.target = "_blank";
        link.rel = "noreferrer";
        const group = node("div","road-tags");
        for (const name of p.tags) {
          const step = all.find(t => t.name === name);
          group.append(action(name,() => {
            if (step) {
              state.topic = step.id;
              state.remaining = false;
              remember();
              render(root,step.id);
              document.getElementById("road-"+step.id).scrollIntoView({block:"nearest"});
            } else {
              state.query = query.value = "";
              state.tag = tag.value = name;
              refresh();
              tag.focus();
            }
          }));
        }
        const done = node("input");
        done.type = "checkbox";
        done.checked = !!records[p.id];
        done.setAttribute("aria-label","站外自报完成 "+p.id);
        done.onchange = () => {
          if (done.checked) records[p.id] = true;
          else delete records[p.id];
          save();
          refresh();
          (list.querySelector('[aria-label="站外自报完成 '+p.id+'"]') || pending).focus({preventScroll:true});
        };
        line.append(done,link,group,node("span","",p.level));
        list.append(line);
      }
    }
    controls.append(query,tag,level,label,action("重置",clear,"text-link"));
    section.append(head,controls,list,note);
    root.append(section);
    refresh();
  }
  return {entry,open,isRoute,course,topics,extra};
})();
