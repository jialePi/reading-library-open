"use strict";

// Use exactly the browser's worker protocol. The worker cannot import the
// visualization engine and must accept the same public inputs independently.
const assert = require("node:assert/strict");
const {readFileSync} = require("node:fs");
const {join} = require("node:path");
require("../../web/algorithm-models.js");
// Only these models have paired submissions in the lesson worker.
// All traces, including paper exercises, are checked by check_algorithm_models.js.
const graded = ["window", "list", "tree", "graph", "dp"];
const models = globalThis.algorithmModels.filter(model => graded.includes(model.id));
assert.deepEqual(models.map(model => model.id), graded);
delete globalThis.algorithmModels;
let response;
globalThis.self = {postMessage(result) { response = result; }};
require("../../web/judge-worker.js");

function send(data) {
  response = null;
  self.onmessage({data});
  assert.ok(response && typeof response.passed === "boolean");
  return response;
}

const solutions = {};
for (const model of models) {
  solutions[model.id] = model.code.join("\n");
  // Extract the independent exercise function without the CPython test
  // harness or node class. The browser already supplies the node objects.
  const answer = readFileSync(join(__dirname, "../answers/算法推演",model.id + ".md"),"utf8").replaceAll("\r\n","\n");
  const fn = answer.match(/^def [\s\S]*?\n\n/m)[0];
  solutions[model.id + "_extra"] = (model.id === "graph" ? "from collections import deque\n" : "") + fn;
}

function attempt(task,input,code = solutions[task], mode = "run") {
  return send({task,input,code,mode,trace:true});
}
function valid(task,input,expected) {
  const r = attempt(task,input);
  assert.ok(r.passed, JSON.stringify([task,input,r.message,r.actual]));
  assert.equal(r.total,1);
  assert.deepEqual(r.input,input);
  assert.equal(r.actual,expected);
  return r;
}
function rejected(task,input,code,reason = "wrong") {
  const r = attempt(task,input,code);
  assert.equal(r.reason,reason,JSON.stringify([task,input,r.reason,r.message]));
  assert.ok(!r.passed && r.line > 0 && r.message);
  return r;
}

let suiteCount = 0, compared = 0, invalid = 0;
for (const [task,code] of Object.entries(solutions)) {
  const model = models.find(m => m.id === task.split("_")[0]);
  const suite = attempt(task,undefined,code,"test");
  assert.ok(suite.passed && suite.passedCount === suite.total && suite.total > 5,task);
  suiteCount += suite.total;
  const bad = code.slice(0,code.indexOf(":") + 1) + "\n    return False";
  const first = attempt(task,undefined,bad,"test");
  assert.equal(first.reason,"wrong");
  assert.equal(first.passedCount,0);
  assert.equal(first.actual,"False");
  assert.ok(first.trace.length && first.trace.at(-1).line === first.line);
  assert.ok(first.input.every(v => typeof v === "string"));
  model.run(first.input.slice(0,model.fields.length));
  const replay = rejected(task,first.input,bad);
  for (const key of ["actual","expected","trace","line"]) assert.deepEqual(replay[key],first[key]);
}

function cross(id,input) {
  const result = models.find(m => m.id === id).run(input).result;
  const expected = JSON.stringify(result).replaceAll(",",", ");
  const r = valid(id,input,expected);
  assert.equal(r.expected,expected);
  assert.ok(r.trace.length && r.trace.every(frame => frame.line >= 1 && frame.vars));
  compared++;
}
for (const m of models) for (const p of m.presets) cross(m.id,p.values);
for (let n = 0; n <= 8; n++) {
  const raw = Array.from({length:n}, (_,i) => (i % 3) + 1).join("，");
  cross("list",[raw]);
  for (let k = 0; k <= 10; k++) {
    assert.ok(attempt("list_extra",[raw,String(k)]).passed);
  }
  for (const goal of [1,3,5,8,14,9999]) cross("window",[raw,String(goal)]);
}
for (const text of ["[ 1，-99,空,2,#,0 ]","3,none,2,1,3","0,0,0", "null", ""]) cross("tree",[text]);
for (let mask = 0; mask < 64; mask++) {
  const edges = ["1-3","0-3","2-1","0-2","2-3","0-1"].filter((_,i) => mask & (1 << i));
  cross("graph",["4",edges.join(","),"2","0"]);
}
for (const coins of ["","99","1,3,4","5,2","9,8,6,4,2"]) {
  for (let n = 0; n <= 15; n++) cross("dp",[coins,String(n)]);
}

const invalidInputs = {
  window: [["0","2"],["1","0"],["1,,2","5"],["100","1"],["1","10000"],["1.5","8"],["1","1e2"],["1,".repeat(12)+"1","1"]],
  list: [["1,".repeat(8)+"2"],["-100"],["1 3"],["3,"]],
  tree: [["null,2"],["1,#,空,3"],["1,2,#,3,#,4,#,5"],["x"],["#,".repeat(31)+"#"]],
  graph: [["9","","0","0"],["3","1-2,2-1","0","1"],["1","0-0","0","0"],["2","0-2","0","1"],["2","","1","2"]],
  dp: [["1,2,3,4,5,6","3"],["0","1"],["1,1","2"],["1","-1"],["1","16"],["1",""]]
};
for (const m of models) {
  for (const bad of [...invalidInputs[m.id],["1".repeat(513),...m.presets[0].values.slice(1)],[],null,[12],"bad"]) {
    assert.throws(() => m.run(bad));
    const r = attempt(m.id,bad);
    assert.equal(r.actual,"InputError");
    assert.ok(!r.running && r.line === 0 && !r.trace.length);
    invalid++;
  }
}
for (const k of ["-1","10000","1.2","1+2",0]) assert.equal(attempt("list_extra",["2,2",k]).actual,"InputError");

valid("window_extra",["2,5,2,5","7"],"(0, 2)");
valid("window_extra",["[]","1"],"None");
rejected("window_extra",["2,5,2,5","7"],solutions.window_extra.replace("left < answer","left <= answer"));
valid("tree_extra",["1,#,2,#,3"],"3");
valid("tree_extra",["1,2,3,4,5"],"2");
valid("tree_extra",["[]"],"0");
valid("graph_extra",["6","0-1,0-2,1-3,2-3,2-4,4-5,3-5","0","5"],"(3, 3)");
valid("graph_extra",["2","","1","0"],"(-1, 0)");
valid("graph_extra",["1","","0","0"],"(0, 1)");
valid("dp_extra",["2","3"],"None");
valid("dp_extra",["[]","0"],"[]");
for (const plan of ["[2,4]","[4,2]","[3,3]"])
  assert.ok(attempt("dp_extra",["2,3,4","6"],"def coin_plan(c,n): return " + plan).passed);
for (const plan of ["[2,2,2]","[1,5]","[True,5]","[3,4]","(3,3)","None"])
  rejected("dp_extra",["2,3,4","6"],"def coin_plan(c,n): return " + plan);
rejected("dp_extra",["1,5","6"],"def coin_plan(c,n): return [True,5]");
rejected("graph",["4","0-2,1-3,2-3,0-1","0","3"],"def shortest_path(g,a,b): return [0,2,3]");
rejected("graph_extra",["1","","0","0"],"def route_count(g,a,b): return [0,1]");
rejected("window",["2","1"],"def shortest(a,t): return 1.0");
rejected("window",["2","1"],"def shortest(a,t):\n    a[0] = 3\n    return 1");
rejected("graph",["1","","0","0"],"def shortest_path(g,a,b):\n    g[0].append(0)\n    return [0]");
rejected("dp",["2","2"],"def min_coins(c,n):\n    c.pop()\n    return 1");

// Values alone cannot distinguish reversed duplicate nodes. Cycles and stale
// pointers must yield a diagnostic without traversing forever.
const duplicate = rejected("list",["7,7"],"def reverse(head): return head");
assert.equal(duplicate.actual,duplicate.expected);
assert.match(duplicate.message,/#1 → #0.*#0 → #1/);
const links = valid("list",["7,7"],"[7, 7]").trace;
assert.match(links.find(f => f.line === 5).vars.curr,/next=#1/);
assert.match(links.find(f => f.line === 6).vars.curr,/next=None/);
rejected("list",["1,2"],"def reverse(head): return [2,1]");
rejected("list_extra",["7,7,9","2"],"def reverse_prefix(head,k): return head");
valid("list_extra",["7,7,9","0"],"[7, 7, 9]");
valid("list_extra",["7,7,9","9999"],"[9, 7, 7]");
assert.match(rejected("list",["1"],"def reverse(h):\n    h.next = h\n    return h").message,/环/);
for (const statement of ["h.value = 8","h.left = h","h.next = 1","return h.next.value"]) {
  const r = rejected("list",["1"],"def reverse(h):\n    " + statement,"runtime");
  assert.equal(r.line,2);
}
rejected("tree",["1"],"def depth(h):\n    h.left = h","runtime");
rejected("list",["1"],"def reverse(h): return h.constructor","unsupported");
rejected("tree",["1"],"def depth(h): return h.__proto__","unsupported");
rejected("tree",["1"],"import sys\ndef depth(h): return 1","unsupported");
rejected("list",["1"],"def reverse(h)\n    return h","syntax");
assert.equal(attempt("dp",["2","0"],"def other(): pass").reason,"missing");
assert.equal(attempt("dp",["2","0"],"#".repeat(12001)).actual,"LengthLimit");

// The trace is from this learner's source, before each statement. It must
// survive shadowing, cyclic lists and iterators without advancing any of them.
const learner = "def shortest(a,t):\n    mine = iter(a)\n    cycle = []\n    cycle.append(cycle)\n    first = next(mine)\n    return first";
const tracked = attempt("window",["1,5","1"],learner);
assert.ok(tracked.passed);
assert.deepEqual(tracked.trace.map(f => f.line),[2,3,4,5,6]);
assert.equal(tracked.trace[2].vars.cycle,"[]");
assert.match(tracked.trace[3].vars.cycle,/…/);
assert.equal(tracked.trace.at(-1).vars.first,"1");
assert.equal(tracked.trace.at(-1).vars.mine,"<iterator>");
const plain = send({task:"window",code:learner,mode:"run",input:["1,5","1"]});
const {trace,traceTruncated,...withoutPlayback} = tracked;
assert.deepEqual(plain,withoutPlayback);
const later = attempt("window",undefined,"def shortest(a,t): return 2","test");
assert.ok(later.passedCount > 0 && !later.passed);
assert.deepEqual(later.trace,rejected("window",later.input,"def shortest(a,t): return 2").trace);
const bounded = attempt("window",["2","1"],"def shortest(a,t):\n    for j in range(500):\n        step = j\n    return 1");
assert.ok(bounded.passed && bounded.traceTruncated && bounded.trace.length === 192);
assert.equal(bounded.trace[0].line,2);
assert.equal(bounded.trace.at(-1).vars.step,"499");
const timeout = rejected("list",["2"],"def reverse(h):\n    while h: pass","timeout");
assert.ok(timeout.traceTruncated && timeout.trace.length === 192);
assert.ok(!attempt("tree",["null"],"def broken(","run").trace.length);
const fault = rejected("tree",["1"],"def depth(n):\n    if n is None: return 0\n    return depth(n.left) + 1 // 0","runtime");
assert.equal(fault.line,3);
assert.equal(fault.actual,"ZeroDivisionError");
for (const [task,input,code] of [
  ["first_peak","3,1","def first_peak(raw): return 1"],
  ["snapshot","[[1]]","def snapshot(rows): return [rows[0][:]]"],
  ["max_nonempty","[-1]","def max_nonempty(values): return values[0]"],
  ["equal_range","[1], 1","def equal_range(a,x): return (0,1)"]
]) {
  const r = attempt(task,input,code);
  assert.ok(r.passed && r.input === input && r.trace.length === 1 && r.trace[0].line === 1,task);
  const untraced = send({task,input,code,mode:"run"});
  assert.ok(untraced.passed && !("trace" in untraced));
}

console.log("PASS 十道讲义题",suiteCount,"组自测，",compared,"组推演交叉验证，",invalid,
  "组非法输入，节点身份、并列解、错误定位、回放上限与旧判题协议");
