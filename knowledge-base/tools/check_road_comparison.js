"use strict";
const assert = require("node:assert/strict");
const {directedTrace} = require("../../web/road-comparison.js");

function enumerate(edges, start, goal) {
  const paths = [];
  function visit(path, minutes) {
    const name = path.at(-1);
    if (name === goal) {
      paths.push({path, minutes, hops: path.length - 1});
      return;
    }
    for (const [a,b,w] of edges) {
      if (name === a && !path.includes(b)) visit([...path,b], minutes + w);
    }
  }
  visit([start], 0);
  return paths;
}

let checks = 0;
for (let mask = 0; mask < 4096; mask++) {
  let index = 0;
  const edges = [];
  for (let a = 0; a < 4; a++) {
    for (let b = 0; b < 4; b++) {
      if (a !== b && (mask & (1 << index++))) edges.push([a,b,(mask + 3*a + b) % 7]);
    }
  }
  for (const [start, goal] of [[0,3],[2,1],[1,1]]) {
    const paths = enumerate(edges, start, goal);
    for (const weighted of [false,true]) {
      const t = directedTrace(edges,start,goal,weighted);
      const metric = weighted ? "minutes" : "hops";
      assert.equal(t[metric], Math.min(...paths.map(p => p[metric])));
      if (paths.length) {
        assert.ok(paths.some(p => p.path.join() === t.path.join() && p.minutes === t.minutes));
      } else {
        assert.deepEqual(t.path, []);
      }
      checks++;
    }
  }
}
const roads = [["店","仓",9],["店","桥",2],["桥","仓",3],["仓","站",1]];
const run = weighted => directedTrace(roads,"店","站",weighted);
assert.equal(run(false).minutes, 10);
assert.equal(run(true).minutes, 6);
assert.deepEqual(run(true).frames.map(f => f.dist.get("仓")), [undefined,9,5,5,5]);
assert.deepEqual(run(false).frames[2].parent.get("仓"), ["店",9]);
assert.deepEqual(run(true).frames[2].parent.get("仓"), ["桥",3]);
roads[0][2] = 5;
assert.deepEqual(run(true).path, ["店","仓","站"]);
assert.equal(run(true).minutes, 6);
roads[0][2] = -1;
assert.throws(() => run(true), /非负/);
console.log("PASS", checks, "directed shortest-path comparisons and workshop cases");
