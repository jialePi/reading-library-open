"use strict";

// Compare the browser calculations with the two examples printed on GitHub.
// No DOM, network access, answer files or personal records are needed.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const models = require("../../web/case-models.js");
const root = path.resolve(__dirname, "../知识体系补全/实例课");
const courses = fs.readdirSync(root).filter(name => /^M\d\d$/.test(name)).sort();
assert.deepEqual(Object.keys(models).sort(), courses);
let checked = 0, trials = 0;
for (const code of courses) {
  const lessons = fs.readdirSync(path.join(root, code)).filter(name => /^\d\d\.md$/.test(name)).sort();
  assert.equal(models[code].length, lessons.length, code);
  for (const [i, file] of lessons.entries()) {
    const name = code + "/" + file;
    const text = fs.readFileSync(path.join(root, code, file), "utf8").replace(/\r\n/g, "\n");
    const section = text.split("\n## 换数据试试\n")[1].split("\n## 独立练习\n")[0];
    const expected = Array.from(section.matchAll(/^\x60{3}text\n([\s\S]*?)^\x60{3}$/gm), m => m[1].trim());
    const {fields, run} = models[code][i];
    assert.equal(expected.length, 2, name);
    assert.equal(run.length, fields.length, name);
    const vectors = [3,4].map(k => fields.map(f => f[k]));
    assert.notDeepEqual(vectors[0], vectors[1], name);
    fields.forEach(([label, min, max, base, alt]) => {
      assert.ok([min, max, base, alt].every(Number.isSafeInteger) && min < max, name);
      assert.ok(base >= min && alt >= min && base <= max && alt <= max, name);
      assert.ok(section.includes("|" + [label,base,alt].join("|") + "|"), name);
    });
    for (let bits = 0; bits < 2 ** fields.length; bits++) {
      vectors.push(fields.map((f, j) => f[1 + ((bits >> j) & 1)]));
    }
    // Also vary one coordinate around the worked example, including near zero.
    fields.forEach(([,low,high], j) => {
      for (const n of [low, low+1, -1, 0, 1, high-1, high]) {
        if (n < low || n > high) continue;
        const row = vectors[0].slice();
        row[j] = n;
        vectors.push(row);
      }
    });
    vectors.forEach((values, index) => {
      const result = run(...values);
      const label = name + " " + JSON.stringify(values);
      assert.ok(typeof result === "string" && result.trim(), label);
      assert.doesNotMatch(result, /NaN|Infinity|undefined|\[object Object\]/, label);
      if (index < 2) assert.equal(result.trim(), expected[index], label);
      trials++;
    });
    checked++;
  }
}
console.log("PASS", courses.length, "门课，", checked, "个互动算例，", trials, "组输入");
