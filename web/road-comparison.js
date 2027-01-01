"use strict";

// On equal costs retain the first predecessor. Insertion order breaks heap ties.
function directedTrace(edges, start, goal, weighted) {
  if (edges.some(([, , w]) => !Number.isFinite(w) || w < 0)) {
    throw new Error("Dijkstra 需要非负权重。请把每段用时改为非负数。");
  }
  const dist = new Map([[start, 0]]), parent = new Map(), work = [], frames = [];
  let order = 0;
  const less = (a, b) => a.cost < b.cost || (a.cost === b.cost && a.order < b.order);
  function push(name, cost) {
    const item = {name, cost, order: order++};
    let i = work.length;
    while (weighted && i > 0) {
      const p = (i - 1) >> 1;
      if (!less(item, work[p])) break;
      work[i] = work[p];
      i = p;
    }
    work[i] = item;
  }
  function pop() {
    if (!weighted) return work.shift();
    const first = work[0], last = work.pop();
    if (!work.length) return first;
    let i = 0;
    while (2 * i + 1 < work.length) {
      let child = 2 * i + 1;
      if (child + 1 < work.length && less(work[child + 1], work[child])) ++child;
      if (!less(work[child], last)) break;
      work[i] = work[child];
      i = child;
    }
    work[i] = last;
    return first;
  }
  function save(at, changes) {
    frames.push({at, changes, dist: new Map(dist), parent: new Map(parent),
      frontier: work.map(({name, cost}) => name + " " + cost + (dist.get(name) < cost ? "（旧）" : ""))});
  }
  push(start, 0);
  save(null, [start + " 入队，起点记为 0"]);
  while (work.length) {
    const {name, cost} = pop();
    if (dist.get(name) !== cost) continue;
    if (name === goal) {
      save(name, ["取出目标，沿前驱还原路径"]);
      const path = [];
      let minutes = 0;
      for (let v = goal; ; ) {
        path.unshift(v);
        if (v === start) break;
        const [previous, weight] = parent.get(v);
        minutes += weight;
        v = previous;
      }
      return {frames, path, minutes, hops: path.length - 1};
    }
    const changes = [];
    for (const [u, v, weight] of edges) {
      if (u !== name) continue;
      const next = cost + (weighted ? weight : 1);
      if (dist.has(v) && dist.get(v) <= next) {
        changes.push(v + (weighted ? " 未变短，保留原前驱" : " 已发现，不再入队"));
        continue;
      }
      const old = dist.get(v) ?? "∞";
      changes.push(v + " " + old + " → " + next + "，前驱 " + u);
      dist.set(v, next);
      parent.set(v, [u, weight]);
      push(v, next);
    }
    save(name, changes.length ? changes : ["没有出边"]);
  }
  save(null, ["待处理项已空，终点不可达"]);
  return {frames, path: [], minutes: Infinity, hops: Infinity};
}

// Coordinates are fixed for the four directed roads in the lesson.
function roadFigure(edges, frame, route) {
  const places = {店:[28,80], 桥:[130,28], 仓:[130,130], 站:[268,130]};
  const svg = (tag, attrs, text) => {
    const el = document.createElementNS("http://www.w3.org/2000/svg", tag);
    for (const [key, value] of Object.entries(attrs)) el.setAttribute(key, value);
    if (text != null) el.textContent = text;
    return el;
  };
  const canvas = svg("svg", {viewBox:"0 0 300 162", role:"img",
    "aria-label":edges.map(([a,b,t]) => a+"到"+b+"用"+t+"分钟").join("，")});
  for (const [a,b,time] of edges) {
    const [x,y] = places[a], [u,v] = places[b];
    const scale = Math.hypot(u-x,v-y), dx = (u-x)/scale, dy = (v-y)/scale;
    const angle = Math.atan2(dy, dx) * 180 / Math.PI;
    const endX = u-21*dx, endY = v-21*dy;
    const best = route.some((name,i) => name === a && route[i+1] === b);
    const chosen = frame.parent.get(b)?.[0] === a;
    const ink = best || chosen ? "var(--road-ink)" : "currentColor";
    canvas.append(svg("line", {x1:x+20*dx,y1:y+20*dy,x2:endX,y2:endY,stroke:ink,
      "stroke-width":best ? 5 : chosen ? 3 : 1.4, "stroke-dasharray": chosen ? "none" : "4 3"}),
      svg("path", {d:"M 0 0 L -10 -5 L -10 5 Z",transform:"translate("+endX+" "+endY+") rotate("+angle+")",fill:ink}),
      svg("text", {x:(x+u)/2+(a==="桥" ? 17 : 0), y:(y+v)/2+(b==="仓" ? 17 : -10),
        "text-anchor":"middle",fill:"currentColor"}, time));
  }
  for (const [name,[x,y]] of Object.entries(places)) {
    const active = frame.at === name;
    canvas.append(svg("circle", {cx:x,cy:y,r:18,fill:active ? "var(--road-ink)" : "var(--surface)",
      stroke:"currentColor","stroke-width":active ? 2 : 1}),
      svg("text", {x,y:y+5,"text-anchor":"middle",fill:active ? "var(--bg)" : "currentColor"}, name));
  }
  return canvas;
}

function compareRoads(values) {
  const modal = node("dialog", "road-compare");
  modal.setAttribute("aria-label", "路段与用时的对照推演");
  const button = (title, click) => action(title, click, "route-control");
  const head = node("div", "rc-head");
  head.append(node("strong", "", "两条路，两个目标"), button("回第 5 讲", () => modal.close()));
  const scenario = node("select");
  scenario.setAttribute("aria-label", "选择路况");
  for (const title of ["本讲输入", "原例 · 直达 9 分钟", "并列 · 只把直达改成 5", "仓到站封路", "起终点同为店", "负权反例"]) {
    scenario.append(node("option", "", title));
  }
  const body = node("div", "rc-body");
  modal.append(head, scenario, body);
  document.body.append(modal);
  const leave = () => modal.close();
  window.addEventListener("popstate", leave);
  modal.onclose = () => {
    window.removeEventListener("popstate", leave);
    modal.remove();
  };

  function prepare() {
    const i = scenario.selectedIndex;
    const [direct, x, y] = i === 0 ? values : [i === 2 ? 5 : i === 5 ? -1 : 9, 2, 3];
    const goal = i === 4 ? "店" : "站";
    const edges = [["店","仓",direct],["店","桥",x],["桥","仓",y]];
    if (i !== 3) edges.push(["仓","站",1]);
    const intro = node("p", "", "从店到" + goal + "，每条单向路标注分钟数。先预测两个目标，再逐个展开顶点。");
    const start = button("核对推演", () => play());
    const predictions = ["最少路段数", "最短用时（分钟）"].map(label => {
      const field = node("label", "", label);
      const input = node("input");
      input.placeholder = "数字或不可达";
      input.maxLength = 6;
      input.oninput = () => {
        start.disabled = predictions.some(f => !/^(?:\d+|不可达)$/.test(f.input.value.trim()));
      };
      field.append(input);
      return {field,input};
    });
    start.disabled = true;
    body.replaceChildren(intro, roadFigure(edges,{parent:new Map()},[]));
    let traces;
    try {
      traces = [false,true].map(weighted => directedTrace(edges,"店",goal,weighted));
    } catch (error) {
      body.append(node("p", "rc-warning", error.message));
      return;
    }
    body.append(...predictions.map(p => p.field), start);
    function play() {
      let step = 0;
      const end = Math.max(...traces.map(t => t.frames.length)) - 1;
      const controls = node("div","rc-controls");
      const previous = button("上一步", () => draw(step-1));
      const next = button("下一步", () => draw(step+1));
      const status = node("strong");
      controls.append(button("重置", () => draw(0)), previous, status, next);
      const panels = node("div","rc-panels");
      panels.setAttribute("aria-live","polite");
      const tabs = node("div","rc-tabs");
      const labels = ["BFS · 路段","Dijkstra · 用时"];
      const switches = labels.map((text,k) => button(text, () => select(k)));
      function select(k) {
        panels.dataset.selected = String(k);
        switches.forEach((b,j) => b.setAttribute("aria-pressed", String(k === j)));
      }
      tabs.append(...switches);
      select(0);
      const explanation = node("p");
      body.replaceChildren(controls, tabs, panels, explanation,
        node("small","","实线表示前驱，实心点是本步取出的地点。相同代价保留先到的前驱，其他同样最优的路线也成立。"),
        button("重新预测",prepare));
      function draw(at) {
        step = Math.max(0, Math.min(at,end));
        status.textContent = step + " / " + end;
        previous.disabled = !step;
        next.disabled = step === end;
        panels.replaceChildren();
        traces.forEach((t,k) => {
          const frame = t.frames[Math.min(step, t.frames.length - 1)];
          const panel = node("section");
          panel.append(node("strong","",labels[k] + " · " + (frame.at || (step ? "结束" : "准备"))),
            roadFigure(edges, frame, step === end ? t.path : []),
            node("div","rc-frontier",(k ? "最小堆" : "队列") + "　" + (frame.frontier.join(" ｜ ") || "空")));
          const table = node("table");
          const row = table.insertRow();
          for (const name of ["地点", k ? "暂定分钟" : "层数", "前驱"]) row.append(node("th","",name));
          for (const name of ["店","桥","仓","站"]) {
            const r = table.insertRow();
            for (const value of [name, frame.dist.get(name) ?? "∞", frame.parent.get(name)?.[0] ?? "—"]) {
              r.insertCell().textContent = value;
            }
          }
          panel.append(table, node("p","rc-change",frame.changes.join("。")));
          if (step === end) {
            const result = t.path.length ? t.path.join(" → ") + "，" + t.hops + " 段，" + t.minutes + " 分钟" : "不可达";
            const expected = t.path.length ? String(k ? t.minutes : t.hops) : "不可达";
            const guess = predictions[k].input.value.trim();
            panel.append(node("strong","rc-result",result),
              node("p","","预测 " + guess + (guess === expected ? "，正确" : "，再看前驱发生变化的那一步")));
          }
          panels.append(panel);
        });
        explanation.textContent = step === 0 ? "两边从同一个起点出发，数字分别表示路段数与分钟数。" :
          step === end && goal !== "店" && direct === x+y ? "两条路线同为 " + (direct+1) + " 分钟，直达少一段。" :
          "BFS 按层首次发现就能固定前驱。Dijkstra 比较总分钟数，找到更短的走法时重写前驱，旧堆项失效。";
      }
      draw(0);
      next.focus();
    }
  }
  scenario.onchange = prepare;
  prepare();
  modal.showModal();
}

if (typeof module !== "undefined") module.exports = {directedTrace};
