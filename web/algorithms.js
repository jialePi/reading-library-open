"use strict";

// Keep custom examples and playheads in this page only. A trace is a worked
// example, never evidence of a completed exercise.
const algorithmStudio = (() => {
  const models = globalThis.algorithmModels;
  const topics = {
    window: ["滑动窗口","最短达标区间","M03","W3"],
    list: ["链表","原地反转","M02","M01"],
    tree: ["二叉树","递归求深度","M02"],
    graph: ["图与 BFS","最短路径","M02","G3"],
    dp: ["动态规划","最少硬币","M03","G3"],
    prefix: ["前缀和","半开区间求和","M02","W3"],
    stack: ["单调栈","下一个更大值","M02"],
    backtrack: ["回溯","枚举所有子集","M02","G3"]
  };
  const related = {
    "前缀和与区间边界.md":"prefix", "子集和回溯与安全剪枝-双语.md":"backtrack", "序列操作与容器选择.md":"list",
    "Intermediate-C-链表删除与链接所有权-双语.md":"list",
    "搜索树删除与旋转.md":"tree", "广度优先搜索与最短边数.md":"graph",
    "动态规划的状态与依赖顺序.md":"dp"
  };
  const sessions = new Map();
  const lesson = id => "知识体系补全/算法推演/" + id + ".md";
  function open(id, from) {
    if (from) sessions.set(id, {...sessions.get(id),from});
    const viaRoute=window.algorithmRoadmap?.isRoute();
    switchTab("algorithms", true, id);
    if (viaRoute) {
      history.replaceState({...history.state,fromRoadmap:true},"");
      addReturn();
    }
  }
  const el = (tag,cls,text) => {
    const item = document.createElement(tag);
    if (cls) item.className = cls;
    if (text != null) item.textContent = text;
    return item;
  };
  function button(label,func,cls="") {
    const btn = el("button",cls,label);
    btn.type = "button";
    btn.onclick = func;
    return btn;
  }

  function attach(root, selection, navigate) {
    const model = models.find(m=>m.id===selection) || models[0];
    const id = model.id;
    // Seeing the worked code affects a later submission, never the act of browsing.
    window.lessonLab?.reference(id);
    const [name,subject,course] = topics[id];
    const {values = model.presets[0].values, at = 0, from = course, returnTask} = sessions.get(id) || {};
    let cursor = at, run = model.run(values), timer = null;
    let sample = values.slice(), selectedLine;
    const lessonLink = (label,anchor) => button(label,()=>loadDoc(lesson(id),false,anchor),"alg-read");
    const wrap = el("div","alg-studio");
    wrap.dataset.topic = id;
    root.replaceChildren(wrap);
    const tabs = el("div","alg-tabs");
    tabs.setAttribute("role","group");
    tabs.setAttribute("aria-label","选择算法");
    for (const [index,item] of models.entries()) {
      const tab = button("",()=> {
        if (item.id===id) return;
        stop();
        navigate(item.id);
        document.querySelector(".alg-tab[aria-pressed=true]")?.focus({preventScroll:true});
      },"alg-tab");
      tab.dataset.topic = item.id;
      tab.setAttribute("aria-pressed",String(id===item.id));
      tab.append(el("span","",String(index+1).padStart(2,"0")),el("strong","",topics[item.id][0]));
      tabs.append(tab);
    }
    const title = el("div","alg-title");
    title.append(el("h1","",subject));
    if (typeof loadDoc === "function") {
      title.append(lessonLink("读讲义"),lessonLink("独立题","practice"),
        button("课程地图",()=>knowledgeMap.open(from),"alg-read"));
      if (window.lessonLab?.title(returnTask || id)) title.append(button(returnTask ? "回去写代码" : "写代码",()=>{
        window.lessonLab.open(returnTask || id);
      },"alg-read"));
    }
    title.append(button("区间混练", () => { stop(); intervalDrill.open(); }, "alg-read"));
    const share = button("复制推演链接", () => {
      stop();
      localPlaces.trace(model, sample, cursor);
    }, "alg-read");
    title.append(share);
    const question = el("p","alg-question",model.question);
    const form = el("form","alg-data");
    const inputs = model.fields.map((field,i)=>{
      const label = el("label");
      const input = el("input");
      input.value = values[i];
      input.name = "field"+i;
      input.spellcheck = false;
      input.autocomplete = "off";
      input.setAttribute("aria-describedby","alg-example-"+i);
      const hint = el("small","",field.hint);
      hint.id="alg-example-"+i;
      label.append(el("span","",field.label),input,hint);
      form.append(label);
      return input;
    });
    const submit = el("button","alg-main","开始推演");
    submit.type="submit";
    form.append(submit);
    const options = el("div","alg-options");
    const custom = button("修改输入",()=>{
      stop();
      showForm(form.hidden);
      if (!form.hidden) inputs[0].focus();
    },"alg-edit");
    form.id="alg-inputs";
    custom.setAttribute("aria-controls",form.id);
    const error = el("div","alg-error");
    error.setAttribute("role","alert");
    function showForm(visible) {
      form.hidden=!visible;
      custom.setAttribute("aria-expanded",String(visible));
      custom.textContent=visible ? "收起输入" : "修改输入";
      if (!visible) {
        error.textContent="";
        inputs.forEach((input,i)=>{input.value=sample[i];});
      }
    }
    const presets = model.presets.map(p=>button(p.label,()=>start(p.values),"alg-preset"));
    const picker=el("select","alg-picker");
    picker.setAttribute("aria-label","切换示例");
    model.presets.forEach((p,i)=>picker.add(new Option("示例 · "+p.label,i)));
    const own=new Option("自定义输入","custom");
    own.disabled=true;
    picker.add(own);
    picker.onchange=()=>start(model.presets[picker.selectedIndex].values);
    options.append(...presets,picker,custom);
    showForm(false);
    form.onsubmit=event=>{
      event.preventDefault();
      start(inputs.map(input=>input.value));
    };
    const tools=el("div","alg-tools");
    const play=button("播放",togglePlay,"alg-play");
    const prev=button("上一步",()=>move(cursor-1));
    const next=button("下一步",()=>move(cursor+1),"alg-main");
    const reset=button("重置",()=>move(0));
    const count=el("output","alg-count");
    const seek=el("input","alg-seek");
    seek.type="range";
    seek.min=0;
    seek.setAttribute("aria-label","推演进度");
    seek.oninput=()=>move(seek.valueAsNumber);
    const speed=el("select","alg-speed");
    speed.setAttribute("aria-label","播放速度");
    for (const x of [.5,1,2]) speed.add(new Option(x+"×",x,false,x===1));
    speed.onchange=()=>{ if(timer!=null) { clearTimeout(timer); schedule(); } };
    tools.append(prev,next,reset,seek,count,play,speed);
    const pauseLabel=el("label","alg-hold");
    const pause=el("input");
    pause.type="checkbox";
    pause.onchange=()=>{
      if (pause.checked) panels.before(quiz);
      else panels.after(quiz);
      if (pause.checked && run.steps[cursor].quiz) stop();
      else updatePrompt();
    };
    pauseLabel.append(pause,"遇到预测题暂停");
    const panels=el("div","alg-panels");
    const figure=el("div","alg-visual");
    const board=el("div","alg-board");
    const info=el("div","alg-values");
    const status=el("div","alg-status");
    status.setAttribute("aria-live","polite");
    const stepBadge=el("span","alg-index");
    const note=el("span");
    const currentCode=el("code","alg-snippet");
    status.append(stepBadge,note,currentCode);
    const inputSummary=el("div","alg-summary");
    const quiz=el("div","alg-quiz");
    const code=el("div","alg-source");
    const codeTitle=el("div","alg-caption");
    codeTitle.append(el("strong","","Python"),el("span","","点行号定位，再点看下一次"));
    const listing=el("div","alg-lines");
    const lines=model.code.map((text,i)=>{
      const btn=button("",()=>{
        const hits=visits(i+1);
        move(hits.find(k=>k>cursor)??hits[0],i+1);
        btn.focus({preventScroll:true});
      },"alg-line");
      btn.dataset.line=i+1;
      btn.append(el("span","",i+1),el("code","",text));
      listing.append(btn);
      return btn;
    });
    code.append(codeTitle,listing);
    figure.append(inputSummary,board,info);
    panels.append(figure,code);
    const result=el("div","alg-result");
    const footer=el("p","alg-footer","每步显示这一组语句执行后的状态。输入仅留在本页，预测和回放不计入验收。");
    wrap.append(tabs,title,question,options,form,error,tools);
    if (id==="window") wrap.append(pauseLabel);
    wrap.append(status,panels,quiz,result,footer);
    function indexLines() {
      const index = model.code.map(()=>[]);
      run.steps.forEach((s,i)=>{
        for (const line of new Set(s.lines ?? [s.line])) index[line-1].push(i);
      });
      return index;
    }
    let hitsByLine=indexLines();
    const visits=line=>hitsByLine[line-1];
    function start(raw) {
      stop();
      let updated;
      try { updated=model.run(raw); }
      catch (err) {
        error.textContent=err.message+"　下方保留上一次有效推演。";
        return;
      }
      const wasEditing=!form.hidden;
      run=updated;
      hitsByLine=indexLines();
      sample=raw.slice();
      showForm(false);
      move(0);
      if (wasEditing) custom.focus({preventScroll:true});
    }
    function holding() {
      return pause.checked && !!run.steps[cursor].quiz && timer==null;
    }
    function updatePrompt() {
      const resume=quiz.querySelector(".alg-resume");
      if (resume) {
        resume.hidden=!holding();
        resume.textContent=quiz.querySelector(".alg-feedback").textContent?"继续":"跳过";
      }
      const replay=cursor===run.steps.length-1 && cursor>0;
      play.textContent=timer!=null?"暂停":holding()?"去作答":replay?"重播":"播放";
    }
    function stop() {
      clearTimeout(timer);
      timer=null;
      updatePrompt();
    }
    function togglePlay() {
      if (timer!=null) return stop();
      if (cursor===run.steps.length-1) move(0);
      if (holding()) {
        quiz.querySelector(".alg-choices button")?.focus();
        return;
      }
      if (cursor<run.steps.length-1) schedule();
    }
    function schedule() {
      timer=setTimeout(()=>{
        if (!wrap.isConnected || document.hidden) return stop();
        render(cursor+1);
        if (cursor===run.steps.length-1 || (pause.checked && run.steps[cursor].quiz)) {
          stop();
          if (holding() && document.activeElement===play) {
            quiz.querySelector(".alg-choices button")?.focus({preventScroll:true});
          }
          return;
        }
        schedule();
      },1150/Number(speed.value));
      updatePrompt();
    }
    function move(i,line) {
      render(i,line);
      stop();
    }
    function predict(q) {
      quiz.replaceChildren();
      quiz.hidden=!q;
      if (!q) return;
      const guesses=el("div","alg-choices"), feedback=el("span","alg-feedback");
      feedback.setAttribute("role","status");
      const buttons=q.choices.map((text,i)=>button(text,()=>{
        stop();
        buttons.forEach((btn,k)=>btn.setAttribute("aria-pressed",String(k===i)));
        feedback.dataset.ok=i===q.correct;
        feedback.textContent=(i===q.correct?"预测正确。":"再想一想。")+q.why;
        updatePrompt();
      }));
      guesses.append(...buttons);
      quiz.append(el("span","alg-tag","预测下一步"),el("strong","",q.ask),guesses,feedback);
      if (id==="window") {
        const resume=button("跳过",event=>{
          if (timer!=null || event.detail>1) return;
          if (!holding() || !resume.isConnected) return;
          play.focus({preventScroll:true});
          schedule();
        },"alg-resume");
        resume.hidden=true;
        quiz.append(resume);
      }
    }
    function draw() {
      const s=run.steps[cursor];
      const description=[s.note,...Object.entries(s.vars).map(([k,v])=>k+" "+v)].join("。");
      algorithmFigures.render(id,board,s.view,description);
    }
    function render(index,line) {
      cursor=Math.max(0,Math.min(index,run.steps.length-1));
      const s=run.steps[cursor];
      selectedLine=line??s.line;
      sessions.set(id,{values:sample,at:cursor,from,returnTask});
      const end=cursor===run.steps.length-1;
      seek.max=run.steps.length-1;
      seek.value=cursor;
      count.textContent=(cursor+1)+" / "+run.steps.length;
      seek.setAttribute("aria-valuetext","第 "+(cursor+1)+" 步，共 "+run.steps.length+" 步");
      prev.disabled=cursor===0;
      next.disabled=end;
      play.disabled=run.steps.length===1;
      inputSummary.textContent=sample.map((v,i)=>model.fields[i].label+"  "+(v.trim()||"[]")).join("　·　");
      presets.forEach((btn,i)=>btn.setAttribute("aria-pressed",String(model.presets[i].values.every((v,j)=>sample[j]===v))));
      picker.value=presets.findIndex(b=>b.getAttribute("aria-pressed")==="true");
      if (picker.selectedIndex<0) picker.value="custom";
      share.textContent = picker.value === "custom" ? "仅复制入口（不含输入）" : "复制推演链接";
      const hits=visits(selectedLine);
      const position=hits.indexOf(cursor)+1;
      stepBadge.textContent="第 "+selectedLine+" 行"+(hits.length>1?" · "+position+"/"+hits.length:"");
      currentCode.textContent=model.code[selectedLine-1].trim();
      note.textContent=s.note;
      draw();
      info.replaceChildren();
      for (const [key,value] of Object.entries(s.vars)) {
        const pair=el("span");
        pair.append(el("small","",key),el("b","",String(value)));
        info.append(pair);
      }
      lines.forEach((btn,i)=>{
        const hits=visits(i+1);
        btn.disabled=!hits.length;
        btn.setAttribute("aria-label","第 "+(i+1)+" 行 "+model.code[i].trim()+(hits.length?"，共执行 "+hits.length+" 次":"，本例未执行"));
        if (i+1===selectedLine) btn.setAttribute("aria-current","step");
        else btn.removeAttribute("aria-current");
      });
      const current=lines[selectedLine-1];
      if (current && listing.scrollHeight>listing.clientHeight) {
        const top=current.offsetTop;
        if (top<listing.scrollTop || top+current.offsetHeight>listing.scrollTop+listing.clientHeight) {
          listing.scrollTop=top-listing.clientHeight/2+current.offsetHeight/2;
        }
      }
      predict(s.quiz);
      result.hidden=!end;
      if (end) {
        result.replaceChildren(el("span","alg-tag","最终结果"),el("strong","",JSON.stringify(run.result)));
        if (typeof loadDoc === "function") result.append(lessonLink("换一道独立题","practice"));
      }
    }
    move(at);
    const resize = new ResizeObserver(draw);
    resize.observe(board);
    return ()=>{stop();resize.disconnect();};
  }

  let dispose;
  function close() {
    dispose?.();
    dispose=null;
  }
  function addReturn() {
    const title=document.querySelector(".alg-title");
    title?.append(button("返回原专题",()=>history.back(),"alg-read"));
  }
  function show(id) {
    close();
    const content=document.getElementById("content");
    content.className="alg-page";
    dispose=attach(content,id,open);
    if (history.state?.fromRoadmap) addReturn();
  }

  function mountLesson(heading,path) {
    const match=path.match(/^知识体系补全\/算法推演\/(\w+)\.md$/);
    const id=match?.[1] || (path.startsWith("topics/") && related[path.split("/").at(-1)]);
    if (!topics[id]) return;
    const tools=el("div","alg-links");
    tools.append(button("推演"+topics[id][0],()=>open(id),"alg-launch"));
    if (id==="prefix") tools.append(button("对照滑动窗口",()=>open("window")));
    if (match) tools.append(button("回到课程地图",()=>knowledgeMap.open(topics[id][2])));
    else tools.append(button("配套练习",()=>loadDoc(lesson(id),false,"practice")));
    heading.after(tools);
    if (match && id==="list") {
      const choices=el("nav","alg-links");
      choices.setAttribute("aria-label","选择本次练习时长");
      for (const [minutes,anchor] of [[10,"画出第一步"],[25,"核对重复值"],[45,"独立题"]]) {
        choices.append(button(minutes+" 分钟",()=>loadDoc(path,false,anchor)));
      }
      tools.after(choices);
      const repeat=models.find(m=>m.id===id).presets.find(p=>p.label==="重复值");
      const jump=el("div","alg-links");
      jump.append(button("推演重复值",()=>{
        sessions.set(id,{values:repeat.values.slice(),at:0});
        open(id);
      }));
      heading.parentElement.querySelector("#核对重复值")?.after(jump);
    }
  }

  function addTraces(slot,unit) {
    const items=models.filter(m=>unit==="M02"||topics[m.id].slice(2).includes(unit));
    if (!items.length) return;
    const group=el("div","alg-links");
    group.append(el("span","","算法推演"));
    for (const item of items) group.append(button(topics[item.id][0],()=>open(item.id,unit)));
    slot.append(group);
  }
  function replay(id, values, returnTask) {
    const model = models.find(m => m.id === id);
    const input = values.slice(0, model.fields.length);
    model.run(input); // check before replacing the last working example
    sessions.set(id, {...sessions.get(id), values:input, at:0, returnTask});
    open(id);
  }
  function locate(id, preset, at) {
    sessions.set(id, {values:preset.values.slice(), at});
  }
  return {show,close,open,attach,replay,locate,mountLesson,addTraces,units: id => topics[id]?.slice(2) || []};
})();
if (window.knowledgeMap) window.knowledgeMap.addTraces=algorithmStudio.addTraces;
