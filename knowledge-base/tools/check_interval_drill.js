"use strict";
const assert = require("node:assert/strict");
const drill = require("../../web/interval-drill.js");
let cases = 0;
function visit(a) {
  if (a.length) {
    const sums = [];
    for (let l = 0; l < a.length; l++) {
      for (let r = l + 1; r <= a.length; r++) {
        const total = a.slice(l, r).reduce((x, y) => x + y, 0);
        assert.equal(drill.range(a, l, r), total);
        sums.push({total, length: r - l});
      }
    }
    assert.equal(drill.largest(a), Math.max(...sums.map(x => x.total)));
    if (a.every(x => x > 0)) {
      for (const t of [1, 4, 7, 20]) {
        const hits = sums.filter(x => x.total >= t);
        assert.equal(drill.shrink(a, t), hits.length ? Math.min(...hits.map(x => x.length)) : 0);
      }
    }
    cases++;
  }
  if (a.length < 5) for (const v of [-2, -1, 0, 1, 2, 4]) visit([...a, v]);
}
visit([]);
visit(drill.input);
assert.deepEqual(Object.values(drill.solutions).map(s => s.result), [6, 2, 15]);
assert.equal(drill.shrink([2, -2, 4], 4), 3);
assert.equal(drill.largest([-2, -3, -1, -2, -4, -3]), -1);
for (const id of ["c", "a", "b"]) {
  const {method, key} = drill.solutions[id];
  assert.deepEqual(drill.mark(id, method, key), {method: true, key: true});
  assert.deepEqual(drill.mark(id, "other", key), {method: null, key: true});
  assert.deepEqual(drill.mark(id, method, "unknown"), {method: true, key: false});
}
console.log("PASS interval choices and exhaustive arrays", cases);
