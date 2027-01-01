"use strict";

// These drawings consume immutable model snapshots. Seeking backwards never needs
// to undo a pointer change or replay a traversal. All learner values are text.
const algorithmFigures = (() => {
  const ns = "http://www.w3.org/2000/svg";
  function svg(tag, attrs = {}, value) {
    const element = document.createElementNS(ns, tag);
    for (const [key, attr] of Object.entries(attrs)) element.setAttribute(key, attr);
    if (value != null) element.textContent = value;
    return element;
  }

  function canvas(width, height) {
    const board = svg("svg", {viewBox: `0 0 ${width} ${height}`, role: "img"});
    const draw = (name, attrs, value) => board.append(svg(name, attrs, value));
    const line = (x1, y1, x2, y2, cls = "wire") => draw("line", {x1,y1,x2,y2,class:cls});
    const label = (x,y,value,cls = "",size = 14) =>
      draw("text", {x,y,class:cls,"font-size":size}, value);
    const box = (x,y,w,h,cls,rx = 8) =>
      draw("rect", {x:x-w/2,y:y-h/2,width:w,height:h,rx,class:cls});
    function dot(x,y,r,value,style) {
      draw("circle", {cx:x,cy:y,r,class:"point " + style});
      label(x,y,value,style,Math.min(16, 2.7*r / Math.max(String(value).length, 2)));
    }
    return {width, height, board, draw, line, label, box, dot};
  }

  function windowView({width:w, line, label, box}, v) {
    const n = v.values.length;
    if (!n) return label(w/2, 102, "空数组");
    const stride = Math.min(66,(w-20)/n), size = Math.min(49, stride-4);
    const x = i => w/2 + (i - (n-1)/2) * stride;
    const inRange = v.left <= v.right;
    if (inRange) {
      const l = x(v.left), r = x(v.right);
      box((l+r)/2,91,r-l+stride+2,140,"window-zone",10);
      label(l,12,v.left === v.right ? "L · R" : "L","ink",13);
      if (l !== r) label(r,12,"R","ink",13);
    }
    const max = Math.max(...v.values);
    v.values.forEach((value, i) => {
      const active = i >= v.left && i <= v.right;
      const h = 10 + 60*value/max;
      box(x(i),102-h/2,size,h,active ? "bar-on" : "bar-off",4);
      label(x(i),123,value,"ink",Math.min(16,1.5*size / String(value).length));
      label(x(i),147,i,"dim",12);
    });
    if (v.best) {
      const [a,b] = v.best, l=x(a)-size/2, r=x(b)+size/2;
      line(l,173,r,173,"best");
      for (const end of [l,r]) line(end,169,end,176,"best");
      label(w/2,196,`目前最短　[${a}, ${b}]　长度 ${b-a+1}`,"strong");
    } else label(w/2,192,"灰色数字为下标　·　尚无达标区间","dim",13);
  }

  function listView({width:w, line, label, draw, dot}, v) {
    const n = v.values.length;
    if (!n) return label(w/2,102,"空链表　∅");
    const stride = Math.min(80,(w-12)/n), r = Math.min(23, stride*.30);
    const x = i => w/2 + (i - (n-1)/2)*stride;
    const y = 94;
    const pointers = [["prev",v.prev],["curr",v.curr],["saved",v.saved]];
    v.next.forEach((to,i) => {
      if (to == null) {
        line(x(i),y+r,x(i),140);
        label(x(i),153,"∅","dim",17);
        return;
      }
      const direction = Math.sign(to-i), end = x(to)-direction*(r+2);
      line(x(i)+direction*r,y,end,y,"link");
      draw("path",{d:`M${end-6*direction} ${y-4}l${6*direction} 4 ${-6*direction} 4`,class:"link"});
    });
    v.values.forEach((value,i) => {
      const names = pointers.filter(([,id])=>id === i).map(([name])=>name);
      const style = v.curr === i ? "active" : v.prev === i ? "done" : v.saved === i ? "pending" : "";
      dot(x(i),y,r,value,style);
      if (names.length) {
        line(x(i),53,x(i),y-r-3,"link");
        names.forEach((name,j) => label(x(i),42-j*17,name,"ink",stride<50?11:13));
      }
      label(x(i),192,"#"+i,"dim",12);
    });
  }

  // Lay out each subtree within its own half of the parent interval. Sparse
  // trees keep the distinction between a missing left and a missing right child.
  function treeView({width:w, line, label, dot}, v) {
    if (!v.nodes.length) return label(w/2,105,"空树　深度为 0");
    const byId = new Map(v.nodes.map(n=>[n.id,n]));
    const coords = new Map();
    function place(id, level, offset) {
      if (id == null) return;
      const n = byId.get(id);
      coords.set(id,{x:w*(offset+.5)/2**level,level});
      place(n.left,level+1,2*offset);
      place(n.right,level+1,2*offset+1);
    }
    place(v.nodes[0].id,0,0);
    const levels = Math.max(...Array.from(coords.values(),p=>p.level));
    const r = Math.min(levels===3?16:21,w/(2**levels)*.39);
    for (const p of coords.values()) p.y = levels ? 29+p.level*166/levels : 106;
    for (const n of v.nodes) {
      const a = coords.get(n.id);
      for (const id of [n.left,n.right]) {
        const b = coords.get(id);
        if (b) line(a.x,a.y,b.x,b.y, v.stack.includes(id) ? "link" : "wire");
      }
    }
    for (const [id,{x,y}] of coords) {
      const depth = v.depths[id];
      const state = id===v.active ? "active" : depth!=null ? "done" : v.stack.includes(id) ? "pending" : "";
      dot(x,y,r,byId.get(id).value,state);
      label(x,y+r+10,depth==null ? "#"+id : "d="+depth,depth==null?"dim":"strong",12);
    }
  }

  function graphView({width:w, line, label, dot}, v) {
    // Preserve the input vertex numbers and keep queue order independent of layout.
    const n=v.size, r=18, points=[];
    for (let i=0;i<n;i++) {
      const angle = (i+.5)*2*Math.PI/n - Math.PI;
      const u = n===1 ? 0 : Math.sin(angle), t = n<=2 ? 0 : Math.cos(angle);
      points.push({x:w/2 + u*Math.min(w/2-53,152), y:119 + t*78, u, t});
    }
    const same = (a,b,pair) => pair && ((a===pair[0] && b===pair[1]) || (a===pair[1] && b===pair[0]));
    const edges = v.edges.map(([a,b])=>{
      const route = v.path.some((id,i)=>i>0 && same(a,b,[id,v.path[i-1]]));
      const cls = route ? "best" : same(a,b,v.edge) ? "link" : "wire";
      return {a,b,cls};
    });
    for (const type of ["wire","link","best"]) {
      for (const {a,b,cls} of edges) {
        if (cls===type) line(points[a].x,points[a].y,points[b].x,points[b].y,cls);
      }
    }
    points.forEach(({x,y,u,t},i)=>{
      const style = i===v.active ? "active" : v.path.includes(i) ? "done" : v.queue.includes(i) ? "pending" : v.dist[i]!=null ? "done" : "";
      dot(x,y,r,i,style);
      const role = (v.start===i ? "起" : "") + (v.goal===i ? "终" : "");
      label(x+u*31,n===1 ? y-34 : y+t*32,role || (v.dist[i]!=null?"d="+v.dist[i]:""),"ink",12);
    });
  }

  function dpView({width:w, box, label}, v) {
    const n=v.table.length, cols=Math.min(n,8);
    const stride=Math.min(65,(w-12)/cols);
    v.table.forEach((value,k)=>{
      const x=w/2+(k%cols-(cols-1)/2)*stride;
      const y=(n>8?55:92) + Math.floor(k/cols)*81;
      const style=k===v.i?"active":k===v.from?"pending":value!=null?"done":"";
      label(x,y-30,k,"dim",13);
      box(x,y,stride-6,38,"point "+style);
      label(x,y,value??"∞",style,16);
    });
    label(w/2,190,v.from==null ? "上方是金额　·　∞ 表示还没有解" :
      `从金额 ${v.from} 加一枚 ${v.coin}，到金额 ${v.i}`,"ink",14);
  }

  function cells({width:w,box,label}, data, y, active, text, n=data.length) {
    const stride=Math.min(58,(w-16)/Math.max(n,1));
    for (let i=0;i<n;i++) {
      const x=w/2+(i-(n-1)/2)*stride, on=active(i);
      box(x,y,stride-4,31,on?"bar-on":"bar-off",6);
      label(x,y,text(data[i],i),on?"ink":"",Math.min(15,stride/2.8));
    }
  }

  function prefixView(view,{values,left,right,p}) {
    const {width:w,label}=view, n=values.length;
    label(w/2,16,`原序列 · 取 [${left}, ${right})`,"ink");
    if (n) cells(view,values,48,i=>left<=i&&i<right,x=>x);
    else label(w/2,48,"空数组","dim");
    label(w/2,86,"前缀表 · 从边界 0 开始","dim");
    cells(view,p,121,i=>i===left||i===right,x=>x??"·",n+1);
    for (let i=0;i<=n;i++) {
      const mark=(i===left?"L":"")+(i===right?"R":"");
      label(w/2+(i-n/2)*Math.min(58,(w-16)/(n+1)),149,mark||i,mark?"strong":"dim",12);
    }
    label(w/2,187,`P[${right}] − P[${left}] = ${right<p.length?p[right]-p[left]:"待计算"}`,"ink");
  }

  function stackView(view,{values,i,stack,ans}) {
    const {width:w,label}=view;
    if (!values.length) return label(w/2,102,"空数组 · 没有等待位置","dim");
    label(w/2,14,i<0?"原序列":"扫描到 #"+i,"ink");
    cells(view,values,43,j=>j===i,x=>x);
    label(w/2,82,"栈底 → 待解下标 → 栈顶","dim");
    if (stack.length) cells(view,stack,109,j=>j===stack.length-1,x=>"#"+x);
    else label(w/2,109,"空栈","dim");
    label(w/2,149,"等待距离 · 0 表示暂未找到","dim");
    cells(view,ans,180,j=>ans[j]>0,x=>x);
  }

  function backtrackView(view,{values,start,path,last}) {
    const {width:w,label,line}=view;
    label(w/2,13,"高亮为本层的候选卡","dim");
    cells(view,values,42,i=>i>=start,x=>x);
    label(w/2,81,"工作路径 · 向右选择，向左撤销","ink");
    const n=Math.max(1,values.length);
    cells(view,path,112,i=>i<path.length,x=>x??"·",n);
    line(w/2-110,149,w/2+110,149);
    label(w/2,178,last?"最近保存  ["+last.join(", ")+"]":"尚未复制","strong");
  }

  const drawings={window:windowView,list:listView,tree:treeView,graph:graphView,dp:dpView,
    prefix:prefixView,stack:stackView,backtrack:backtrackView};
  function render(id, host, snapshot, description) {
    const view=canvas(Math.max(338,host.clientWidth), id==="graph"||id==="tree"?236:212);
    drawings[id](view,snapshot);
    view.board.setAttribute("aria-label", description);
    host.replaceChildren(view.board);
  }
  return {render};
})();
