"use strict";

// Each model generates complete immutable-by-convention frames. Seeking never
// mutates a previous queue, packet buffer or transaction snapshot.
globalThis.systemStudio = (() => {
  const sessions = new Map();
  const lesson = id => "知识体系补全/系统推演/" + id + ".md";
  const open = id => switchTab("systems", true, id);

  function requireValue(ok, message) {
    if (!ok) throw Error(message);
  }
  function integer(text, max, field, min = 1) {
    const n = Number(text);
    requireValue(/^[0-9]+$/.test(text) && n >= min && n <= max,
      field + "应为 " + min + " 到 " + max + " 的整数。");
    return n;
  }
  function split(text) {
    return text.split(/[,，]/).map(s => s.trim());
  }
  function quiz(ask, answer, other, why) {
    const choices = [...new Set([answer, ...other])];
    choices.sort((a,b) => typeof a === "number" ? a-b : a.localeCompare(b, "en"));
    return {ask, answer: String(answer), choices: choices.map(String), why};
  }
  function mean(values) {
    return Number((values.reduce((a,b) => a+b,0) / values.length).toFixed(2));
  }

  function roundRobin([jobs, slice]) {
    const bursts = split(jobs).map(s => integer(s, 12, "CPU 需求"));
    requireValue(bursts.length <= 5, "最多同时模拟 5 个任务。");
    const q = integer(slice, 12, "时间片");
    const queue = bursts.map((_,i) => "ABCDE"[i]);
    const rows = queue.map((job,i) => ({job, left: bursts[i], first:null, finish:null}));
    const frames = [], tape = [];
    const total = bursts.reduce((sum, n)=>sum+n, 0);
    let time = 0;
    function save(note) {
      const next = rows.find(r => r.job === queue[0]);
      const used = next ? Math.min(q, next.left) : 0;
      const end = time + used;
      frames.push({note, time, q, total, tape:tape.slice(), queue:queue.slice(), rows:rows.map(r=>({...r})),
        quiz: next && quiz("下一棒 " + next.job + " 跑到几毫秒？", end,
          [time, end+1, Math.max(time,end-1)],
          "剩余 " + next.left + " ms，时间片 " + q + " ms，取较小值。从 " + time + " 再走 " + used + " ms。")});
    }
    save("单核，所有任务在 0 ms 就绪，按输入顺序排队。忽略切换开销和阻塞。");
    while (queue.length) {
      const job = queue.shift();
      const row = rows.find(r=>r.job===job);
      const start = time;
      row.first ??= start;
      const used = Math.min(q,row.left);
      time += used;
      row.left -= used;
      if (row.left) queue.push(job);
      else row.finish = time;
      tape.push({job,start,end:time});
      save(job + " 运行 [" + start + ", " + time + ")，" +
        (row.left ? "还需 " + row.left + " ms，排到队尾。" : "已完成，不再入队。"));
    }
    const first = rows.map(r=>r.first), finish = rows.map(r=>r.finish);
    return {frames, result: {first,finish},
      setup: "需求 "+bursts.join(" / ")+" ms　·　时间片 "+q+" ms",
      summary: "平均响应 " + mean(first) + " ms，平均周转 " + mean(finish) + " ms。",
      challenge: bursts.length > 1 ?
        "对比时间片为 1 和 12 ms 时，最后一项何时首次运行。" :
        "增加第二个任务，把时间片改成 1 ms，比较两个任务何时首次运行。"};
  }

  function receive([baseText, packets]) {
    const base = integer(baseText, 9999, "起始序号",0);
    const segments = split(packets).map(token=>{
      const pair = token.match(/^(\d+)\s*\+\s*(\d+)$/);
      requireValue(pair, "每段用起始序号 + 长度表示，例如 100+3,106+2。");
      const seq = integer(pair[1], base+23, "段首序号",base);
      const len = integer(pair[2], 24, "段长");
      requireValue(seq + len <= base + 24, "本次最多展示从起始序号算起的 24 字节。");
      return [seq,seq+len];
    });
    requireValue(segments.length<=12, "最多填 12 个到达段。");
    const end = Math.max(...segments.map(r=>r[1]));
    const frames = [], seen = new Set();
    let ack = base;
    function save(note, range) {
      frames.push({note,range,base,end,ack,received:[...seen],pending:seen.size-(ack-base)});
    }
    save("ACK 是接收方下一个需要的字节序号。先到的乱序字节暂存，重复字节只算一次。",null);
    for (const [l,r] of segments) {
      const before = ack, count = seen.size;
      for (let i=l; i<r; i++) seen.add(i);
      while (seen.has(ack)) ack++;
      const note = "到达 [" + l + ", " + r + ")，新增 " + (seen.size-count) + " 字节。" +
        (ack===before ? "仍缺序号 " + ack + "，累计确认不变。" :
          "从 " + before + " 起已有连续的 " + (ack-before) + " 字节，ACK 前进到 " + ack + "。");
      frames.at(-1).quiz = quiz("收到 [" + l + ", " + r + ") 后，累计 ACK 是多少？",
        ack,[before,r,ack-1,ack+1].filter(x=>x>=base),note);
      save(note,[l,r]);
    }
    return {frames, result:frames.slice(1).map(s=>s.ack),
      setup:"起始序号 "+base+"　·　到达 "+segments.map(([l,r])=>l+"+"+(r-l)).join(" → "),
      summary: "最终 ACK " + ack + "，连续前缀 " + (ack-base) + " 字节，仍缓存 " + frames.at(-1).pending + " 字节。",
      challenge:segments.length > 1 ? "交换前两段的到达顺序，观察中间 ACK 和最终 ACK。" :
        "把这一段再发一次。收到的字节数和累计 ACK 会变吗？"};
  }

  function duty([order, policy]) {
    const sequence = order.replace(/\s/g,"").toUpperCase();
    requireValue(/^[AB]{4}$/.test(sequence) && sequence.split("A").length===3,
      "顺序应包含两个 A 和两个 B。每人第一次读取，第二次尝试提交。");
    requireValue(["snapshot","guard"].includes(policy), "请选择有效的提交规则。");
    const frames = [];
    const rows = ["A","B"].map(job=>({job,on:true,read:null,status:"尚未读取"}));
    function save(note,active) {
      frames.push({note,active,rows:rows.map(r=>({...r})),count:rows.filter(r=>r.on).length});
    }
    save("值班表中 A 和 B 都在岗。每人只有读到同伴仍在岗，才申请离岗。至少要留一人。",null);
    for (const job of sequence) {
      const self = rows.find(r=>r.job===job), other=rows.find(r=>r.job!==job);
      const reading = self.read===null;
      let note;
      if (reading) {
        self.read=other.on;
        self.status=other.on?"准备离岗":"打算留岗";
        note=job+" 读取时，"+other.job+(other.on?" 在岗，暂时允许离岗。":" 已离岗，决定留下。");
      } else if (!self.read) {
        self.status="留岗";
        note=job+" 已经读到同伴离岗，没有发起更新。";
      } else if (policy==="guard" && !other.on) {
        self.status="未通过重检";
        note=job+" 在同一个受保护的步骤内重检，发现同伴已离岗，取消本次更新。";
      } else {
        self.on=false;
        self.status="离岗已提交";
        note=job+" 提交离岗。" + (other.on ? other.job+" 仍在岗。" :
          "依据的是旧快照，两人写了不同的行，最终无人值班。");
      }
      frames.at(-1).quiz=reading ?
        quiz(job+" 此时读到同伴在岗吗？",self.read?"在岗":"已离岗",["在岗","已离岗"],note) :
        quiz(job+" 这次能离岗吗？",self.on?"不能":"能",["能","不能"],note);
      save(note,job);
    }
    const result=rows.filter(r=>r.on).map(r=>r.job);
    return {frames,result,
      setup:"顺序 "+sequence.split("").join(" → ")+"　·　"+(policy==="guard"?"提交时原子重检":"只按快照决定"),
      summary:result.length ? "仍在岗的人员为 "+result.join("、")+"，满足约束。" : "无人值班，出现写偏差。",
      challenge:"保留执行顺序，只改变提交规则。再试试让一人先读完并提交。"};
  }

  const models = [
    {id:"os",unit:"M13",course:"操作系统",title:"时间片轮转",origin:"进程隔离与调度时间.md",
      question:"时间片变短了，谁能更早拿到 CPU？谁反而更晚完成？",
      fields:[["各任务 CPU 需求（ms）","1–5 项，单项 1–12，用逗号分隔"],["时间片（ms）","填 1–12 的整数"]],
      presets:[["轮流运行","6, 2, 2","2"],["长时间片","6, 2, 2","6"],["短任务在前","2, 2, 6","2"]],
      rule:"取队首，运行到完成或时间片结束。没完成就排回队尾。",simulate:roundRobin,draw:drawCPU},
    {id:"net",unit:"M15",course:"计算机网络",title:"TCP 累计确认",origin:"序号确认与滑动窗口.md",
      question:"先到的高序号字节，为什么还不能把累计 ACK 往前推？",
      fields:[["起始序号","0–9999"],["按到达顺序填写各段","序号 + 长度。最多 12 段，覆盖前 24 字节以内"]],
      presets:[["乱序补洞","100","100+3,106+2,103+3"],["重传重叠","100","100+4,100+4,102+4"],["开头缺失","0","2+3,1+1"]],
      rule:"按字节编号，ACK 指向第一个缺口。忽略序号回绕、SYN、FIN 和确认计时。",simulate:receive,draw:drawTCP},
    {id:"db",unit:"M16",course:"数据库",title:"事务写偏差",origin:"事务隔离与写偏差.md",
      question:"两笔事务修改不同的行，为什么仍然可能违反同一条业务约束？",
      fields:[["操作顺序","每人出现两次，先读再尝试提交"],["提交规则","第二种规则将重检和更新放入同一临界区",
        [["snapshot","只按快照决定"],["guard","提交时原子重检"]]]],
      presets:[["交错执行","ABAB","snapshot"],["依次执行","AABB","snapshot"],["原子重检","ABAB","guard"]],
      rule:"这是两人值班模型。对比仅检查写入同一行的冲突和原子重检，不模拟具体数据库的锁实现。",simulate:duty,draw:drawDuty}
  ];
  for (const m of models) {
    m.run = raw => {
      requireValue(Array.isArray(raw) && raw.length===m.fields.length &&
        raw.every(v=>typeof v==="string" && v.length<=200), "请按示例输入，每个字段至多 200 字。");
      return m.simulate(raw.map(v=>v.trim()));
    };
  }

  function drawCPU(panel, frame) {
    panel.append(node("b","","就绪队列　"+(frame.queue.join(" → ") || "空")),
      node("small","","运行轨迹 · 每格 1 ms，竖线标出本次调度的起点"));
    const tape = node("div","sys-tape");
    tape.setAttribute("role","img");
    tape.setAttribute("aria-label",frame.tape.map(s=>s.job+" 从 "+s.start+" 到 "+s.end+" 毫秒").join("，") || "尚未运行");
    let segment = 0;
    for (let t=0; t<frame.total; t++) {
      if (t===frame.tape[segment]?.end) segment++;
      const slice=frame.tape[segment];
      const cell=node("span",slice?"sys-"+slice.job:"",slice?.job || "·");
      if (t===slice?.start) cell.classList.add("sys-start");
      cell.title=t+"–"+(t+1)+" ms";
      tape.append(cell);
    }
    const table=node("table","sys-process");
    table.append(node("caption","","任务时刻表（ms）"));
    const header=table.createTHead().insertRow();
    for (const label of ["任务","还需","首次运行","完成"]) header.append(node("th","",label));
    const body=table.createTBody();
    for (const r of frame.rows) {
      const tr=body.insertRow();
      tr.append(node("th","",r.job));
      for (const value of [r.left,r.first,r.finish]) tr.insertCell().textContent=value??"—";
    }
    panel.append(tape,table);
  }

  function drawTCP(panel, frame) {
    panel.append(node("b","","累计 ACK "+frame.ack+"　·　乱序缓存 "+frame.pending+" 字节"),
      node("small","","按序号排列 · 每格一个字节，粗边框标出本次到达范围"));
    const cells=node("div","sys-bytes");
    for (let i=frame.base; i<frame.end; i++) {
      const [cls,label] = i<frame.ack ? ["sys-B","已确认"] :
        frame.received.includes(i) ? ["sys-C","缓冲"] : ["",i===frame.ack?"等待":"未到"];
      const cell=node("span",cls,String(i));
      if (frame.range && frame.range[0]<=i && i<frame.range[1]) cell.classList.add("sys-range");
      cell.append(node("small","",label));
      cells.append(cell);
    }
    panel.append(cells);
  }

  function drawDuty(panel, frame) {
    const title = frame.count ? "约束满足" : "违反约束";
    panel.append(node("b",frame.count?"":"sys-warn","当前在岗 "+frame.count+" 人　·　"+title),
      node("small","","行状态取自最新提交，读到的同伴状态保留在各自事务里。"));
    const lanes=node("div","sys-lanes");
    for (const row of frame.rows) {
      const lane=node("div",frame.active===row.job?"sys-range":"");
      lane.append(node("b","",row.job+(frame.active===row.job?" · 本步":"")),
        node("span",row.on?"sys-B":"sys-A",row.on?"在岗":"已离岗"),
        node("small","","读到同伴"),
        node("b","",row.read===null?"—":row.read?"在岗":"已离岗"),node("span","",row.status));
      lanes.append(lane);
    }
    panel.append(lanes);
  }

  function show(id) {
    const model=models.find(m=>m.id===id) || models[0];
    const state=sessions.get(model.id) || {values:model.presets[0].slice(1),cursor:0};
    sessions.set(model.id,state);
    let run=model.run(state.values);
    const root=document.getElementById("content");
    root.className="alg-page";
    const page=node("div","alg-studio sys-page");
    page.dataset.topic=model.id;
    root.replaceChildren(page);
    const tabs=node("div","alg-tabs");
    tabs.setAttribute("role","group");
    tabs.setAttribute("aria-label","选择系统推演");
    for (const item of models) {
      const tab=action("",()=>{if (item!==model) open(item.id);},"alg-tab");
      tab.dataset.topic=item.id;
      tab.setAttribute("aria-pressed",item===model);
      tab.append(node("span","",item.unit),node("strong","",item.course));
      tabs.append(tab);
    }
    const head=node("div","alg-title");
    head.append(node("h1","",model.title),
      action("手算讲义",()=>loadDoc(lesson(model.id)),"alg-read"),
      action("做独立题",()=>loadDoc(lesson(model.id),false,"practice"),"alg-read"),
      action("知识地图",()=>knowledgeMap.open(model.unit),"alg-read"));
    const options=node("div","alg-options");
    const presets=model.presets.map(([label,...values])=>action(label,()=>apply(values)));
    const form=node("form","alg-data sys-settings");
    form.hidden=true;
    form.id="sys-inputs";
    form.autocomplete="off";
    const edit=action("自定参数",()=>{
      form.hidden=!form.hidden;
      edit.setAttribute("aria-expanded",!form.hidden);
      edit.textContent=form.hidden?"自定参数":"收起参数";
      if (!form.hidden) fields[0].focus();
      else {
        error.textContent="";
        fields.forEach((f,i)=>{f.value=state.values[i];});
      }
    },"alg-edit");
    edit.setAttribute("aria-controls",form.id);
    edit.setAttribute("aria-expanded","false");
    options.append(...presets,edit);
    const fields=model.fields.map(([name,hint,options],i)=>{
      const label=node("label","",name);
      const field=node(options?"select":"input");
      if (options) {
        for (const [value,name] of options) field.add(new Option(name,value));
      } else field.maxLength=200;
      field.value=state.values[i];
      field.spellcheck=false;
      const example=node("small","",hint);
      example.id="sys-example-"+i;
      field.setAttribute("aria-describedby",example.id);
      label.append(field,example);
      form.append(label);
      return field;
    });
    const error=node("div","alg-error");
    error.setAttribute("role","alert");
    form.append(node("button","alg-main","应用参数"));
    form.onsubmit=event=>{
      event.preventDefault();
      apply(fields.map(f=>f.value));
    };
    function apply(values) {
      try {
        run=model.run(values);
      } catch(e) {
        error.textContent=e.message+" 图中仍是上次有效的参数。";
        return;
      }
      error.textContent="";
      state.values=values;
      fields.forEach((f,i)=>{f.value=values[i];});
      move(0);
    }
    const setup=node("div","sys-setup");
    const tools=node("div","alg-tools");
    const previous=action("上一步",()=>move(state.cursor-1));
    const next=action("下一步",()=>move(state.cursor+1),"alg-main");
    const slider=node("input","alg-seek");
    slider.type="range";
    slider.setAttribute("aria-label","推演步骤");
    slider.min=0;
    slider.oninput=()=>move(Number(slider.value));
    const count=node("span","alg-count");
    tools.append(previous,next,action("重置",()=>move(0)),slider,count);
    const status=node("div","alg-status");
    status.setAttribute("role","status");
    const panels=node("div","alg-panels");
    const panel=node("div","sys-visual"), prediction=node("div","sys-predict alg-source");
    panels.append(panel,prediction);
    page.append(tabs,head,node("p","alg-question",model.question),options,form,error,setup,tools,status,panels);
    function move(index) {
      const max=run.frames.length-1;
      state.cursor=index;
      setup.textContent=run.setup;
      previous.disabled=index===0;
      next.disabled=index===max;
      slider.max=max;
      slider.value=index;
      slider.setAttribute("aria-valuetext","第 "+index+" 步，共 "+max+" 步");
      count.textContent=index+" / "+max;
      presets.forEach((p,i)=>p.setAttribute("aria-pressed",
        state.values.every((v,j)=>v===model.presets[i][j+1])));
      const frame=run.frames[index];
      status.replaceChildren(node("span","alg-index",model.id==="os"?frame.time+" ms":"第 "+index+" 步"),
        node("span","",frame.note));
      panel.replaceChildren();
      model.draw(panel,frame);
      prediction.replaceChildren();
      const q=frame.quiz;
      if (q) {
        const choices=node("div","alg-choices");
        choices.setAttribute("role","group");
        choices.setAttribute("aria-label",q.ask);
        const remedial=action("从错例补读",()=>loadDoc("知识体系补全/从错例补读.md",false,model.id),"alg-read");
        remedial.hidden=true;
        const feedback=node("p");
        feedback.setAttribute("role","status");
        for (const choice of q.choices) {
          const button=action(choice,()=>{
            const ok=choice===q.answer;
            for (const b of choices.children) b.setAttribute("aria-pressed",b===button);
            remedial.hidden=ok;
            feedback.className=ok?"alg-tag":"sys-warn";
            feedback.textContent=(ok?"判断正确。":"再想一下，应为 "+q.answer+"。")+q.why;
          });
          button.setAttribute("aria-pressed","false");
          choices.append(button);
        }
        prediction.append(node("b","alg-tag","先预测下一步"),node("strong","",q.ask),choices,feedback,remedial);
      } else {
        prediction.append(node("b","alg-tag","推演结束"),node("strong","",run.summary),
          node("p","",run.challenge),action("换一道独立题",()=>loadDoc(lesson(model.id),false,"practice")));
      }
      prediction.append(node("small","",model.rule));
    }
    move(state.cursor);
    tabs.querySelector("[aria-pressed=true]").focus({preventScroll:true});
  }

  function mountLesson(heading,path) {
    const model=models.find(m=>path===lesson(m.id) || (path.startsWith("topics/") && path.endsWith("/"+m.origin)));
    if (!model) return;
    const links=node("div","alg-links");
    links.append(action("推演"+model.title,()=>open(model.id),"alg-launch"),
      path===lesson(model.id) ? action("回到知识地图",()=>knowledgeMap.open(model.unit)) :
        action("配套练习",()=>loadDoc(lesson(model.id),false,"practice")));
    heading.after(links);
  }
  function addTraces(slot,unit) {
    const model=models.find(m=>m.unit===unit);
    if (!model) return;
    const links=node("div","alg-links");
    links.append(node("span","","系统推演"),action(model.title,()=>open(model.id)));
    slot.append(links);
  }
  return {show,open,models,mountLesson,addTraces};
})();
