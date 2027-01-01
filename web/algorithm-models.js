"use strict";

// Standalone, deterministic traces. A frame is the state AFTER its lines execute.
// A prediction concerns a later action, never an operation needed to view the next frame.
globalThis.algorithmModels = (() => {
  function integer(raw, name, low, high) {
    const value = Number(raw);
    if (!/^-?[0-9]+$/.test(raw) || value < low || value > high) {
      throw Error(`${name}请填 ${low} 到 ${high} 之间的整数。`);
    }
    return value === 0 ? 0 : value;
  }

  function items(raw, name, limit) {
    if (raw.startsWith("[") && raw.endsWith("]")) raw = raw.slice(1, -1).trim();
    if (!raw) return [];
    const parts = raw.split(/[,，]/).map(part => part.trim());
    if (parts.length > limit) throw Error(`${name}最多填 ${limit} 项。`);
    if (parts.includes("")) throw Error(`${name}有空项。请检查逗号的位置。`);
    return parts;
  }

  function model(meta, run) {
    return {...meta, run(input) {
      if (!Array.isArray(input) || input.length !== meta.fields.length) throw Error("请按示例填写全部输入框。");
      const values = meta.fields.map(({label}, i) => {
        if (typeof input[i] !== "string" || input[i].length > 512) throw Error(label + "请填 512 字以内的文本。");
        return input[i].trim();
      });
      return run(...values);
    }};
  }

  function frame(lines, note, vars, view, quiz) {
    const step = {line: lines.at(-1), lines, note, vars, view};
    if (quiz) step.quiz = quiz;
    return step;
  }

  const windowModel = model({
    id: "window", title: "滑动窗口",
    question: "和至少达到目标，最少需要连续取几项？",
    fields: [
      {label: "正整数序列", hint: "最多 12 项，每项 1–99，逗号分隔"},
      {label: "目标和", hint: "1–9999"}
    ],
    presets: [
      {label: "连续收缩", values: ["2,3,1,2,4,3", "7"]},
      {label: "单项达标", values: ["1,8,2", "8"]},
      {label: "总和不足", values: ["2,2,1", "6"]},
      {label: "空数组", values: ["[]", "1"]}
    ],
    code: [
      "def shortest(a, target):",
      "    left, total = 0, 0",
      "    best = len(a) + 1",
      "    for right, x in enumerate(a):",
      "        total += x",
      "        while total >= target:",
      "            best = min(best, right - left + 1)",
      "            total -= a[left]",
      "            left += 1",
      "    return best if best <= len(a) else 0"
    ]
  }, (raw, goal) => {
    const values = items(raw, "序列", 12).map(v => integer(v, "每项", 1, 99));
    const target = integer(goal, "目标和", 1, 9999);
    const steps = [];
    let left = 0, right = -1, sum = 0, best = null, length = values.length + 1;
    function add(lines, note, quiz) {
      steps.push(frame(lines, note, {left, right: right < 0 ? "未读" : right, total: sum, best: length},
        {values, left, right, sum, target, best}, quiz));
    }
    add([1,2,3], "窗口从空开始。用数组长度加一表示还没找到达标区间。", {
      ask: "所有数都为正。和还不够时，移走左端能让和变大吗？",
      choices: ["能", "不能"], correct: 1, why: "减去正数只会让和变小，需要向右读入新数。"
    });
    for (let i = 0; i < values.length; i++) {
      right = i;
      sum += values[i];
      const enough = sum >= target;
      add([4,5], `右端纳入 ${values[i]}，现在的和是 ${sum}。`, {
        ask: `和为 ${sum}，目标是 ${target}。现在可以尝试缩短窗口吗？`,
        choices: ["可以", "还不行"], correct: enough ? 0 : 1,
        why: enough ? "已经达标。先记录长度，再移走左端。" : "和还不够，缩短只会更小。"
      });
      while (sum >= target) {
        const size = right - left + 1;
        const improved = size < length;
        if (improved) {
          length = size;
          best = [left, right];
        }
        add([6,7], `下标 ${left} 到 ${right} 都算在内，共 ${size} 项。` +
          (improved ? "更新最短记录。" : "没有更短，保留原记录。"));
        const removed = values[left];
        sum -= removed;
        left++;
        add([8,9], `移走左端的 ${removed}。` + (sum >= target ? "仍然达标，再试一次收缩。" : "和已低于目标，停止收缩。"));
      }
      // The failed while test leaves the state unchanged. Include it for line seeking.
      steps.at(-1).lines.push(6);
    }
    const result = best ? length : 0;
    add([4,10], result ? `全部读完，最短达标区间长 ${result}。` : "没有达标区间，按约定返回 0。");
    return {steps, result};
  });

  const listModel = model({
    id: "list", title: "反转链表",
    question: "把一条链接反过来，怎样才能继续找到后面的节点？",
    fields: [{label: "从头到尾的节点值", hint: "最多 8 项，每项 −99 到 99，逗号分隔"}],
    presets: [
      {label: "五个节点", values: ["1,2,3,4,5"]},
      {label: "重复值", values: ["4,4,2,4"]},
      {label: "单节点", values: ["7"]},
      {label: "空链表", values: ["[]"]}
    ],
    code: [
      "def reverse(head):",
      "    prev, curr = None, head",
      "    while curr is not None:",
      "        saved = curr.next",
      "        curr.next = prev",
      "        prev, curr = curr, saved",
      "    return prev"
    ]
  }, raw => {
    const values = items(raw, "链表", 8).map(v => integer(v, "节点值", -99, 99));
    // Identity is the original index. Equal values must not collapse into one node.
    const next = values.map((_, i) => i + 1 < values.length ? i + 1 : null);
    const steps = [];
    let prev = null, curr = values.length ? 0 : null, saved = null;
    const tag = id => id == null ? "∅" : "#" + id;
    function add(lines, note, quiz) {
      steps.push(frame(lines, note, {prev: tag(prev), curr: tag(curr), saved: tag(saved)},
        {values, next: next.slice(), prev, curr, saved}, quiz));
    }
    add([1,2], "prev 指向已反转部分的头，curr 指向待处理部分。# 表示原节点编号。", {
      ask: "改写 curr.next 之前，需要先保存什么？",
      choices: ["curr.next", "curr 的值"], correct: 0, why: "后继指针能带你回到未处理的链。相同的值可能出现在不同节点。"
    });
    while (curr !== null) {
      saved = next[curr];
      add([3,4], `先把 ${tag(curr)} 原来的后继 ${tag(saved)} 存入 saved。`, {
        ask: `${tag(curr)} 的 next 接下来指向哪里？`,
        choices: [tag(curr), tag(prev)], correct: 1, why: "接到 prev，已处理的部分才能连成一条链。指向自己会产生环。"
      });
      next[curr] = prev;
      add([5], `把 ${tag(curr)} 的 next 改为 ${tag(prev)}。saved 仍指向 ${tag(saved)}。`);
      prev = curr;
      curr = saved;
      add([6], `反转后的链头是 ${tag(prev)}。` + (curr === null ? "后面没有节点了。" : `接着处理 ${tag(curr)}。`));
    }
    const result = [];
    for (let p = prev; p !== null; p = next[p]) result.push(values[p]);
    add([3,7], result.length ? `返回新头 ${tag(prev)}。沿 next 依次读出 ${result.join(" → ")}。` : "原链表为空，返回空指针。");
    return {steps, result};
  });

  // Compact level order. Only real parents consume a left and a right slot.
  function parseTree(raw) {
    const tokens = items(raw, "层序输入", 31);
    const nodes = [];
    let i = 0;
    function take(level) {
      if (i === tokens.length) return null;
      const value = tokens[i++];
      if (/^(?:null|none|#|空)$/i.test(value)) return null;
      if (level > 4) throw Error("二叉树最多展示 4 层。请减少最深一层的节点。");
      const id = nodes.length;
      nodes.push({id, value: integer(value, "节点值", -99, 99), left: null, right: null, level});
      return id;
    }
    take(1);
    for (const parent of nodes) {
      parent.left = take(parent.level + 1);
      parent.right = take(parent.level + 1);
    }
    if (i < tokens.length) throw Error("后面的项没有父节点。只有非空节点才会继续读取两个孩子。");
    return nodes.map(({id,value,left,right}) => ({id,value,left,right}));
  }

  const treeModel = model({
    id: "tree", title: "二叉树深度",
    question: "左右子树深度不同，怎样算出整棵树的最大深度？",
    fields: [{label: "按层填写节点", hint: "非空父节点依次读两个孩子，空位填 null，最多 4 层，值 −99 到 99"}],
    presets: [
      {label: "左右不等高", values: ["3,9,20,null,null,15,7"]},
      {label: "单侧延伸", values: ["1,null,2,null,3,null,4"]},
      {label: "只有根", values: ["0"]},
      {label: "空树", values: ["[]"]}
    ],
    code: [
      "def depth(node):",
      "    if node is None:",
      "        return 0",
      "    left = depth(node.left)",
      "    right = depth(node.right)",
      "    return 1 + max(left, right)"
    ]
  }, raw => {
    const nodes = parseTree(raw);
    const stack = [], depths = nodes.map(() => null), steps = [];
    const tag = id => "#" + id;
    function visit(id, branch) {
      const lines = steps.length ? [2] : [1,2];
      const add = (line, note, vars, quiz) => {
        const chain = stack.map(tag);
        if (id === null) chain.push("∅");
        steps.push(frame(line, note, {...vars, "调用栈": chain.join(" → ")}, {nodes, active: id, stack: stack.slice(),
          depths: depths.slice(), returning: id === null || depths[id] !== null}, quiz));
      };
      if (id === null) {
        add([...lines,3], `${branch}为空，返回 0，不再往下走。`, {node: "∅", "返回": 0});
        return 0;
      }
      stack.push(id);
      const node = nodes[id], label = tag(id) + "（值 " + node.value + "）";
      add([...lines,4], `进入${branch} ${label}，先求左子树的深度。`,
        {node: tag(id)}, id === 0 ? {
          ask: "按节点数计算深度。遇到空孩子时应返回多少？",
          choices: ["0", "1"], correct: 0, why: "空树没有节点。只有一个节点的树深度才是 1。"
        } : null);
      const left = visit(node.left, tag(id) + " 的左子树");
      add([5], `${label} 左侧返回 ${left}，现在求右子树的深度。`, {node: tag(id), left});
      const right = visit(node.right, tag(id) + " 的右子树");
      const larger = Math.max(left, right);
      steps.at(-1).quiz = {
        ask: `${label} 的左右深度是 ${left} 和 ${right}。该节点应返回多少？`,
        choices: [String(larger), String(larger + 1)], correct: 1, why: "最长路径只选较深的一边，再加当前节点。"
      };
      depths[id] = larger + 1;
      add([6], `${label} 返回 1 + max(${left}, ${right}) = ${depths[id]}。`,
        {node: tag(id), left, right, "返回": depths[id]});
      stack.pop();
      return depths[id];
    }
    const result = visit(nodes.length ? 0 : null, "根");
    return {steps, result};
  });

  function parseEdges(raw, size) {
    const adj = Array.from({length: size}, () => []);
    const edges = [];
    for (const token of items(raw, "无向边", 28)) {
      const pair = /^(\d+)\s*-\s*(\d+)$/.exec(token);
      if (!pair) throw Error("每条边写成 0-1 的形式，多条边用逗号隔开。");
      const a = integer(pair[1], "边的端点", 0, size - 1);
      const b = integer(pair[2], "边的端点", 0, size - 1);
      if (a === b) throw Error("请连接两个不同的点，去掉自环。");
      if (adj[a].includes(b)) throw Error("无向边只填一次。请去掉重复或反向重复的边。");
      adj[a].push(b);
      adj[b].push(a);
      edges.push([a, b]);
    }
    for (const list of adj) list.sort((a, b) => a - b);
    return {adj, edges};
  }

  const graphModel = model({
    id: "graph", title: "图的最短路",
    question: "每条边走一步，先到达终点的路线为什么最短？",
    fields: [
      {label: "顶点数", hint: "1–8，从 0 编号"},
      {label: "无向边", hint: "例如 0-1,1-2。无重边、自环，邻居按编号从小到大访问"},
      {label: "起点", hint: "顶点编号"},
      {label: "终点", hint: "顶点编号"}
    ],
    presets: [
      {label: "有环的图", values: ["6","0-1,0-2,1-3,2-3,2-4,4-5","0","5"]},
      {label: "两条最短路", values: ["4","0-2,0-1,2-3,1-3","0","3"]},
      {label: "到不了", values: ["4","0-1,2-3","0","3"]},
      {label: "起终点相同", values: ["1","","0","0"]}
    ],
    code: [
      "from collections import deque",
      "def shortest_path(adj, start, goal):",
      "    q = deque([start])",
      "    dist = [None] * len(adj)",
      "    parent = [None] * len(adj)",
      "    dist[start] = 0",
      "    while q:",
      "        u = q.popleft()",
      "        if u == goal: break",
      "        for v in adj[u]:",
      "            if dist[v] is None:",
      "                dist[v] = dist[u] + 1",
      "                parent[v] = u",
      "                q.append(v)",
      "    if dist[goal] is None: return []",
      "    path, u = [], goal",
      "    while u is not None:",
      "        path.append(u)",
      "        u = parent[u]",
      "    return path[::-1]"
    ]
  }, (count, raw, from, to) => {
    const size = integer(count, "顶点数", 1, 8);
    const start = integer(from, "起点", 0, size - 1), goal = integer(to, "终点", 0, size - 1);
    const {adj, edges} = parseEdges(raw, size);
    const queue = [start], dist = Array(size).fill(null), parent = dist.slice(), path = [], steps = [];
    dist[start] = 0;
    function add(lines, note, active, edge = null, quiz = null) {
      const vars = {u: active ?? "∅", "队列": "[" + queue.join(", ") + "]"};
      if (edge && !path.length) vars.v = edge[1];
      if (path.length) vars[lines.includes(20) ? "返回路径" : "path"] = path.join(" → ");
      steps.push(frame(lines, note, vars, {size, edges, start, goal, active, edge, queue: queue.slice(),
        dist: dist.slice(), parent: parent.slice(), path: path.slice()}, quiz));
    }
    add([1,2,3,4,5,6], `起点 ${start} 入队，距离为 0。每次取队首，邻居按编号升序查看。`, null, null, {
      ask: "一个点已有距离，从别处再次遇见时要重新入队吗？",
      choices: ["要", "不需要"], correct: 1, why: "边的代价都为一步。队列按距离分层，第一次入队就得到最短距离。"
    });
    let pending = [];
    while (queue.length) {
      const u = queue.shift();
      const reached = u === goal;
      add([...pending,7,8,9], `队首 ${u} 出队，距离为 ${dist[u]}。` +
        (reached ? "已到终点，停止扩展。" : adj[u].length ? "依次查看相邻顶点。" : "这个点没有邻居。"), u);
      if (reached) break;
      for (const v of adj[u]) {
        const seen = dist[v] !== null;
        if (adj[u][0] === v) {
          steps.at(-1).quiz = {
            ask: `从 ${u} 看向 ${v}，要把 ${v} 放到队尾吗？`,
            choices: ["入队", "跳过"], correct: seen ? 1 : 0,
            why: seen ? `顶点 ${v} 已有距离 ${dist[v]}，不重复入队。` : `第一次发现 ${v}，距离比 ${u} 多 1。`
          };
        }
        if (seen) {
          add([10,11], `顶点 ${v} 已有距离 ${dist[v]}。保留原来的前驱。`, u, [u,v]);
        } else {
          dist[v] = dist[u] + 1;
          parent[v] = u;
          queue.push(v);
          add([10,11,12,13,14], `发现 ${v}，记下前驱 ${u} 和距离 ${dist[v]}，把 ${v} 放入队尾。`, u, [u,v]);
        }
      }
      pending = [10];  // For-loop exhaustion before the next queue test.
    }
    if (dist[goal] === null) {
      add([...pending,7,15], "队列已空，终点仍没有距离。没有可达路线，返回空列表。", null);
      return {steps, result: []};
    }
    add([15,16], `从终点 ${goal} 开始，沿前驱往回走。`, goal);
    for (let u = goal; u !== null; u = parent[u]) {
      path.push(u);
      const p = parent[u];
      add([17,18,19], p === null ? `已记下起点 ${u}，它没有前驱。` : `记下 ${u}，再回到前驱 ${p}。`,
        p, p === null ? null : [u,p]);
    }
    path.reverse();
    add([17,20], `把逆序记录翻转。最短路共 ${dist[goal]} 条边。`, null);
    return {steps, result: path};
  });

  const dpModel = model({
    id: "dp", title: "最少硬币",
    question: "每种硬币可以用多次，怎样用最少的枚数凑出指定金额？",
    fields: [
      {label: "硬币面值", hint: "最多 5 种，1–99，逗号分隔，不能重复"},
      {label: "总金额", hint: "0–15"}
    ],
    presets: [
      {label: "贪心会多用", values: ["1,3,4","6"]},
      {label: "重复用 2 元", values: ["2,5","6"]},
      {label: "无解", values: ["2,4","7"]},
      {label: "金额为零", values: ["1,2","0"]}
    ],
    code: [
      "def min_coins(coins, amount):",
      "    inf = float('inf')",
      "    dp = [inf] * (amount + 1)",
      "    dp[0] = 0",
      "    for i in range(1, amount + 1):",
      "        for coin in coins:",
      "            if coin <= i:",
      "                dp[i] = min(dp[i], dp[i - coin] + 1)",
      "    return -1 if dp[amount] == inf else dp[amount]"
    ]
  }, (raw, goal) => {
    const coins = items(raw, "硬币面值", 5).map(v => integer(v, "每种面值", 1, 99));
    if (new Set(coins).size !== coins.length) throw Error("面值请勿重复。每种硬币已经可以使用任意次。");
    const amount = integer(goal, "总金额", 0, 15);
    // Keep snapshots JSON-safe. null represents Python's positive infinity.
    const table = Array(amount + 1).fill(null), steps = [];
    table[0] = 0;
    function add(lines, note, i, coin = null, from = null, quiz = null) {
      const vars = {i, coin: coin ?? "—", "dp[i]": table[i] ?? "∞"};
      if (from !== null) vars["dp[i − coin]"] = table[from] ?? "∞";
      steps.push(frame(lines, note, vars, {coins, amount, table: table.slice(), i, coin, from}, quiz));
    }
    add([1,2,3,4], "金额 0 需要 0 枚。其他格暂记为 ∞，还没有找到凑法。", 0, null, null, {
      ask: "同一种面值，能在一份凑法里出现两次吗？",
      choices: ["能", "不能"], correct: 0, why: "每种硬币供应不限，较小金额的最优解里也可以用同一面值。"
    });
    let pending = [];
    for (let i = 1; i <= amount; i++) {
      add([...pending,5], `开始凑 ${i} 元。依次尝试让每种硬币做最后一枚。`, i);
      for (const coin of coins) {
        if (coin > i) {
          add([6,7], `面值 ${coin} 超过 ${i}，跳过。负下标不代表剩余金额。`, i, coin);
          continue;
        }
        const from = i - coin;
        const candidate = (table[from] ?? Infinity) + 1;
        const better = candidate < (table[i] ?? Infinity);
        const why = table[from] === null ? `剩余的 ${from} 元凑不出，不能用这枚硬币。` :
          `凑 ${from} 元最少用 ${table[from]} 枚。再加一枚 ${coin} 元硬币，共 ${candidate} 枚。` +
          (better ? "更新记录。" : "没有更少，保留原记录。");
        steps.at(-1).quiz = {
          ask: `凑 ${i} 元，最后加一枚 ${coin} 元硬币，能减少枚数吗？`,
          choices: ["更新", "保留"], correct: better ? 0 : 1, why
        };
        if (better) table[i] = candidate;
        add([6,7,8], why, i, coin, from);
      }
      pending = [6];  // Last (unsuccessful) attempt to read another coin.
    }
    const result = table[amount] ?? -1;
    add([...pending,5,9], result < 0 ? "终点仍是 ∞，无法恰好凑出，返回 −1。" :
      `凑出 ${amount} 元最少用 ${result} 枚硬币。`, amount);
    return {steps, result};
  });

  const numbers = (raw, limit) =>
    items(raw, "序列", limit).map(v => integer(v, "每项", -99, 99));
  const sequence = {label:"整数序列",hint:"最多 8 项，−99 到 99，逗号分隔"};
  const prefixModel = model({
    id:"prefix", title:"前缀和", question:"多次询问区间和时，能把两次查询间的重复加法提前做完吗？",
    fields:[sequence,{label:"左端 L",hint:"从 0 开始，包含 L"},{label:"右端 R",hint:"不含 R，可到数组长度"}],
    presets:[
      {label:"中段",values:["2,3,1,2,4,3","1","4"]},
      {label:"有负数",values:["3,-5,2,-4","1","4"]},
      {label:"空区间",values:["1,2","2","2"]}
    ],
    code:[
      "def interval(a, left, right):",
      "    p = [0]",
      "    for x in a:",
      "        p.append(p[-1] + x)",
      "    return p[right] - p[left]"
    ]
  },(raw,l,r)=>{
    const values=numbers(raw,8), left=integer(l,"左端",0,values.length), right=integer(r,"右端",0,values.length);
    if (left>right) throw Error("半开区间要求左端不大于右端。");
    const p=[0], steps=[];
    function add(lines,note,quiz) {
      steps.push(frame(lines,note,{"已读":p.length-1,"P[L]":p[left]??"待算","P[R]":p[right]??"待算"},
        {values,left,right,p:p.slice()},quiz));
    }
    add([1,2],"从边界 0 开始，到这里还没经过任何项。",{
      ask:"空前缀的和应为多少？",choices:["0","第一项的值"],correct:0,why:"否则从下标 0 开始的查询也会扣掉第一项。"
    });
    for (const x of values) {
      const prev=p.at(-1);
      p.push(prev+x);
      add([3,4],`P[${p.length-1}] = ${prev} + (${x}) = ${prev+x}。`);
    }
    const result=p[right]-p[left];
    add([3,5],`[早于 R 的和] 减去 [早于 L 的和]，即 ${p[right]} − (${p[left]}) = ${result}。`);
    return {steps,result};
  });

  const stackModel = model({
    id:"stack",title:"单调栈",question:"从每个位置出发，还要向右走几步才遇到严格更大的值？",
    fields:[sequence],presets:[
      {label:"连续出栈",values:["4,2,2,1,5"]},
      {label:"相等",values:["3,3,3"]},
      {label:"负数",values:["-4,-2,-3,1"]}
    ],
    code:[
      "def waits(a):",
      "    stack, ans = [], [0] * len(a)",
      "    for i, x in enumerate(a):",
      "        while stack and a[stack[-1]] < x:",
      "            j = stack.pop()",
      "            ans[j] = i - j",
      "        stack.append(i)",
      "    return ans"
    ]
  },raw=>{
    const values=numbers(raw,8), stack=[], result=values.map(()=>0), steps=[];
    function add(lines,i,note,quiz) {
      steps.push(frame(lines,note,{"扫描":i<0?"—":i,"栈顶":stack.at(-1)??"空","待解":stack.length},
        {values,i,stack:stack.slice(),ans:result.slice()},quiz));
    }
    add([1,2],-1,"用下标保存还没有答案的位置，栈底在左。",{
      ask:"遇到与栈顶相等的值，要弹出吗？",choices:["弹出","保留"],correct:1,why:"相等不满足严格更大。两个位置的等待距离也可能不同。"
    });
    for (let i=0;i<values.length;i++) {
      add([3],i,`读入 #${i} 的 ${values[i]}，先检查栈顶。`);
      while (stack.length && values[stack.at(-1)]<values[i]) {
        const j=stack.pop();
        result[j]=i-j;
        add([4,5,6],i,`弹出 #${j}。第一次遇到更大值，距离 ${i} − ${j} = ${i-j}。继续检查新栈顶。`);
      }
      const equal=values[stack.at(-1)]===values[i];
      stack.push(i);
      add([4,7],i,(equal?"相同值保留。":"")+`#${i} 入栈，栈内值从左到右非递增。`);
    }
    add([3,8],-1,"扫描完毕，栈中剩余位置右侧没有更大值，距离保留 0。");
    return {steps,result};
  });

  const backtrackModel = model({
    id:"backtrack", title:"回溯", question:"选出所有不重复使用位置的子集。怎样保证上一条路径不会污染下一条？",
    fields:[{label:"不同的整数",hint:"最多 5 项，−99 到 99，逗号分隔"}],
    presets:[{label:"三张卡",values:["1,2,3"]},{label:"一张卡",values:["4"]},{label:"空集",values:[""]}],
    code:[
      "def subsets(a):",
      "    out, path = [], []",
      "    def visit(start):",
      "        out.append(path.copy())",
      "        for i in range(start, len(a)):",
      "            path.append(a[i])",
      "            visit(i + 1)",
      "            path.pop()",
      "    visit(0)",
      "    return out"
    ]
  },raw=>{
    const values=numbers(raw,5), path=[], result=[], steps=[];
    if (new Set(values).size!==values.length) throw Error("本题按不同值枚举，请去掉重复项。");
    function add(lines,start,note,quiz,next=start) {
      steps.push(frame(lines,note,{start,"深度":path.length,"已收集":result.length},
        {values,start:next,path:path.slice(),last:result.at(-1)??null},quiz));
    }
    add([1,2,3,9],0,"从空路径开始，按下标递增选择。",{
      ask:"记录结果时直接保存 path 可以吗？",choices:["可以","要复制"],correct:1,why:"所有分支共用同一列表。撤销会同时改变直接保存的引用。"
    });
    function visit(start) {
      result.push(path.slice());
      add([4],start,`进入第 ${path.length} 层，复制当前路径 [${path}]。`);
      for (let i=start;i<values.length;i++) {
        path.push(values[i]);
        add([5,6],start,`选择 #${i}，把 ${values[i]} 加到路径末尾。`,null,i+1);
        add([7],i+1,`递归只看下标 ≥ ${i+1} 的卡片。`);
        visit(i+1);
        path.pop();
        add([8],start,`撤销 ${values[i]}，路径恢复为 [${path}]。下一项从 #${i+1} 起。`,null,i+1);
      }
      add([5],start,"本层没有更多候选，返回调用处。",null,values.length);
    }
    visit(0);
    add([10],0,`得到 ${result.length} 个子集，工作路径恢复为空。`,null,values.length);
    return {steps,result};
  });

  return [windowModel, listModel, treeModel, graphModel, dpModel, prefixModel, stackModel, backtrackModel];
})();
