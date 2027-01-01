"use strict";

// Run from any directory with Node and Python 3. No browser, account or saved progress.
const assert = require("node:assert/strict");
const {execFileSync} = require("node:child_process");
require("../../web/algorithm-models.js");
const models = globalThis.algorithmModels;
const byId = Object.fromEntries(models.map(m => [m.id, m]));
assert.deepEqual(models.map(m => m.id), ["window", "list", "tree", "graph", "dp", "prefix", "stack", "backtrack"]);

// Cross-check not just the result but every visit to each line in the displayed
// Python. Only the fixed snippets below the lesson headings run, never UI input.
const checks = [];
for (const m of models) {
  assert.ok(m.title && m.question && m.fields.every(f => f.label && f.hint));
  assert.ok(m.presets.length >= 3 && m.code.every(line => line.trim()));
  for (const [i,preset] of m.presets.entries()) {
    const raw = Object.freeze(preset.values.slice());
    const run = m.run(raw);
    assert.deepEqual(run, m.run(raw));
    assert.deepEqual(run, JSON.parse(JSON.stringify(run)));
    assert.ok(raw.length === m.fields.length && preset.label && run.steps.length);
    if (!i) assert.ok(run.steps[0].quiz);
    for (const s of run.steps) {
      assert.ok(s.lines.includes(s.line) && s.lines.every(n => n >= 1 && m.code[n - 1]));
      assert.ok(s.vars && s.view && s.note && !/undefined|Infinity|NaN/.test(s.note));
      if (s.quiz) {
        const {ask, choices, correct, why} = s.quiz;
        assert.ok(ask && why && Number.isInteger(correct) && choices[correct]);
        assert.ok(choices.length > 1 && new Set(choices).size === choices.length);
      }
    }
    checks.push({id: m.id, code: m.code.join("\n"), raw, result: run.result, lines: run.steps.flatMap(s => s.lines)});
  }
}

const python = String.raw`
import json, sys
from collections import deque
from types import SimpleNamespace

def oracle(model, raw, ns):
    a = json.loads("[" + raw[0].strip("[]") + "]")
    if model == "prefix":
        return ns["interval"](a, int(raw[1]), int(raw[2]))
    if model == "stack":
        return ns["waits"](a)
    if model == "backtrack":
        return ns["subsets"](a)
    if model == "window":
        return ns["shortest"](a, int(raw[1]))
    if model == "list":
        head = None
        for x in reversed(a):
            head = SimpleNamespace(value=x, next=head)
        head = ns["reverse"](head)
        result = []
        while head is not None:
            assert len(result) < len(a)
            result.append(head.value)
            head = head.next
        return result
    if model == "tree":
        q = deque([SimpleNamespace(value=a[0])]) if a and a[0] is not None else deque()
        root = q[0] if q else None
        it = iter(a[1:])
        while q:
            node = q.popleft()
            for side in ("left", "right"):
                x = next(it, None)
                child = SimpleNamespace(value=x) if x is not None else None
                setattr(node, side, child)
                if child is not None:
                    q.append(child)
        return ns["depth"](root)
    if model == "graph":
        adj = [[] for _ in range(int(raw[0]))]
        for pair in raw[1].split(",") if raw[1] else []:
            x, y = map(int, pair.split("-"))
            adj[x].append(y)
            adj[y].append(x)
        return ns["shortest_path"](list(map(sorted, adj)), int(raw[2]), int(raw[3]))
    return ns["min_coins"](a, int(raw[1]))

def tracer(frame, event, arg):
    if frame.f_code.co_filename == "<lesson>" and event == "line":
        visited.append(frame.f_lineno)
    return tracer

for case in json.load(sys.stdin):
    visited = []
    ns = {}
    sys.settrace(tracer)
    try:
        exec(compile(case["code"], "<lesson>", "exec"), ns)
        result = oracle(case["id"], case["raw"], ns)
    finally:
        sys.settrace(None)
    assert result == case["result"], (case["id"], case["raw"], result)
    assert visited == case["lines"], (case["id"], case["raw"], visited, case["lines"])
`;
execFileSync(process.platform === "win32" ? "python" : "python3", ["-I", "-X", "utf8", "-B", "-c", python], {input: JSON.stringify(checks), timeout: 10000});
console.log("PASS", checks.length, "组预设，展示代码的返回值和访问行号与 Python 一致");

let valid = 0, rejected = 0;
function check(id, raw, expected) {
  const run = byId[id].run(raw);
  assert.deepEqual(run.result, expected, id + " " + JSON.stringify(raw));
  valid++;
  return run.steps;
}

function reject(model, raw) {
  assert.throws(() => model.run(raw), /[\u4e00-\u9fff]/);
  rejected++;
}

for (const m of models) {
  const raw = m.presets[0].values;
  for (const input of [null, [], raw.join(","), [null,...raw.slice(1)], [...raw, "1"]]) reject(m, input);
  for (const key of raw.keys()) {
    for (const invalid of ["1,", ",1", "0.1", "1e1", "1,,2", "0x1", "NaN", "1".repeat(513)]) {
      const bad = raw.slice();
      bad[key] = invalid;
      reject(m, bad);
    }
  }
}
const badCases = {
  prefix: [["1","0","2"], ["1,2","2","1"], ["","-1","0"]],
  backtrack: [["1,1"], ["1,2,3,4,5,6"]],
  window: [["0,1","1"], ["-1,3","2"], ["100","1"], ["1","0"], ["1","10000"], ["1",""], [Array(13).fill(1).join(","),"4"]],
  list: [["100"], ["-100"], ["[1,2"], ["1,2]"], ["1,2,3,4,5,6,7,8,9"]],
  tree: [["null,2"], ["0,null,null,2"], ["1,2,null,3,null,4,null,5"], ["1,,2"], ["1,100"]],
  graph: [["0","","0","0"], ["9","","0","1"], ["3","1-1","1","2"], ["2","0-1,1-0","0","1"],
    ["2","0-2","0","1"], ["2","0-1","-1","1"], ["2","0-1","0","2"], ["3","0-1-2","0","1"]],
  dp: [["1,1","2"], ["0,1","1"], ["-1","3"], ["1","16"], ["100","1"], ["1","-1"], ["1,2,3,4,5,6","7"]]
};
for (const [id, inputs] of Object.entries(badCases)) for (const raw of inputs) reject(byId[id], raw);
check("list", [" [ -99，99, 0 ] "], [0,99,-99]);
check("tree", ["[null]"], 0);
check("tree", ["[0，None，-1，#，2]"], 3);
check("window", [Array(12).fill(99).join(","),"1188"], 12);
check("window", ["99","9999"], 0);
check("graph", ["3","[2 - 0, 1-0]","2","1"], [2,0,1]);
check("dp", ["[4, 1，3]","6"], 2);

// Enumerate all words including the empty word, retaining duplicate values.
function* words(alphabet, length, prefix = []) {
  yield prefix;
  if (prefix.length < length) {
    for (const v of alphabet) yield* words(alphabet, length, [...prefix, v]);
  }
}

// Quadratic reference, including earliest-start tie breaking.
for (const a of words([1,2,3], 5)) {
  for (let target = 1; target <= 12; target++) {
    let expected = null;
    for (let l = 0; l < a.length; l++) {
      let sum = 0;
      for (let r = l; r < a.length; r++) {
        sum += a[r];
        if (sum >= target && (!expected || r-l < expected[1]-expected[0])) expected = [l,r];
      }
    }
    const steps = check("window", [a.join(","), String(target)], expected ? expected[1]-expected[0]+1 : 0);
    let oldL = 0, oldR = -1, shortest = Infinity;
    for (const {view: v} of steps) {
      const {left, right} = v;
      assert.ok(left <= right+1 && right < a.length && left >= oldL && right >= oldR);
      assert.equal(a.slice(left, right+1).reduce((s,n) => s+n, 0), v.sum);
      if (v.best) {
        const [l,r] = v.best;
        assert.ok(r <= right && r-l <= shortest && a.slice(l,r+1).reduce((s,n) => s+n, 0) >= target);
        shortest = r-l;
      }
      oldL = left;
      oldR = right;
    }
    assert.deepEqual(steps.at(-1).view.best, expected);
  }
}

// Every link must flip once. The saved pointer protects the untouched suffix.
for (const a of words([0,-1], 8)) {
  const steps = check("list", [a.join(",")], a.slice().reverse());
  let changed = 0;
  for (const {view: v, line} of steps) {
    if (line === 4 || line === 5) {
      assert.equal(v.curr, changed);
      assert.equal(v.prev, changed > 0 ? changed-1 : null);
      assert.equal(v.saved, changed+1 < a.length ? changed+1 : null);
      if (line === 5) changed++;
    }
    if (line === 6 || line === 7) {
      assert.equal(v.prev, changed ? changed-1 : null);
      assert.equal(v.curr, changed < a.length ? changed : null);
      assert.equal(v.saved, v.curr);
    }
    for (let i = 0; i < a.length; i++) {
      const link = i < changed ? i-1 : i+1;
      assert.equal(v.next[i], link < 0 || link >= a.length ? null : link);
    }
  }
  assert.equal(changed, a.length);
  assert.equal(steps.at(-1).view.prev, a.length ? a.length-1 : null);
}

// All 677 ordered shapes of height <= 4. Compute height independently by layers.
function shapes(depth) {
  if (!depth) return [null];
  const smaller = shapes(depth-1);
  return [null, ...smaller.flatMap(l => smaller.map(r => [l,r]))];
}
function height(root) {
  let level = root ? [root] : [], count = 0;
  while (level.length) {
    level = level.flat().filter(Boolean);
    count++;
  }
  return count;
}
for (const root of shapes(4)) {
  const q = [root], serialized = [], heights = [];
  for (const item of q) {
    serialized.push(item ? "0" : "null");  // Repeated values must not merge nodes.
    if (item) {
      heights.push(height(item));
      q.push(...item);
    }
  }
  const steps = check("tree", [serialized.join(",")], height(root));
  const done = heights.map(() => null);
  let empty = 0;
  for (const {view: v} of steps) {
    for (let j = 1; j < v.stack.length; j++) {
      const parent = v.nodes[v.stack[j-1]];
      assert.ok(v.stack[j] === parent.left || v.stack[j] === parent.right);
    }
    if (v.active === null) empty++;
    else {
      assert.equal(v.active, v.stack.at(-1));
      assert.equal(done[v.active], null);
      if (v.returning) {
        const {left,right} = v.nodes[v.active];
        for (const k of [left,right]) if (k !== null) assert.notEqual(done[k], null);
        done[v.active] = heights[v.active];
      }
    }
    assert.deepEqual(v.depths, done);
  }
  assert.deepEqual(done, heights);
  assert.equal(empty, heights.length+1);
}

// Floyd–Warshall gives an independent all-pairs distance oracle. Among shortest
// paths, visiting ascending neighbours first picks the lexicographically first.
function graph(size, edges, start, goal) {
  const ids = Array.from({length:size}, (_,i) => i);
  const d = ids.map(i => ids.map(j => i === j ? 0 : Infinity));
  for (const [a,b] of edges) d[a][b] = d[b][a] = 1;
  for (const k of ids) for (const i of ids) for (const j of ids) {
    d[i][j] = Math.min(d[i][j], d[i][k]+d[k][j]);
  }
  const path = [];
  if (Number.isFinite(d[start][goal])) {
    path.push(start);
    while (path.at(-1) !== goal) {
      const v = path.at(-1);
      path.push(ids.find(u => d[v][u] === 1 && d[u][goal] === d[v][goal]-1));
    }
  }
  const raw = [String(size), edges.map(e => e.join("-")).join(","), String(start), String(goal)];
  const steps = check("graph", raw, path);
  for (const {view: v} of steps) {
    assert.equal(v.queue.length, new Set(v.queue).size);
    if (v.path.length) {
      if (v === steps.at(-1).view) {
        assert.equal(v.edge, null);
        assert.equal(v.active, null);
      } else {
        // During reconstruction the path grows backwards. Only the next
        // predecessor edge is active; a start vertex has no predecessor.
        const u = v.path.at(-1);
        assert.deepEqual(v.path, path.slice(-v.path.length).reverse());
        assert.equal(v.active, v.parent[u]);
        assert.deepEqual(v.edge, u === start ? null : [u,v.parent[u]]);
      }
    } else if (v.edge) {
      assert.equal(v.active, v.edge[0]);
    }
    let prior = -1;
    for (const id of v.queue) {
      assert.ok(v.dist[id] !== null && v.dist[id] >= prior);
      prior = v.dist[id];
    }
    if (v.edge) assert.equal(d[v.edge[0]][v.edge[1]], 1);
    for (const u of ids) {
      if (v.dist[u] !== null) assert.equal(v.dist[u], d[start][u]);
      const p = v.parent[u];
      if (v.dist[u] === null || u === start) assert.equal(p, null);
      else {
        assert.equal(d[u][p], 1);
        assert.equal(v.dist[p]+1, v.dist[u]);
      }
    }
  }
  assert.deepEqual(steps.at(-1).view.path, path);
}
for (let size = 1; size <= 4; size++) {
  const edges = [];
  for (let i = 0; i < size; i++) for (let j = 0; j < i; j++) edges.push([i,j]);
  for (let mask = 0; mask < 2**edges.length; mask++) {
    const selected = edges.filter((e,i) => mask & (1 << i)).reverse();
    for (let s = 0; s < size; s++) for (let g = 0; g < size; g++) graph(size, selected, s, g);
  }
}
graph(8, Array.from({length:7}, (_,i) => [i,i+1]), 7, 0);

// Shortest paths in the graph of reachable sums avoid using the DP recurrence.
for (let mask = 0; mask < 63; mask++) {
  const coins = [6,5,4,3,2,1].filter(c => mask & (1 << (c-1)));
  const best = Array(16).fill(null), q = [0];
  best[0] = 0;
  for (const i of q) for (const coin of coins) {
    if (i+coin < best.length && best[i+coin] === null) {
      best[i+coin] = best[i]+1;
      q.push(i+coin);
    }
  }
  for (let amount = 0; amount <= 15; amount++) {
    const steps = check("dp", [coins.join(","), String(amount)], best[amount] ?? -1);
    for (const {view: v} of steps) {
      for (let k = 0; k < v.i; k++) assert.equal(v.table[k], best[k]);
      for (let k = v.i+1; k <= amount; k++) assert.equal(v.table[k], null);
      if (v.from !== null) {
        assert.ok(v.from >= 0 && v.from < v.i);
        assert.equal(v.from + v.coin, v.i);
      }
    }
    assert.deepEqual(steps.at(-1).view.table, best.slice(0,amount+1));
  }
}
console.log("PASS 八类算法", valid, "组计算与中间状态，", rejected, "组非法输入");
