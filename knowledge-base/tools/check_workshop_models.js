"use strict";

const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const workshopModels = require("../../web/workshop-models.js");

// Check every input the sliders can emit, including mixed presets and endpoints.
let runs = 0;
for (const [code, model] of Object.entries(workshopModels)) {
  assert.match(code, /^[A-Z][0-9]{2}$/);
  const lesson = path.join(__dirname, "..", "知识体系补全", "工程实战", code + ".md");
  assert.ok(fs.readFileSync(lesson, "utf8").includes("<summary>分步推演"), code);
  for (const field of ["title", "context", "task"]) assert.ok(model[field]?.trim(), code);
  assert.ok(model.fields.length && model.fields.length <= 3, code);
  let combinations = [[]];
  for (const [name, min, max, initial, comparison] of model.fields) {
    assert.ok(name && [min, max, initial, comparison].every(Number.isInteger), code);
    assert.ok(min < max && [initial, comparison].every(v => min <= v && v <= max), code);
    const values = Array.from({length: max - min + 1}, (_, i) => i + min);
    combinations = combinations.flatMap(args => values.map(n => [...args, n]));
  }
  for (const args of combinations) {
    const id = code + " " + args.join("/");
    const output = model.run(...args);
    const {heads, rows, result, why} = output;
    assert.ok(heads.length && heads.length <= 8 && rows.length >= 2 && rows.length <= 8, id);
    assert.ok(result.trim() && why.trim(), id);
    for (const [name, cells] of rows) {
      assert.ok(name && cells.length === heads.length, id);
      for (const cell of cells) {
        const [label, shade] = Array.isArray(cell) ? cell : [cell, ""];
        assert.ok(typeof label === "string" && label.length, id + " cell " + JSON.stringify(cell));
        assert.ok(["", "cool", "mark", "dim", "warn"].includes(shade), id);
      }
    }
    assert.doesNotMatch(JSON.stringify([heads, rows, result, why]), /NaN|Infinity|undefined/, id);
    runs++;
  }
}

// A02
{
  for (let i = 1; i <= 4; i++) {
    const data = workshopModels.A02.run(i).data;
    assert.equal(data.first + data.rest, "A课B");
    assert.equal(data.pending, [0, 1, 2, 0][i - 1]);
  }
}

// A05
{
  for (let miss = 1; miss <= 6; miss++) {
    for (let last = 0; last <= 12; last++) {
      const actual = workshopModels.A05.run(miss, last).data;
      const records = [0, 8, 4, 8, 6, last].map((v, i) => i + 1 === miss ? null : v);
      const known = records.filter(v => v !== null);
      assert.equal(actual.count, 5);
      assert.equal(actual.total, known.reduce((a, b) => a + b, 0));
      assert.equal(actual.peak, Math.max(...known));
      assert.equal(actual.first, records.indexOf(actual.peak) + 1);
      assert.equal(actual.ordinal, known.indexOf(actual.peak) + 1);
      for (let i = 0; i < 6; i++) {
        const prefix = records.slice(0, i + 1);
        const valid = prefix.filter(v => v !== null);
        const maximum = valid.length ? Math.max(...valid) : null;
        assert.equal(actual.steps[i].first, valid.length ? prefix.indexOf(maximum) + 1 : null);
        assert.equal(actual.steps[i].count, valid.length);
      }
    }
  }
}

// A07
{
  for (let l = 1; l <= 3; l++) {
    for (let r = 0; r <= 2; r++) {
      for (let keep = 0; keep <= 1; keep++) {
        const {before, after} = workshopModels.A07.run(l, r, keep).data;
        assert.equal(before.count, r ? 3 : 2);
        assert.equal(before.bytes.length, 3 + Number(l === 3) + (r ? r + 1 : 0));
        assert.equal(after.bytes.length, before.bytes.length - 1 + keep);
        assert.equal(after.count, before.count - Number(!keep && (!r || (l === 2 && r === 1))));
        for (const state of [before, after]) {
          const text = state.bytes.map(v => v === "CR" ? "\r" : v === "LF" ? "\n" : v).join("");
          const records = text.match(/[^\r\n]*(?:\r\n|\r|\n|$)/g).filter(Boolean);
          assert.deepEqual(state.lines, records.flatMap((row, i) => Array(row.length).fill(i + 1)));
        }
      }
    }
  }
  assert.deepEqual(workshopModels.A07.run(2, 1, 0).data.after.lines, [1, 1, 1, 2]);
  assert.deepEqual(workshopModels.A07.run(3, 1, 0).data.after.lines, [1, 1, 1, 2, 3]);
}

// A08
{
  for (let s = 1; s <= 6; s++) {
    for (let n = 1; n <= 6; n++) {
      for (let x = 0; x <= 8; x++) {
        const m = workshopModels.A08.run(s, n, x).data;
        const starts = [0, 4, 5 + x, 8 + x, 15 + x, 17 + x, 20 + x];
        const kept = [];
        for (let i = 0; i < 6; i += s) kept.push(i + 1);
        const first = kept.filter(k => k <= n).pop();
        assert.deepEqual(m.starts, starts.slice(0, 6));
        assert.deepEqual(m.offsets, kept.map(k => starts[k - 1]));
        assert.equal(m.first, first);
        assert.equal(m.calls, n - first + 1);
        assert.ok(m.calls >= 1 && m.calls <= s);
        assert.equal(m.bytes, starts[n] - starts[first - 1]);
      }
    }
  }
  assert.equal(workshopModels.A08.run(3, 6, 0).data.bytes, 12);
  assert.equal(workshopModels.A08.run(4, 6, 0).data.bytes, 5);
}

// B03
{
  for (let start = 1; start <= 5; start++) {
    for (let amount = 1; amount <= 3; amount++) {
      for (let cap = 2; cap <= 5; cap++) {
        const data = workshopModels.B03.run(start, amount, cap).data;
        const load = [2, 2, 3, 1, 1, 1, 0];
        load[start] += amount;
        load[start + 1] += amount;
        const peak = Math.max(...load);
        assert.deepEqual(data.load, load);
        assert.equal(data.peak, peak);
        assert.equal(data.duration, load.filter(n => n === peak).length);
        assert.equal(data.total, 10 + 2 * amount);
        assert.deepEqual(data.need, load.map(n => Math.max(0, n - cap)));
        assert.equal(data.extra, load.reduce((s, n) => n > cap ? s + n - cap : s, 0));
        assert.deepEqual(data.changes, [...load, 0].map((n, t) => n - (load[t - 1] || 0)));
      }
    }
  }
  assert.equal(workshopModels.B03.run(3, 2, 3).data.extra, 0);
  assert.equal(workshopModels.B03.run(2, 2, 3).data.extra, 2);
}

// B07
{
  for (let start = 0; start <= 1; start++) {
    for (let second = 4; second <= 9; second++) {
      for (let fourth = 3; fourth <= 9; fourth++) {
        const {data, rows} = workshopModels.B07.run(start, second, fourth);
        const jobs = [[0, 7], [start, second], [1, 6], [2, fourth], [3, 7]];
        const expected = [];
        let total = 0;
        for (const [i, [a, b]] of jobs.entries()) {
          for (const [j, [c, d]] of jobs.entries()) {
            if (a >= c || b <= d) continue;
            total += b - d;
            expected.push("甲乙丙丁戊"[i] + "甲乙丙丁戊"[j]);
            assert.equal(rows[i][1][j][0], b - d + "分");
          }
        }
        assert.deepEqual(Array.from(data.pairs), expected);
        assert.equal(data.sum, total);
        assert.equal(data.sameBatch, 1);
        assert.equal(data.sameFinish, rows.flatMap(r => r[1]).filter(c => c[0] === "同完").length);
        assert.ok(data.pairs.includes("甲丙"));
      }
    }
  }
  assert.ok(workshopModels.B07.run(0, 8, 5).data.pairs.includes("乙丙"));
  assert.ok(!workshopModels.B07.run(1, 8, 5).data.pairs.includes("乙丙"));
}

// C02
{
  for (let padding = 0; padding <= 4; padding++) {
    for (let row = 1; row <= 4; row++) {
      for (let start = 0; start <= 12; start++) {
        const {visits, misses} = workshopModels.C02.run(padding, row, start).data;
        assert.equal(visits.length, 8);
        const history = [];
        let count = 0;
        for (let i = 0; i < 8; i++) {
          const a = 4 * start + 4 * Math.floor(i / 2) + i % 2 * row * (64 + 4 * padding);
          const block = a >> 4;
          const prior = history.find(b => (b & 3) === (block & 3));
          const state = prior === block ? "命中" : history.includes(block) ? "重取" : "首次";
          assert.deepEqual(visits[i], {address: a, block, slot: block & 3, old: prior ?? null, state});
          if (state !== "命中") count++;
          history.unshift(block);
        }
        assert.equal(misses, count);
      }
    }
  }
  assert.equal(workshopModels.C02.run(0, 4, 0).data.misses, 8);
  assert.equal(workshopModels.C02.run(1, 4, 0).data.misses, 2);
}

// C03
{
  for (let a = 0; a < 8; a++) {
    for (let b = 0; b < 8; b++) {
      for (const pid of [0, 1]) {
        const {shots, faults, copies} = workshopModels.C03.run(a, b, pid).data;
        const same = (a < 4) === (b < 4);
        assert.equal(copies, same ? 1 : 2);
        assert.equal(faults, same && pid === 0 ? 1 : 2);
        const p = Array.from("ABCDEFGH"), q = p.slice();
        p[a] = "x";
        assert.equal(shots[1].pages.join(""), p.join("") + q.join(""));
        (pid ? q : p)[b] = "y";
        assert.equal(shots[2].pages.join(""), p.join("") + q.join(""));
        assert.equal(shots[2].action, !same ? "复制页" : pid ? "只解保护" : "直接写");
        assert.deepEqual(shots.map(s => s.count), [2, 3, 2 + copies]);
        assert.equal(new Set(shots[2].mapping.join("、").split("、")).size, 2 + copies);
      }
    }
  }
}

// C08
{
  for (let q = 1; q <= 8; q++) {
    for (let c = 0; c <= 3; c++) {
      for (let a = 2; a <= 10; a++) {
        const d = workshopModels.C08.run(q, c, a).data;
        const switches = q === 1 ? (a === 2 ? 4 : 5) : a <= q ? 2 : 3;
        const bFirst = Math.min(a, q) + c;
        const cFirst = bFirst + Math.min(2, q) + c;
        const total = a + 3 + switches * c;
        const aEnd = a <= q ? a : q === 1 && a === 2 ? 4 + 3 * c : total;
        const bEnd = q === 1 ? 5 + 4 * c : bFirst + 2;
        assert.deepEqual(d.first, [0, bFirst, cFirst]);
        assert.deepEqual(d.end, [aEnd, bEnd, cFirst + 1]);
        assert.deepEqual(d.wait, [aEnd - a, bEnd - 2, cFirst]);
        assert.deepEqual(d.turns, [Math.ceil(a / q), Math.ceil(2 / q), 1]);
        assert.equal(d.switches, switches);
        assert.equal(d.now, total);
      }
    }
  }
}

// D04
{
  {
    const simulate = (duration, deadline, seats) => workshopModels.D04.run(duration, deadline, seats).data;
    const original = simulate(3, 5, 1);
    assert.deepEqual(original.plain.accepted.map(x => x.name), ["A", "B", "D"]);
    assert.equal(original.plain.good, 1);
    assert.deepEqual(original.checked.accepted.map(x => x.name), ["A", "C", "D"]);
    assert.equal(original.checked.good, 3);
    assert.equal(original.checked.rejected.B, "超时");
    assert.deepEqual(simulate(2, 5, 1).checked, simulate(2, 5, 1).plain);
    assert.deepEqual(simulate(1, 6, 0).plain.accepted.map(x => x.name), ["A", "D"]);
    for (let duration = 1; duration <= 3; duration++) {
      for (let deadline = 4; deadline <= 6; deadline++) {
        for (let seats = 0; seats <= 2; seats++) {
          const {plain, checked} = simulate(duration, deadline, seats);
          assert.ok(checked.accepted.every(x => !x.late));
          for (const plan of [plain, checked]) {
            assert.equal(plan.accepted.length + Object.keys(plan.rejected).length, 4);
            assert.ok(plan.accepted.every(x => x.at <= x.start && x.end <= 8));
            for (let t = 0; t < 8; t++) {
              assert.ok(plan.accepted.filter(x => x.start <= t && t < x.end).length <= 1);
              assert.ok(plan.accepted.filter(x => x.at <= t && t < x.start).length <= seats);
            }
          }
        }
      }
    }
  }
}

// D07
{
  {
    const check = (received, end) => workshopModels.D07.run(received, end).data;
    assert.deepEqual(check(14, 14).possible, [2, 3, 4]);
    assert.equal(check(14, 14).decision, "甲的方向无法确定");
    assert.equal(check(16, 14).decision, "甲回程更久");
    assert.equal(check(18, 13).decision, "记录冲突");
    assert.equal(check(13, 12).decision, "甲两程相等");
    assert.equal(check(10, 17).decision, "甲去程更久");
    for (let b = 10; b <= 18; b++) {
      for (let d = 12; d <= 17; d++) {
        const expected = [];
        for (let x = -10; x <= 10; x++) {
          const aTimes = [0, 6 - x, 8 - x, 8];
          const bTimes = [10, b - x, b + 2 - x, d];
          const ordered = times => times.every((v, i) => i === 0 || times[i - 1] <= v);
          if (ordered(aTimes) && ordered(bTimes)) expected.push(x);
        }
        const actual = check(b, d);
        assert.deepEqual(actual.possible, expected);
        assert.equal(actual.upper - actual.lower, d - 12);
        assert.equal(actual.decision === "记录冲突", !expected.length);
      }
    }
  }
}

// D08
{
  {
    const run = (lag, stop, limit) => workshopModels.D08.run(lag, stop, limit).data;
    assert.deepEqual(run(4, 4, 3).lost, ["丙"]);
    assert.deepEqual(run(4, 5, 3).lost, []);
    assert.deepEqual(run(1, 5, 3).late, []);
    assert.deepEqual(run(0, 0, 3).late, ["甲", "乙", "丙", "丁"]);
    assert.deepEqual(run(5, 0, 6).lost, ["甲", "乙", "丙", "丁"]);
    for (let lag = 0; lag <= 5; lag++) {
      for (let stop = 0; stop <= 8; stop++) {
        for (let limit = 1; limit <= 6; limit++) {
          const {old, next, lost, late, earliest} = run(lag, stop, limit);
          assert.equal(earliest, [0, 2, 4, 4, 5, 6][lag]);
          assert.equal(old.length + next.length, 5);
          assert.equal(lost.length === 0 && lag <= stop, earliest <= stop);
          const ends = [2, 2, 4, 5, 6];
          const arrivals = [0, 0, 1, 3, 4];
          const names = ["戊", "甲", "乙", "丙", "丁"];
          assert.deepEqual(lost, names.filter((name, i) => i > 0 && arrivals[i] < lag && ends[i] > stop));
          assert.deepEqual(late, next.filter(x => x.end > x.at + limit).map(x => x.name));
          for (const machine of [old, next]) {
            assert.ok(machine.every((x, i) => x.start >= x.at && x.end <= 8 && (!i || x.start >= machine[i-1].end)));
          }
        }
      }
    }
  }
}

// E01
{
  for (let t = 0; t <= 4; t++) {
    for (let p = 0; p <= 4; p++) {
      const {data, rows} = workshopModels.E01.run(t, p);
      assert.equal(data.count, Math.max(1, t) * Math.max(1, p));
      assert.equal(data.minutes, 15 * t * Math.max(1, p));
      assert.equal(data.cents, 400 * p * Math.max(1, t));
      assert.equal(data.rawMinutes, 15 * t);
      assert.equal(data.rawCents, 400 * p);
      const cells = rows.flatMap(row => row[1].map(cell => cell[0]));
      assert.equal(cells.filter(s => s !== "—").length, data.count);
      assert.equal(cells.filter(s => s === "两项重").length, Math.max(0, t - 1) * Math.max(0, p - 1));
    }
  }
}

// E07
{
  for (let end = 1; end <= 8; end++) {
    for (let middle = 0; middle <= 6; middle++) {
      for (let start = 0; start <= 7; start++) {
        const {data, rows} = workshopModels.E07.run(end, middle, start);
        const delta = Array(9).fill(0);
        for (const point of [0, middle, start]) delta[point]++;
        for (const point of [end, middle + 2, 8]) delta[point]--;
        let n = 0, lines = 0, lost = 0;
        for (let day = 0; day < 8; day++) {
          n += delta[day];
          assert.equal(data.count[day], n);
          assert.equal(data.gaps.includes(day), n === 0);
          assert.equal(data.overlaps.includes(day), n > 1);
          assert.equal(rows.slice(0, 3).filter(row => row[1][day][0] === "生效").length, n);
          if (day % 2 === 0) {
            lines += n;
            if (!n) lost++;
          }
        }
        assert.equal(data.joined, lines);
        assert.equal(data.missed, lost);
        assert.equal(data.extra, lines - (4 - lost));
      }
    }
  }
  assert.deepEqual(workshopModels.E07.run(4, 2, 5).data, {
    count: [1,1,2,2,0,1,1,1], gaps: [4], overlaps: [2,3], missed: 1, extra: 1, joined: 4,
  });
  assert.equal(workshopModels.E07.run(2, 2, 4).data.count.every(n => n === 1), true);
  assert.equal(workshopModels.E07.run(8, 6, 0).data.count[7], 3);
}

// F03
{
  {
    const model = workshopModels.F03;
    assert.deepEqual(model.run(2, 80).data.byGain, [2, 3]);
    assert.deepEqual(model.run(2, 40).data.byGain, [3, 1]);
    assert.deepEqual(model.run(2, 41).data.byGain, [3, 2]);
    assert.equal(model.run(2, 80).data.saved, 1620);
    for (let n = 0; n <= 5; n++) {
      for (let e = 0; e <= 100; e++) {
        const data = model.run(n, e).data;
        const costs = [];
        for (let mask = 0; mask < 32; mask++) {
          const chosen = [-120, 500, 20*e - 300, 700, 0].filter((_, i) => mask & (1 << i));
          if (chosen.length <= n) costs.push(7100 - chosen.reduce((s, g) => s + g, 0));
        }
        assert.equal(data.cost, Math.min(...costs));
        assert.ok(data.byGain.every(i => data.gain[i] > 0));
        assert.equal(data.byRisk.length, n);
      }
    }
  }
}

// F07
{
  {
    const model = workshopModels.F07;
    const close = (x, y) => assert.ok(Math.abs(x - y) < 1e-10);
    assert.ok(model.run(3, 4, 1).data.next.micro > 200/205);
    assert.ok(model.run(4, 4, 1).data.next.micro < 200/205);
    assert.equal(model.run(0, 0, 0).data.next.macro, 0.5);
    assert.equal(model.run(0, 5, 0).data.next.micro, 1);
    for (let m = 0; m <= 20; m++) {
      for (let h = 0; h <= 5; h++) {
        for (let f = 0; f <= 3; f++) {
          const d = model.run(m, h, f).data;
          const predicted = 100 - m + h + f;
          close(d.next.micro, 2 * (100-m+h) / (105 + predicted));
          close(d.next.macro, (100-m)/(200-m) + h/(5+h+f));
          close(d.next.rare, (5+h+f)/(105+predicted));
          close(d.old.micro, 200/205);
          close(d.old.macro, 0.5);
          assert.equal(d.stats[3].fn, 5-h);
          assert.equal(d.stats[2].tp, 100-m);
        }
      }
    }
  }
}

// G02
{
  for (let cut = 1; cut <= 7; cut++) {
    for (let rounds = 0; rounds <= 3; rounds++) {
      const state = workshopModels.G02.run(cut, rounds).data;
      const viable = [1, 2, 3, 4, 5, 6, 7].filter(x =>
        state.probes.every(i => (i >= x) === (i >= cut)));
      assert.deepEqual(state.options, viable);
      assert.ok(state.low < cut && state.high >= cut);
      assert.ok(state.probes.length <= rounds);
      assert.equal(state.probes.length, new Set(state.probes).size);
      if (rounds === 3) assert.deepEqual(viable, [cut]);
      if (state.next !== null) {
        const onLeft = viable.filter(k => k <= state.next).length;
        assert.ok(Math.abs(2 * onLeft - viable.length) <= 1);
      }
    }
  }
  assert.deepEqual(workshopModels.G02.run(5, 3).data.probes, [3, 5, 4]);
  assert.deepEqual(workshopModels.G02.run(1, 3).data.probes, [3, 1]);
}

// G06
{
  for (let n = 0; n <= 6; n++) {
    for (let escape = 0; escape <= 1; escape++) {
      for (let closed = 0; closed <= 1; closed++) {
        const m = workshopModels.G06.run(n, escape, closed).data;
        const end = escape ? 5 : 3;
        const candidate = escape ? ["甲", "", "END", "乙"] : ["甲", ""];
        assert.equal(m.status, n >= end ? "交付" : closed ? "截断" : "等待");
        assert.deepEqual(m.lines, candidate.slice(0, n));
        assert.equal(m.stop, n >= end ? end : 0);
        assert.equal(m.left, Math.max(n - end, 0));
        assert.equal(m.steps.filter(s => s === "留存").length, m.left);
        assert.equal(m.steps.filter(s => s === (closed ? "缺失" : "未到")).length, 6 - n);
      }
    }
  }
  assert.deepEqual(workshopModels.G06.run(6, 0, 0).data.steps,
    ["台词", "台词", "结束", "留存", "留存", "留存"]);
}

// H02
{
  for (let x = 0; x <= 5; x++) {
    for (let y = 0; y <= 5; y++) {
      const {data, rows} = workshopModels.H02.run(x, y);
      const squared = q => (x - q) ** 2 + (y - q) ** 2;
      const options = [1, 1.5, 2, 2.5, 3, 3.5, 4];
      const closest = options.sort((a, b) => squared(a) - squared(b))[0];
      assert.equal(data.q, closest);
      assert.equal(data.t, (closest - 1) / 3);
      assert.ok(Math.abs(data.distance ** 2 - squared(closest)) < 1e-10);
      assert.match(rows[5 - y][1][x][0], /^P/);
      const labels = rows.flatMap(([, cells]) => cells.map(c => Array.isArray(c) ? c[0] : c));
      assert.equal(labels.filter(s => s.includes("邻")).length, Number.isInteger(closest) ? 0 : 2);
      assert.equal(labels.filter(s => s.includes("Q")).length, Number.isInteger(closest) ? 1 : 0);
    }
  }
  assert.ok(workshopModels.H02.run(5, 4).data.raw > 1);
  assert.ok(workshopModels.H02.run(0, 1).data.raw < 0);
}

// H06
{
  for (let c = 0; c <= 4; c++) {
    for (let x = 0; x <= 4; x++) {
      for (let y = 0; y <= 4; y++) {
        const {data, rows} = workshopModels.H06.run(c, x, y);
        const inside = c * y / 4 <= x && x <= 4 + (c - 4) * y / 4;
        const expected = inside ? 2 + 4 * x + (2 - c) * y : null;
        assert.equal(data.value, expected);
        assert.equal(data.values[y][x], expected);
        const [a, b, z] = data.w;
        assert.equal(a + b + z, 16);
        assert.equal(4 * b + z * c, 16 * x);
        assert.equal(4 * z, 16 * y);
        assert.equal(data.values[0][0], 2);
        assert.equal(data.values[0][4], 18);
        assert.equal(data.values[4][c], 10);
        assert.match(rows[4-y][1][x][0], inside ? /^P[ABC]?\d+$/ : /^P外$/);
      }
    }
  }
  assert.equal(workshopModels.H06.run(2, 1, 2).data.value, 6);
  assert.equal(workshopModels.H06.run(4, 1, 2).data.value, null);
}

// H08
{
  for (let early = 1; early <= 5; early++) {
    for (let late = 1; late <= 5; late++) {
      const fee = x => [0, 1, 1, 3, 6].reduce((s, t) => s + (x < t ? early * (t-x) : late * (x-t)), 0);
      const costs = Array.from({length: 7}, (_, x) => fee(x));
      for (let choice = 0; choice <= 6; choice++) {
        const {data, rows} = workshopModels.H08.run(early, late, choice);
        assert.deepEqual(Array.from(data.total), costs);
        assert.equal(data.best, Math.min(...costs));
        assert.equal(data.first, costs.indexOf(Math.min(...costs)));
        assert.deepEqual(Array.from(data.ties), costs.flatMap((v, t) => v === data.best ? [t] : []));
        assert.ok(data.change.every((n, x) => n === fee(x+1) - fee(x)));
        assert.equal(data.waiting[0], 11 * early);
        assert.equal(data.storage[6], 19 * late);
        assert.match(rows[4][1][choice][0], /^试约/);
      }
    }
  }
  assert.deepEqual(Array.from(workshopModels.H08.run(3, 2, 1).data.ties), [1, 2, 3]);
  assert.deepEqual(Array.from(workshopModels.H08.run(3, 1, 1).data.ties), [3]);
}

// H09
{
  for (let a = 5; a <= 9; a++) {
    for (let b = 5; b <= 9; b++) {
      for (let price = 3; price <= 8; price++) {
        const {data, rows} = workshopModels.H09.run(a, b, price);
        let peak = -1;
        const whole = [];
        for (let i = 0; i <= 27; i++) {
          for (let j = 0; j <= 27; j++) {
            if (2*i + j > 6*a || i + 2*j > 6*b) continue;
            peak = Math.max(peak, price*i + 4*j);
            if (i % 6 === 0 && j % 6 === 0) whole.push([i/6, j/6, (price*i + 4*j)/6]);
          }
        }
        whole.sort(([x, y, p], [u, v, q]) => q-p || x-u || y-v);
        assert.deepEqual([data.bx, data.by, data.best], whole[0]);
        assert.equal(data.sixths, peak);
        assert.equal(price*data.cx + 4*data.cy, peak);
        assert.ok(2*data.cx + data.cy <= 6*a && data.cx + 2*data.cy <= 6*b);
        assert.ok(Math.min(data.cx, data.cy) >= 0);
        assert.equal(rows[4-data.by][1][data.bx][0], data.best + "优");
      }
    }
  }
  assert.equal(workshopModels.H09.run(7, 8, 5).data.best, 22);
  assert.equal(workshopModels.H09.run(8, 8, 5).data.best, 23);
  assert.equal(workshopModels.H09.run(8, 8, 5).data.sixths, 144);
}

// I01
{
  for (let choice = 0; choice < 3; choice++) {
    const bytes = [
      [0, 3, 4, 5, 6, 7, 8, 11],
      [0, 3, 4, 5, 8, 9, 10, 13],
      [0, 3, 4, 5, 9, 10, 11, 14],
    ][choice];
    const units = choice === 2 ? [0, 1, 2, 3, 5, 6, 7, 8] : [0, 1, 2, 3, 4, 5, 6, 7];
    for (let index = 0; index < 7; index++) {
      const {data, rows} = workshopModels.I01.run(choice, index);
      assert.deepEqual(data.bytes, bytes);
      assert.deepEqual(data.units, units);
      assert.deepEqual(data.points, [0, 1, 2, 3, 4, 5, 6, 7]);
      assert.equal(data.selected, Array.from(['总="A"+价', '总="仓"+价', '总="🚲"+价'][choice])[index]);
      assert.deepEqual(rows[2][1][index], [String(bytes[index]), "mark"]);
      assert.deepEqual(rows[3][1][index + 1], [String(units[index + 1]), "cool"]);
    }
  }
}

// I06
{
  for (let a = 1; a <= 8; a++) {
    for (let b = 0; b <= 9; b++) {
      for (let op = 1; op <= 3; op++) {
        const d = workshopModels.I06.run(a, b, op).data;
        const inside = [a + b, a - b, a * b][op - 1];
        assert.equal(d.inner, inside);
        assert.equal(d.next, op === 3 ? inside : 9 - a);
        assert.equal(d.kept, [9 - a - b, 9 - a + b, 9 - a * b][op - 1]);
        assert.equal(d.bare, [9 - a + b, 9 - a - b, 9 - a * b][op - 1]);
        assert.equal(d.sameTree, op === 3);
        assert.equal(d.sameValue, op === 3 || b === 0);
        assert.equal(Math.abs(d.kept - d.bare), op === 3 ? 0 : 2 * b);
      }
    }
  }
}

// I08
{
  for (let n = 2; n <= 4; n++) {
    for (const save of [0, 1]) {
      for (let first = 1; first <= 5; first++) {
        const d = workshopModels.I08.run(n, save, first).data;
        const ref = ["BA", "BCA", "BCDA"][n - 2];
        assert.equal(d.target.join(""), ref);
        assert.equal(d.got.join(""), save ? ref : ref.slice(0, -1) + "B");
        assert.equal(d.match, Boolean(save) || first === 2);
        assert.equal(d.shots.length, 1 + n + save);
        assert.equal(d.shots[1 + save].cells.A, "B");
        assert.equal(d.shots[1 + save].cells.T, save ? "A" : undefined);
        for (const shot of d.shots.slice(1 + save)) {
          assert.equal(Object.values(shot.cells).includes("A"), Boolean(save));
        }
      }
    }
  }
}

// J03
{
  {
    const policy = (end, arrival, step) => workshopModels.J03.run(end, arrival, step).data;
    assert.deepEqual(policy(4, 3, 3).counts, [1, 1, 1, 2, 2, 2, 0, 0]);
    assert.deepEqual(policy(4, 4, 3).counts, [1, 1, 1, 1, 1, 1, 0, 0]);
    assert.equal(policy(4, 4, 2).delay, 0);
    assert.equal(policy(2, 6, 1).copy[6][0], "拒收");
    for (let expiry = 2; expiry <= 5; expiry++) {
      for (let at = 1; at <= 6; at++) {
        for (let period = 1; period <= 3; period++) {
          const {accepted, removed, counts, main, copy} = policy(expiry, at, period);
          assert.equal(removed, Math.ceil(expiry / period) * period);
          assert.equal(accepted, at < expiry);
          let copies = 1;
          for (let t = 0; t < 8; t++) {
            if (t === at && t < expiry) copies++;
            if (t % period === 0 && t >= expiry) copies = 0;
            assert.equal(counts[t], copies);
            assert.equal(main[t][0] === "可用", t < expiry);
            assert.equal(copy[t][0] === "可用", at <= t && t < expiry);
            if (t >= expiry && t < removed) assert.equal(main[t][0], "已停用");
          }
        }
      }
    }
  }
}

// J04
{
  {
    const original = workshopModels.J04.run(3, 2, 3).data;
    assert.deepEqual(original.grants, [41, 41, 41, null, null, 42, 42, 42]);
    assert.equal(original.loose, "交付");
    assert.equal(original.tied, "放弃结果");
    assert.equal(workshopModels.J04.run(4, 2, 3).data.loose, "放弃结果");
    for (let revoke = 1; revoke <= 5; revoke++) {
      for (let start = 1; start <= 4; start++) {
        for (let cost = 1; cost <= 3; cost++) {
          const d = workshopModels.J04.run(revoke, start, cost).data;
          assert.equal(d.release, start + cost);
          const gap = [revoke, revoke + 1];
          const loose = gap.includes(start) ? "开算前停止" : gap.includes(start + cost) ? "放弃结果" : "交付";
          const tied = start >= revoke ? "开算前停止" : start + cost >= revoke ? "放弃结果" : "交付";
          assert.equal(d.loose, loose);
          assert.equal(d.tied, tied);
        }
      }
    }
  }
}

// J07
{
  for (let issued = 55; issued <= 59; issued++) {
    const {ages, valid} = workshopModels.J07.run(issued).data;
    assert.equal(ages[0], 60 - issued);
    assert.equal(valid.filter(Boolean).length, issued - 53);
    assert.equal(valid.at(-1), false);
  }
}

// K04
{
  for (let add = 0; add <= 6; add++) {
    for (let speed = 1; speed <= 8; speed++) {
      for (let n = 0; n <= 6; n++) {
        const d = workshopModels.K04.run(add, speed, n).data;
        const left = Math.max(0, 12 + (add - speed) * n);
        assert.equal(d.left, left);
        assert.equal(d.pause, Math.ceil(left / speed));
        let processed = 0;
        for (let t = 0; t <= 6; t++) {
          const backlog = Math.max(0, 12 + add * Math.min(t, n) - speed * t);
          processed += d.applied[t];
          assert.equal(d.pending[t], backlog);
          assert.equal(backlog + processed, 12 + add * Math.min(t, n));
        }
      }
    }
  }
}

// K07
{
  for (let w = 1; w <= 5; w++) {
    for (let r = 1; r <= 5; r++) {
      for (let f = 0; f <= 2; f++) {
        const {data, rows} = workshopModels.K07.run(w, r, f);
        const can = [31,28,7][f];
        const sizes = [];
        const pop = mask => mask.toString(2).replace(/0/g, "").length;
        for (let mask = 1; mask < 32; mask++) {
          if ((mask & can) !== mask || pop(mask) !== r) continue;
          sizes.push(pop(mask & (2 ** w - 1)));
        }
        assert.equal(data.onlineOld, pop(can >> w));
        assert.equal(data.responders.length, Math.min(r, pop(can)));
        assert.equal(new Set(data.responders).size, data.responders.length);
        assert.equal(rows[3][1].filter(([label]) => label === "相交").length, data.fresh.length);
        if (sizes.length) {
          assert.equal(data.fresh.length, Math.min(...sizes));
          assert.equal(data.returned, sizes.includes(0) ? 41 : 42);
        } else {
          assert.equal(data.returned, null);
        }
      }
    }
  }
  assert.deepEqual(workshopModels.K07.run(3, 2, 0).data.responders, ["E","D"]);
  assert.deepEqual(workshopModels.K07.run(3, 3, 1).data.fresh, ["C"]);
  assert.equal(workshopModels.K07.run(3, 2, 2).data.returned, 42);
  assert.equal(workshopModels.K07.run(5, 4, 2).data.returned, null);
}

// L03
{
  {
    const model = workshopModels.L03;
    for (let n = 2; n <= 4; n++) {
      for (let p = 0; p <= 3; p++) {
        for (let side = 0; side <= 1; side++) {
          const out = model.run(n, p, side);
          const d = out.data;
          assert.equal(d.correct, n + p * side - 1);
          assert.equal(d.ids[d.correct], [2, 5, 7, 4][n-1]);
          assert.deepEqual(d.positions.filter(i => i >= 0), [0, 1, 2, 3].slice(0, n));
          assert.equal(d.positions[d.correct], n-1);
          assert.equal(d.end === d.correct, side === 1 || p === 0);
          assert.equal(d.fromLength === d.correct, side === 0 || p === 0);
          assert.equal(out.rows[5][1][d.correct][0], "读对");
        }
      }
    }
  }
}

// L06
{
  {
    const model = workshopModels.L06;
    assert.deepEqual(model.run(1, -1, 2).data.total, [0.5, 0.5]);
    assert.ok(Math.abs(model.run(1, -1, 3).data.total[1]) < 1e-12);
    assert.ok(model.run(1, -1, 4).data.total[1] < 0);
    for (let a = -2; a <= 2; a++) {
      for (let b = -2; b <= 2; b++) {
        for (let n = 0; n <= 4; n++) {
          const d = model.run(a, b, n).data;
          function loss(x, y) {
            const h = (n*x + (4-n)*y) / 4;
            return Math.log(Math.exp(x*h) + Math.exp(y*h)) - y*h;
          }
          const eps = 1e-5;
          const dx = (loss(a+eps, b) - loss(a-eps, b)) / (2*eps);
          const dy = (loss(a, b+eps) - loss(a, b-eps)) / (2*eps);
          assert.ok(Math.abs(d.total[0] - dx) < 1e-8);
          assert.ok(Math.abs(d.total[1] - dy) < 1e-8);
          assert.ok(Math.abs(d.direct[0] + d.direct[1]) < 1e-10);
          assert.ok(Math.abs(d.read[0] + d.read[1] - d.p*(a-b)) < 1e-10);
        }
      }
    }
  }
}

// L07
{
  {
    const model = workshopModels.L07;
    const initial = model.run(1, 4).data;
    assert.equal(initial[0].fast.pair, "↑·↑");
    assert.equal(initial[0].slow.pair, "↗·→");
    assert.ok(Math.abs(initial[1].sum - initial[2].sum - Math.SQRT2) < 1e-10);
    assert.ok(model.run(2, 4).data.every(s => Math.abs(s.sum) < 1e-10));
    for (let d = 0; d <= 7; d++) {
      for (let step = 0; step <= 8; step++) {
        const samples = model.run(d, step).data;
        for (const [index, s] of samples.entries()) {
          const delta = index === 2 ? d + step : d;
          const a = Math.sin(delta * Math.PI / 2);
          const b = Math.cos(delta * Math.PI / 4);
          assert.equal(s.i - s.j, delta);
          assert.ok(Math.abs(s.fast.score - a) < 1e-10);
          assert.ok(Math.abs(s.slow.score - b) < 1e-10);
          assert.ok(Math.abs(s.sum - a - b) < 1e-10);
        }
        assert.ok(Math.abs(samples[0].sum - samples[1].sum) < 1e-10);
      }
    }
  }
}

// L08
{
  {
    const model = workshopModels.L08;
    assert.deepEqual(model.run(5, 2, 2).data.wrongPct, [40, 42, 18]);
    assert.deepEqual(model.run(5, 2, 2).data.gap, [3, 0, 1]);
    assert.equal(model.run(2, 1, 2).data.reject, 0);
    assert.equal(model.run(0, 0, 9).data.reject, 10);
    for (let rain = 0; rain <= 6; rain++) {
      for (let fog = 0; fog <= 4; fog++) {
        for (let guess = 0; guess <= 9; guess++) {
          const d = model.run(rain, fog, guess).data;
          const target = [rain, 10-rain-fog, fog];
          const draft = [guess, 9-guess, 1];
          assert.equal(2*d.reject, draft.reduce((s, n, i) => s + Math.abs(n - target[i]), 0));
          assert.equal(d.gap.reduce((a, b) => a+b), d.reject);
          assert.deepEqual(d.finalPct, target.map(x => 10*x));
          assert.equal(d.wrongPct.reduce((a, b) => a+b), 100);
          for (let i = 0; i < 3; i++) {
            const accept = draft[i] ? Math.min(1, target[i] / draft[i]) : 0;
            assert.ok(Math.abs(accept * draft[i] - d.direct[i]) < 1e-10);
            const corrected = d.reject ? d.gap[i] / d.reject : 0;
            assert.ok(Math.abs(accept * draft[i] + d.reject * corrected - target[i]) < 1e-10);
          }
        }
      }
    }
  }
}

// N03
{
  for (let k = 1; k <= 5; k++) {
    let previous = [];
    for (let count = 1; count <= 8; count++) {
      const {data} = workshopModels.N03.run(k, count);
      const samples = [9, 4, 4, 3, 8, 2, 8, 1].slice(0, count);
      const indices = samples.map((_, i) => i);
      const remaining = indices.filter(i => i >= count - k &&
        samples.slice(i + 1).every(v => v < samples[i]));
      assert.deepEqual(data.queue, remaining);
      assert.deepEqual(data.expired, previous.filter(i => i < count - k));
      assert.deepEqual(data.removed,
        previous.filter(i => i >= count - k && !remaining.includes(i)).reverse());
      assert.deepEqual(data.peaks, indices.map(i => {
        if (i + 1 < k) return null;
        const value = Math.max(...samples.slice(i - k + 1, i + 1));
        return samples.lastIndexOf(value, i);
      }));
      previous = remaining;
    }
  }
  assert.deepEqual(workshopModels.N03.run(3, 7).data.removed, [5, 4]);
}

// N07
{
  for (let gap = 1; gap <= 5; gap++) {
    for (let count = 1; count <= 7; count++) {
      const {data, rows} = workshopModels.N07.run(gap, count);
      const times = [5, 8, 11, 2, 5, 14, 17].slice(0, count);
      const ends = [];
      for (let mask = 1; mask < 2**count; mask++) {
        const picked = times.filter((_, i) => mask & (1 << i));
        if (picked.some((v, i) => i && v - picked[i-1] < gap)) continue;
        const k = picked.length - 1;
        ends[k] = Math.min(ends[k] ?? Infinity, picked.at(-1));
      }
      assert.deepEqual(Array.from(data.owner, i => times[i]), ends);
      assert.equal(data.chain.length, ends.length);
      for (const [k, i] of data.chain.entries()) {
        assert.ok(i >= 0 && i < count);
        assert.equal(rows[4][1][i][0], "第" + (k+1) + "条");
        assert.equal(data.prev[i], k ? data.chain[k-1] : -1);
        if (k) {
          const j = data.chain[k-1];
          assert.ok(j < i && times[i] - times[j] >= gap);
        }
      }
    }
  }
  assert.deepEqual(Array.from(workshopModels.N07.run(3, 5).data.owner), [3, 4, 2]);
  assert.deepEqual(Array.from(workshopModels.N07.run(3, 5).data.chain), [0, 1, 2]);
  assert.equal(workshopModels.N07.run(5, 2).data.prev[1], null);
}

// O04
{
  {
    const model = workshopModels.O04;
    for (let follow = 0; follow <= 1; follow++) {
      const path = model.run(follow, 1).data.solution;
      assert.equal(path.length, follow ? 5 : 7);
      assert.equal(path[1], "CR");
      assert.equal(path[2][0], "D");
      assert.equal(path.at(0), "LR");
      assert.equal(path.at(-1), "RL");
      let follows = 0;
      for (let i = 1; i < path.length; i++) {
        const [a, b] = path[i-1], [c, d] = path[i];
        assert.notEqual(c, d);
        assert.notEqual(a+b, d+c);
        assert.ok(a === c || a === "C" || c === "C");
        assert.ok(b === d || b === "C" || d === "C");
        if (a === d || b === c) follows++;
      }
      assert.equal(follows, follow ? 2 : 0);
      const blocked = model.run(follow, 0);
      assert.equal(blocked.data.solution, null);
      assert.deepEqual(blocked.data.states.sort(), ["CR", "LC", "LR"]);
      assert.equal(blocked.rows[4][1][2][0], "交换");
    }
  }
}

// O06
{
  {
    const model = workshopModels.O06;
    const close = (a, b) => assert.ok(Math.abs(a - b) < 1e-10);
    close(model.run(0, 5, 0).data[2].value[0], 0.64);
    close(model.run(1, 5, 0).data[2].value[0], 4.64);
    close(model.run(1, 0, 0).data[2].value[1], 0);
    for (const back of [0, 1]) {
      for (let n = 0; n <= 10; n++) {
        for (let r = -2; r <= 2; r++) {
          const d = model.run(back, n, r).data;
          const rate = 0.08 * n;
          const delta2 = back ? 0.4*r : 0;
          const prior = 0.5*r + rate*delta2/2;
          const delta3 = back ? 8-prior : 8;
          close(d[0].error, r);
          close(d[1].error, delta2);
          close(d[2].error, delta3);
          close(d[2].trace[0], rate*rate+back);
          close(d[2].value[0], prior + delta3*(rate*rate+back)/2);
          close(d[2].value[1], delta2/2 + delta3*rate/2);
          close(d[2].value[2], back ? 0 : 4);
        }
      }
    }
  }
}

// O07
{
  {
    const model = workshopModels.O07;
    assert.equal(model.run(40, 11).data.pass, false);
    assert.equal(model.run(40, 12).data.pass, true);
    assert.equal(model.run(41, 12).data.pass, false);
    assert.equal(model.run(41, 13).data.used[3], 1);
    assert.equal(model.run(41, 13).data.pass, true);
    assert.equal(model.run(52, 32).data.best, "并列");
    for (let t = 20; t <= 60; t++) {
      for (let q = 1; q <= 32; q++) {
        const d = model.run(t, q).data;
        const tickets = Array(24).fill(8).concat(Array(4).fill(12), Array(4).fill(t));
        const tail = tickets.slice(-q).reduce((s, n) => s + n) / q;
        const mean = tickets.reduce((s, n) => s + n) / tickets.length;
        assert.equal(d.mean, mean);
        assert.equal(d.tail, tail);
        assert.equal(d.pass, tail <= 20);
        assert.equal(d.used.reduce((a, b) => a + b), q);
        assert.equal(d.edge, Math.floor((q - 1) / 4));
        assert.equal(d.best, tail > 20 || mean > 14 ? "乙" : mean < 14 ? "甲" : "并列");
      }
    }
  }
}

// P03
{
  for (let report = 2; report <= 6; report++) {
    for (let ttl = 1; ttl <= 6; ttl++) {
      const state = workshopModels.P03.run(report, ttl).data;
      const t = (report - 1) * 5;
      const powers = Array.from({length: 30}, (_, i) =>
        i < t ? (i < 5 * ttl ? 600 : null) : (i - t < 5 * ttl ? 0 : null));
      assert.equal(state.minutes, powers.filter(w => w !== null).length);
      assert.equal(state.wh, powers.filter(w => w === 600).length * 10);
      assert.equal(state.minWatts, powers.reduce((n, w) => n + (w ?? 0), 0) / 30);
      assert.equal(state.maxWatts, powers.reduce((n, w) => n + (w ?? 600), 0) / 30);
      assert.deepEqual(state.steps.map(s => s.power), powers.filter((_, i) => i % 5 === 0));
    }
  }
}

// P06
{
  for (let read = 1; read <= 6; read++) {
    for (let split = 1; split <= 6; split++) {
      for (let decode = 0; decode <= 6; decode++) {
        const m = workshopModels.P06.run(read, split, decode).data;
        const duration = 5 + read + split + decode;
        assert.equal(m.elapsed, duration);
        assert.deepEqual(m.total, [duration, read, split + decode + 2, decode]);
        assert.deepEqual(m.own, [3, read, split + 2, decode]);
        assert.equal(m.own.reduce((a, b) => a + b, 0), duration);
        assert.equal(m.sum - duration, read + split + 2 + 2 * decode);
        assert.equal(m.periods[6], (duration - 1) + "–" + duration);
      }
    }
  }
  assert.equal(workshopModels.P06.run(4, 3, 5).data.sum - workshopModels.P06.run(4, 3, 3).data.sum, 6);
  assert.equal(workshopModels.P06.run(4, 3, 5).data.elapsed - workshopModels.P06.run(4, 3, 3).data.elapsed, 2);
}

// Q03
{
  for (let head = 0; head < 5; head++) {
    for (let read = 0; read <= 5; read++) {
      for (let request = 0; request <= 5; request++) {
        const d = workshopModels.Q03.run(head, read, request).data;
        const previous = "ABCDE".slice(read);
        const room = 5 - previous.length;
        const added = request <= room ? "FGHIJ".slice(0, request) : "";
        assert.equal(d.order, previous + added);
        assert.equal(d.accepted, room >= request);
        assert.equal(d.used, d.buf.filter(Boolean).length);
        assert.equal(d.used, d.order.length);
        assert.equal(d.head, (head + read) % 5);
        assert.equal(d.tail, (head + added.length) % 5);
        assert.equal(d.head === d.tail, d.used === 0 || d.used === 5);
        for (const [cells, expected] of [[d.afterRead, previous], [d.buf, d.order]]) {
          const rotated = cells.slice(d.head).concat(cells.slice(0, d.head));
          assert.deepEqual(rotated, expected.split("").concat(Array(5 - expected.length).fill("")));
        }
      }
    }
  }
}

// Q06
{
  for (let rate = 0; rate < 10; rate++) {
    for (let code = 0; code <= 3; code++) {
      for (let ack = 0; ack <= 3; ack++) {
        const {log} = workshopModels.Q06.run(rate, code, ack).data;
        const good = code === ack;
        assert.deepEqual(log.map(s => s.ok), [true, true, true, good, good]);
        assert.deepEqual(log.map(s => s.saved), [null, rate, rate, good ? null : rate, good ? null : rate]);
        assert.deepEqual(log.map(s => s.code), [null, 2, code, good ? null : code, good ? null : code]);
        assert.deepEqual(log.map(s => s.kind), ["正常", "故障", "故障", good ? "等待" : "故障", good ? "正常" : "故障"]);
        assert.deepEqual(log.map(s => s.live), [rate, null, null, null, good ? 9 : null]);
      }
    }
  }
}

// Q07
{
  for (let s = 0; s <= 3; s++) for (let t = 0; t <= 3; t++) for (let r = 0; r <= 1; r++) {
    const original = "ABCDEF";
    const expected = original.slice(0, t) + original.slice(s, s + 3) + original.slice(t + 3);
    const data = workshopModels.Q07.run(s, t, r).data;
    const safe = t === s || Math.abs(t - s) === 3 || (t > s) === Boolean(r);
    assert.equal(data.expected.join(""), expected);
    assert.equal(data.safe, safe);
    assert.equal(data.current.join("") === expected, safe);
    if (!safe) assert.equal(data.first.step, Math.abs(t - s) + 1);
  }
}

// Q08
{
  for (const [i, spans] of [[[1, 2], [4, 2], [7, 1]], [[0, 3], [4, 2], [7, 1]],
      [[1, 5], [7, 1]], [[1, 2], [4, 4]]].entries()) {
    for (let n = 1; n <= 8; n++) {
      const {data} = workshopModels.Q08.run(n, i);
      assert.equal(data.start, spans.find(pair => pair[1] >= n)?.[0] ?? null);
      assert.equal(data.longest, Math.max(...spans.map(s => s[1])));
      assert.equal(data.total, 5 + Number(i !== 0));
    }
  }
}

// R04
{
  {
    const original = workshopModels.R04.run(70, 60).data;
    assert.deepEqual(original, {f: [30, 20], g: [20, 10], joint: 40, interaction: -10});
    assert.equal(workshopModels.R04.run(70, 75).data.g[1], -5);
    assert.equal(workshopModels.R04.run(70, 50).data.interaction, 0);
    for (let only = 60; only <= 90; only++) {
      for (let both = 40; both <= 100; both++) {
        const d = workshopModels.R04.run(only, both).data;
        assert.equal(d.f[0] + d.g[1], d.joint);
        assert.equal(d.g[0] + d.f[1], d.joint);
        assert.equal(d.interaction, d.g[1] - d.g[0]);
        assert.equal(d.interaction, d.f[1] - d.f[0]);
        assert.equal(d.interaction, (only - 20) - both);
      }
    }
  }
}

// R06
{
  {
    const replay = (idle, total, payload) => workshopModels.R06.run(idle, total, payload).data;
    assert.deepEqual(replay(3, 6, 0), {end: 4, result: "空闲超时", expires: 4});
    assert.deepEqual(replay(3, 6, 1), {end: 6, result: "完成", expires: 6});
    assert.deepEqual(replay(3, 5, 1), {end: 5, result: "总超时", expires: 6});
    assert.equal(replay(1, 2, 0).result, "总超时");
    assert.equal(replay(2, 7, 1).expires, 5);
    for (let idle = 1; idle <= 5; idle++) {
      for (let total = 2; total <= 8; total++) {
        for (const payload of [0, 1]) {
          const reachesThird = total >= 3 && 1 + idle >= 3;
          const lastByte = payload && reachesThird ? 3 : 1;
          const end = Math.min(6, total, lastByte + idle);
          const expected = end === 6 ? "完成" : end === total ? "总超时" : "空闲超时";
          const actual = replay(idle, total, payload);
          assert.equal(actual.result, expected);
          assert.equal(actual.end, end);
          assert.equal(actual.expires, lastByte + idle);
        }
      }
    }
  }
}

// R07
{
  {
    const sample = (a, c, cost) => workshopModels.R07.run(a, c, cost).data;
    assert.equal(sample(1, 1, 6).meanByRun, 4 / 3);
    assert.equal(sample(1, 3, 6).meanByRun, -1.6);
    assert.equal(sample(1, 3, 6).meanByDevice, 4 / 3);
    assert.deepEqual(sample(1, 3, 6).values[2], [-8, -4, -8, -4, -8, -4]);
    assert.equal(sample(1, 2, 5).meanByRun, 0);
    for (let a = 1; a <= 3; a++) {
      for (let c = 1; c <= 3; c++) {
        for (let cost = 1; cost <= 9; cost++) {
          const actual = sample(a, c, cost);
          const total = 8 * a + 2 - cost * c;
          assert.equal(actual.n, 2 * (a + 1 + c));
          assert.equal(actual.meanByRun, total / (a + 1 + c));
          assert.equal(actual.meanByDevice, (10 - cost) / 3);
          assert.equal(actual.different, total <= 0);
          assert.equal(actual.values.flat().length, actual.n);
        }
      }
    }
  }
}

// S05
{
  for (let peak = 12; peak <= 16; peak++) {
    for (let valley = 6; valley <= 11; valley++) {
      for (let step = 1; step <= 3; step++) {
        const d = workshopModels.S05.run(peak, valley, step).data;
        let worst = 0;
        for (let i = 0; i <= 6; i += step) {
          for (let j = i; j <= 6; j += step) {
            worst = Math.max(worst, (d.values[i] - d.values[j]) / d.values[i]);
          }
        }
        assert.equal(d.sample.worst, worst);
        assert.ok(d.full.worst >= worst);
        if (worst) {
          assert.ok(d.sample.peak < d.sample.valley);
          assert.equal(d.sample.peak % step + d.sample.valley % step, 0);
        } else {
          assert.equal(d.sample.valley, null);
        }
      }
    }
  }
  assert.equal(workshopModels.S05.run(15, 9, 1).data.sample.worst, 0.4);
  assert.equal(workshopModels.S05.run(15, 9, 2).data.sample.worst, 10 / 120);
  assert.equal(workshopModels.S05.run(12, 6, 1).data.sample.peak, 2);
}

// S06
{
  for (let second = 1; second <= 8; second++) {
    for (let other = 1; other <= 8; other++) {
      for (let price = 12; price <= 18; price++) {
        const {data} = workshopModels.S06.run(second, other, price);
        const pieces = [1, second, other];
        const byUnit = list => {
          let pay = 0, issued = 0;
          for (const qty of list) {
            let oldValue = qty * 10;
            while (oldValue >= 15) {
              issued++;
              oldValue -= 15;
            }
            pay += oldValue;
          }
          return [1 + second + other, issued, pay, issued * price + pay];
        };
        assert.deepEqual(data.correct, byUnit([1 + second, other]));
        assert.deepEqual(data.split, byUnit(pieces));
        assert.deepEqual(data.pooled, byUnit([1 + second + other]));
        assert.equal(data.a[2] + data.b[2], data.correct[2]);
        assert.ok(data.split[1] <= data.correct[1] && data.correct[1] <= data.pooled[1]);
        if (price === 15) assert.equal(data.correct[3], (1 + second + other) * 10);
      }
    }
  }
  assert.deepEqual(workshopModels.S06.run(1, 1, 18).data.correct, [3,1,15,33]);
  assert.deepEqual(workshopModels.S06.run(1, 1, 18).data.split, [3,0,30,30]);
  assert.deepEqual(workshopModels.S06.run(1, 1, 18).data.pooled, [3,2,0,36]);
}

// S07
{
  for (let payA = 0; payA <= 12; payA++) {
    for (let receiveB = 0; receiveB <= 12; receiveB++) {
      for (let ask = 7; ask <= 11; ask++) {
        const {data} = workshopModels.S07.run(payA, receiveB, ask);
        const spread = ask - 7;
        const pairs = Math.min(8, payA) + Math.min(receiveB, 5);
        const together = Math.min(8 + receiveB, payA + 5);
        const separate = 7 * (8 + receiveB) - ask * (5 + payA);
        assert.equal(data.valid[3], separate);
        assert.equal(data.saved, pairs * spread);
        assert.equal(data.valid[4], separate + pairs * spread);
        assert.equal(data.mixed[4], separate + together * spread);
        assert.equal(data.illegal, (together - pairs) * spread);
        assert.ok(data.mixed[4] >= data.valid[4] && data.valid[4] >= separate);
        assert.equal(data.valid[2], receiveB - payA + 3);
        if (!spread) assert.equal(data.valid[4], data.valid[2] * 7);
      }
    }
  }
  assert.deepEqual(workshopModels.S07.run(3, 0, 9).data.valid, [8,8,0,-16,-10]);
  assert.deepEqual(workshopModels.S07.run(3, 0, 9).data.mixed, [8,8,0,-16,0]);
  assert.equal(workshopModels.S07.run(8, 5, 11).data.valid[4], 0);
  assert.equal(workshopModels.S07.run(9, 6, 11).data.illegal, 4);
}

// T05
{
  for (let v = 1; v <= 2; v++) {
    for (let n = 0; n <= 7; n++) {
      const state = workshopModels.T05.run(v, n).data;
      const compile = n >= (v === 1 ? 1 : 3) ? "通过" : "缺失";
      const budget = v === 1 ? (n >= 2 ? "通过" : "缺失") :
        ["缺失", "缺失", "缺失", "缺失", "通过", "排队", "通过", "通过"][n];
      assert.deepEqual(state.statuses, [compile, budget]);
      assert.equal(state.ready, v === 1 ? n >= 2 : [4, 6, 7].includes(n));
      assert.equal(state.selected.filter(s => s === "未到").length, 7 - n);
      assert.equal(state.selected.filter(s => s === "采用").length, state.statuses.filter(s => s !== "缺失").length);
    }
  }
  assert.deepEqual(workshopModels.T05.run(2, 7).data.selected,
    ["异版", "异版", "采用", "过期", "过期", "采用", "过期"]);
}

// T07
{
  for (let cwd = 1; cwd <= 3; cwd++) {
    for (let style = 1; style <= 3; style++) {
      for (let shared = 0; shared <= 2; shared++) {
        const m = workshopModels.T07.run(cwd, style, shared).data;
        const expected = style === 2 ? (cwd === 3 ? -1 : 0) :
          cwd === 2 ? 1 : style === 3 ? -1 : shared === 2 ? 2 : 3;
        assert.equal(m.chosen, expected);
        assert.deepEqual(m.attempts, style === 1 ? [1, 2, 3].slice(0, expected) : [style - 2]);
        assert.deepEqual(m.folders, ["/" + "甲乙丙"[cwd - 1], "/" + "甲乙丙"[cwd - 1] + "/bin", "/库", "/旧"]);
        if (expected >= 0) assert.equal(m.status[expected], 2);
        for (const i of m.attempts.filter(i => i !== expected)) assert.ok(m.status[i] < 2);
      }
    }
  }
  assert.deepEqual(workshopModels.T07.run(1, 1, 2).data.attempts, [1, 2]);
  assert.deepEqual(workshopModels.T07.run(1, 3, 2).data.attempts, [1]);
}

// T08
{
  for (let start = 2; start <= 4; start++) {
    for (let remove = 0; remove <= 2; remove++) {
      for (let add = 0; add <= 2; add++) {
        const m = workshopModels.T08.run(start, remove, add).data;
        const old = [..."甲乙丙丁戊己"];
        const updated = old.slice();
        updated.splice(start - 1, remove, ...[..."XY"].slice(0, add));
        assert.equal(m.oldCount, 2 + remove);
        assert.equal(m.newCount, 2 + add);
        assert.equal(Boolean(m.header), Boolean(remove || add));
        assert.equal(m.actions.length, 2 + remove + add);
        for (const [n, [, symbol]] of m.actions.entries()) {
          assert.equal(m.oldLines[n], old.includes(symbol) ? old.indexOf(symbol) + 1 : null);
          assert.equal(m.newLines[n], updated.includes(symbol) ? updated.indexOf(symbol) + 1 : null);
        }
      }
    }
  }
  assert.equal(workshopModels.T08.run(3, 1, 2).data.header, "@@ -2,3 +2,4 @@");
  assert.deepEqual(workshopModels.T08.run(4, 2, 0).data.newLines, [3, null, null, 4]);
}

// U01
{
  for (const b of [0, 1]) {
    for (const c of [0, 1]) {
      for (const e of [0, 1]) {
        const {data} = workshopModels.U01.run(b, c, e);
        const words = {"0": "A", "01": "B", "10": "C"};
        assert.equal(data.bits, [0, b, c, 0, e].join(""));
        assert.equal(data.ways[0], 1);
        for (let n = 1; n <= 5; n++) {
          const found = [];
          for (let mask = 0; mask < 2**(n-1); mask++) {
            let start = 0;
            const parts = [];
            for (let j = 1; j <= n; j++) {
              if (j !== n && !(mask & (1 << (j-1)))) continue;
              parts.push(words[data.bits.slice(start, j)]);
              start = j;
            }
            if (parts.every(Boolean)) found.push(parts.join(""));
          }
          assert.equal(data.ways[n], found.length);
          for (const [i, key] of ["A", "B", "C"].entries()) {
            assert.equal(data.via[i][n], found.filter(path => path.endsWith(key)).length);
          }
          if (n === 5) assert.deepEqual(Array.from(data.readings).sort(), found.sort());
        }
      }
    }
  }
  assert.deepEqual(Array.from(workshopModels.U01.run(1, 0, 1).data.readings).sort(), ["ACB", "BAB"]);
  assert.equal(workshopModels.U01.run(1, 1, 1).data.ways[5], 0);
  assert.equal(workshopModels.U01.run(1, 1, 0).data.ways[5], 1);
}

// U04
{
  for (let color = 0; color < 4; color++) {
    for (let width = 5; width <= 8; width++) {
      const {data, rows} = workshopModels.U04.run(width, color);
      const values = [0, 1, 2, 3, color, 0, 2, 3].slice(0, width);
      const bits = values.map(v => v.toString(2).padStart(2, "0")).join("").padEnd(16, "0");
      assert.deepEqual(data.bytes, [27, parseInt(bits.slice(8), 2)]);
      assert.equal(data.padding, (8 - width) * 2);
      assert.equal(rows[2][1].filter(c => c[0] === "填充").length, data.padding);
      assert.equal(rows[1][1].concat(rows[3][1]).map(c => c[0]).join(""), bits);
    }
    assert.deepEqual(workshopModels.U04.run(5, color).data.bytes, workshopModels.U04.run(6, color).data.bytes);
  }
  assert.equal(workshopModels.U04.run(5, 1).rows[2][1][2][0], "填充");
  assert.equal(workshopModels.U04.run(6, 1).rows[2][1][2][0], "6白");
}

// V01
{
  for (const strong of [0, 1]) {
    for (let jobs = 0; jobs <= 4; jobs++) {
      for (let views = 0; views <= 3; views++) {
        const d = workshopModels.V01.run(strong, jobs, views).data;
        const docAfterClose = strong + jobs;
        const retained = Number(docAfterClose > 0);
        assert.deepEqual(d.shots[0], [1 + jobs + strong, 1, 1 + views]);
        assert.deepEqual(d.shots[1], [docAfterClose, retained, views + retained]);
        assert.deepEqual(d.shots[2], [strong, strong, strong + views]);
        assert.deepEqual(d.shots[3], [strong, strong, strong]);
        const doc = jobs ? 2 : 1;
        assert.deepEqual(d.released, strong ? [-1, -1, -1] : [doc, doc, views ? 3 : doc]);
      }
    }
  }
}

// V03
{
  for (let a = 0; a < 4; a++) {
    for (let distance = 1; distance <= 4; distance++) {
      for (let batch = 1; batch <= 3; batch++) {
        const {writes, transfers, lines} = workshopModels.V03.run(a, distance, batch).data;
        const shared = a + distance < 4;
        assert.equal(writes.map(w => w.core).join(""), ["ABABAB", "AABBAB", "AAABBB"][batch - 1]);
        assert.equal(lines, shared ? 1 : 2);
        assert.equal(transfers, shared ? [5, 3, 1][batch - 1] : 0);
        assert.equal(writes.filter(w => w.status === "首次").length, lines);
        assert.equal(writes.filter(w => w.status === "转移").length, transfers);
        for (const w of writes) {
          assert.equal(w.cell, w.core === "A" ? a : a + distance);
          assert.equal(w.line, w.core === "A" || shared ? 0 : 1);
        }
      }
    }
  }
}

// W01
{
  {
    const first = workshopModels.W01.run(1, 11, 4).data;
    assert.deepEqual(first.starts, [1, 5, 11, 15, 19, 23]);
    assert.deepEqual(first.pauses, [0, 0, 2, 0, 0, 0]);
    assert.equal(workshopModels.W01.run(2, 11, 4).data.end, 27);
    assert.equal(workshopModels.W01.run(3, 11, 4).data.end, 35);
    for (let count = 1; count <= 3; count++) {
      for (let third = 6; third <= 14; third++) {
        for (let length = 2; length <= 5; length++) {
          const d = workshopModels.W01.run(count, third, length).data;
          const firstAt = [1, 2, third][count - 1];
          const firstWithoutPause = Math.max(1, third - 2 * length);
          assert.equal(d.first, firstAt);
          assert.equal(d.stall, Math.max(0, firstWithoutPause - firstAt));
          assert.equal(d.end, Math.max(firstAt, firstWithoutPause) + 6 * length);
          assert.ok(d.starts.every((start, i) => start >= d.arrival[i] && d.ends[i] === start + length));
        }
      }
    }
  }
}

// W07
{
  {
    const replay = (buffer, estimate, actual) => workshopModels.W07.run(buffer, estimate, actual).data;
    const baseline = replay(4, 20, 20);
    assert.deepEqual(baseline.predicted, [1800, 2600, 3400, 4200]);
    assert.equal(baseline.choice, 2);
    assert.equal(replay(4, 20, 12).stall[2], 1534);
    assert.equal(replay(4, 12, 12).choice, 0);
    assert.equal(replay(2, 10, 24).choice, -1);
    assert.equal(replay(6, 24, 9).choice, 3);
    for (let buffer = 2; buffer <= 6; buffer++) {
      for (let rate = 10; rate <= 24; rate++) {
        const cap = (buffer * 1000 - 700) * rate;
        const expected = [32000, 48000, 64000, 80000].filter(t => t <= cap).length - 1;
        for (let real = 9; real <= 24; real++) {
          const data = replay(buffer, rate, real);
          assert.equal(data.choice, expected);
          for (const [i, kb] of [32, 48, 64, 80].entries()) {
            const transfer = data.elapsed[i] - 200;
            assert.ok((transfer - 1) * real < kb * 1000 && transfer * real >= kb * 1000);
            assert.ok(data.stall[i] === 0 || data.left[i] === 0);
            assert.equal(data.stall[i] - data.left[i], data.elapsed[i] - buffer * 1000);
          }
        }
      }
    }
  }
}

// X03
{
  for (const [source, parents, batches] of [
    [1, ["", "a", "", "bc", "d"], [1, 2, 1, 3, 4]],
    [2, ["", "", "b", "bc", "d"], [1, 1, 2, 3, 4]],
    [3, ["", "", "", "bc", "bd"], [1, 1, 1, 2, 3]],
  ]) {
    const parallel = workshopModels.X03.run(source, 0).data;
    assert.deepEqual(parallel.parents, parents);
    assert.deepEqual(parallel.batches, batches);
    assert.equal(parallel.count, Math.max(...batches));
    const shared = workshopModels.X03.run(source, 1).data;
    assert.deepEqual(shared.parents, ["", "a", "ab", "abc", "abcd"]);
    assert.deepEqual(shared.batches, [1, 2, 3, 4, 5]);
    assert.equal(shared.count, 5);
  }
}

// X06
{
  for (let size = 0; size <= 18; size++) {
    for (let b = 1; b <= 6; b++) {
      for (let c = 1; c <= 6; c++) {
        const {data} = workshopModels.X06.run(size, b, c);
        for (const [n, state] of [[size, data.now], [size + 1, data.next]]) {
          const sum = 5 + b + c;
          let best = null, cost = Infinity;
          // Enumerate every payout in descending project priority. Keep the first minimum total error.
          for (let x = n; x >= 0; x--) {
            for (let y = n - x; y >= 0; y--) {
              const z = n - x - y;
              const err = Math.abs(x * sum - 5 * n) + Math.abs(y * sum - b * n) + Math.abs(z * sum - c * n);
              if (err < cost) {
                best = [x,y,z];
                cost = err;
              }
            }
          }
          assert.deepEqual(state.granted, best);
          assert.equal(state.rem.reduce((p, q) => p + q, 0), state.left * sum);
          assert.equal(state.bonus.reduce((p, q) => p + q, 0), state.left);
        }
        assert.equal(data.change.reduce((p, q) => p + q, 0), 1);
        assert.ok(data.change.filter(d => d < 0).length <= 1);
      }
    }
  }
  assert.deepEqual(workshopModels.X06.run(4, 3, 1).data.change, [1,1,-1]);
  assert.deepEqual(workshopModels.X06.run(1, 5, 5).data.now.granted, [1,0,0]);
  assert.deepEqual(workshopModels.X06.run(0, 1, 1).data.now.granted, [0,0,0]);
}

// X07
{
  for (let amount = 1; amount <= 4; amount++) {
    for (let count = 0; count <= 3; count++) {
      for (let ask = 1; ask <= 12; ask++) {
        const {data} = workshopModels.X07.run(amount, count, ask);
        assert.equal(data.extra, amount * Math.max(0, count - 1));
        for (const [once, run] of [[true, data.good], [false, data.bad]]) {
          const max = once ? 1 : 3;
          assert.equal(run.accepted, ask <= 4 + amount * Math.min(max, count));
          run.states.forEach((s, i) => {
            const delivered = Math.min(Math.max(i - 2, 0), count);
            const debit = i === 6 && run.accepted ? ask : 0;
            assert.equal(s.east, i === 0 ? 6 : i === 1 ? 4 : 4 - amount);
            assert.equal(s.transit, i >= 2 && !delivered ? amount : 0);
            assert.equal(s.west, 4 + Math.min(delivered, max) * amount - debit);
            assert.equal(s.used, (i > 0 ? 2 : 0) + debit);
            assert.equal(s.total, once ? 10 : 10 + amount * Math.max(0, delivered - 1));
            assert.ok(s.east >= 0 && s.west >= 0);
          });
        }
      }
    }
  }
  assert.equal(workshopModels.X07.run(3, 2, 8).data.good.accepted, false);
  assert.equal(workshopModels.X07.run(3, 2, 8).data.bad.accepted, true);
  assert.equal(workshopModels.X07.run(4, 0, 4).data.good.states[6].transit, 4);
}

// Y02
{
  {
    const model = workshopModels.Y02;
    for (let k = 1; k <= 3; k++) {
      for (let b = 0; b <= 3; b++) for (let c = 0; c <= 3; c++) {
        const {first, second, ideal, ratios} = model.run(k, b, c).data;
        const points = [0, 1, 3, 7];
        const d = Math.LN2 / Math.log(3);
        const high = Math.max(points[b], points[c]);
        const low = Math.min(points[b], points[c]);
        assert.equal(first.score, 7);
        assert.ok(Math.abs(ideal.score - (7 + (k >= 2 ? high*d : 0) + (k === 3 ? low/2 : 0))) < 1e-12);
        assert.ok(Math.abs(second.score - (points[b] + (k >= 2 ? d*points[c] : 0) + (k === 3 ? 3.5 : 0))) < 1e-12);
        assert.ok(ratios.every(x => x >= 0 && x <= 1));
      }
    }
    const shallow = model.run(2, 2, 2).data.ratios;
    const deep = model.run(3, 2, 2).data.ratios;
    assert.ok(shallow[0] > shallow[1] && deep[0] < deep[1]);
    assert.deepEqual(model.run(1, 3, 2).data.ratios, [1, 1]);
  }
}

// Z01
{
  for (let borrowed = 0; borrowed <= 8; borrowed++) {
    for (let mode = 0; mode <= 2; mode++) {
      const {kept, change} = workshopModels.Z01.run(borrowed, mode).data;
      assert.equal(kept, mode === 2 ? 8 - borrowed : 8);
      assert.equal(change, mode === 2 ? 10 - borrowed : 10);
    }
  }
}

// Z02
{
  for (const [mode, outcomes] of [[0, [true, true]], [1, [true, false]], [2, [false, false]]]) {
    for (const [op, affected] of outcomes.entries()) for (let n = 0; n <= 9; n++) {
      const {data} = workshopModels.Z02.run(mode, op, n);
      assert.equal(data.first, affected ? n : 4);
      assert.equal(data.changed, n);
      assert.equal(data.shared, affected);
      assert.equal(data.secondShared, mode < 2);
    }
  }
}

// Z03
{
  for (let n = 0; n <= 4; n++) for (let stop = 0; stop <= 5; stop++) {
    const {data} = workshopModels.Z03.run(stop, n);
    assert.equal(data.total, [0, -2, -3, n - 3, n - 2, n - 3][stop]);
    assert.equal(data.ledger.get("灯"), [undefined, -2, -2, n - 2, n - 2, n - 3][stop]);
    assert.equal(data.ledger.get("机"), [undefined, undefined, -1, -1, 0, 0][stop]);
    assert.equal(data.ledger.size, Math.min(2, stop));
  }
}

// Z04
{
  for (let n = 1; n <= 20; n++) {
    let scan = 0, index = n * 2, first = null;
    for (let q = 1; q <= 8; q++) {
      scan += n + 1;
      index += 2;
      if (!first && index < scan) first = q;
      const {data} = workshopModels.Z04.run(n, q);
      assert.equal(data.scan, scan);
      assert.equal(data.index, index);
    }
    assert.equal(workshopModels.Z04.run(n, 1).data.point, first);
  }
}

// Z05
{
  for (let a = 0; a <= 4; a++) for (let b = 0; b <= 4; b++) {
    const {total} = workshopModels.Z05.run(a, b).data;
    const range = [3, -2, 4, -1].slice(Math.min(a, b), Math.max(a, b));
    assert.equal(total, range.reduce((sum, value) => sum + value, 0));
  }
}

// Z06
{
  for (let v = -8; v <= 5; v++) {
    const {changes, end, best} = workshopModels.Z06.run(v).data;
    const candidates = [];
    for (let right = 1; right <= 4; right++) {
      const ending = [];
      for (let start = 0; start < right; start++) {
        ending.push(changes.slice(start, right).reduce((s, x) => s + x));
      }
      candidates.push(...ending);
      assert.equal(Math.max(...ending), end[right - 1]);
      assert.equal(Math.max(...candidates), best[right - 1]);
    }
  }
}

// Z07
{
  for (const [a, b, transition, first] of [[0,0,"乙甲","乙"], [1,0,"甲乙","甲"], [0,1,"乙甲","甲"], [1,1,"甲乙","乙"]]) {
    const {mid, called, left} = workshopModels.Z07.run(a, b).data;
    assert.equal(mid.join(""), transition);
    assert.equal(called, first);
    assert.notEqual(left, first);
  }
}

// Z08
{
  for (let n = 1; n <= 5; n++) {
    const model = workshopModels.Z08.run(n);
    assert.equal(model.data.detected.join(""), ["", "", "", "甲", "甲乙", "甲乙丙"][n]);
    assert.equal(model.data.expected.join(), "余2,不足,余0,数值错,类型错");
    assert.equal(model.rows.slice(1).flatMap(r => r[1]).filter(c => c[1] === "warn").length,
      model.data.detected.length);
  }
}

console.log("PASS 工程实战交互实验", Object.keys(workshopModels).length, "组，检查", runs, "种输入与各组独立断言");
