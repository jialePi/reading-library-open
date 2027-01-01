"use strict";

// Each slider has a label, bounds, initial value and comparison value.
const workshopModels = {

  A02: {
    title: "移动 UTF-8 的读取边界",
    context: "把 A课B 的五个字节分两次交给同一个解码器。第一块结束后先不关闭文件。",
    task: "把第一块从 2 字节改到 3 字节。第二次读之前，屏幕会多出一个字吗？",
    fields: [["第一块字节数", 1, 4, 2, 3]],
    run(split) {
      const bytes = new TextEncoder().encode("A课B");
      const reader = new TextDecoder("utf-8", {fatal: true});
      const first = reader.decode(bytes.slice(0, split), {stream: true});
      const done = new TextEncoder().encode(first).length;
      const rest = reader.decode(bytes.slice(split));
      const pending = split - done;
      return {
        heads: ["0", "1", "2", "3", "4"],
        rows: [
          ["字节", Array.from(bytes, (b, i) => [b.toString(16), i < split ? "mark" : "cool"])],
          ["第几块", Array.from(bytes, (_, i) => i < split ? ["1", "mark"] : ["2", "cool"])],
          ["读完首块", Array.from(bytes, (_, i) => i < done ? ["解", "mark"] :
            i < split ? ["等", "warn"] : ["未读", "dim"])],
        ],
        result: "先输出「" + first + "」，留存 " + pending + " 字节。读完再输出「" + rest + "」。",
        why: pending ? "「课」占 e8 af be 三个字节。已读到的部分先留在解码器里，等余下字节到齐。" :
          "此处恰好落在完整字符之间。试试把边界放在 e8 或 af 之后。",
        data: {first, pending, rest},
      };
    },
  },

  A05: {
    title: "缺测会把峰值移到第几条？",
    context: "依次收到 6 条学习记录，分钟数为 0、8、4、8、6 和可调的末条值。其中一条缺测。缺测占位置但不计入实测次数，0 是实测。最高值并列时保留最早的原始位置。",
    task: "把末条设为 8 分钟。让第 2 条缺测，再换成第 3 条缺测，观察首次峰值位置。把末条调到 9，结论又怎样变化？",
    fields: [["缺测位置", 1, 6, 2, 3], ["末条分钟", 0, 12, 8, 8]],
    run(missing, last) {
      const values = [0, 8, 4, 8, 6, last];
      values[missing - 1] = null;
      let count = 0, total = 0, peak = null, first = null;
      const steps = values.map((value, index) => {
        const update = value !== null && (peak === null || value > peak);
        if (value !== null) {
          count++;
          total += value;
          if (update) {
            peak = value;
            first = index + 1;
          }
        }
        return {count, total, peak, first, update};
      });
      const line = key => steps.map((step, i) => {
        const number = step[key];
        return [number === null ? "无" : String(number),
          values[i] === null ? "dim" : step.update ? "mark" : "cool"];
      });
      const ordinal = steps[first - 1].count;
      const ties = values.filter(v => v === peak).length;
      return {
        heads: values.map((_, i) => "第" + (i + 1) + "条"),
        rows: [
          ["分钟", values.map((v, i) => v === null ? ["缺测", "warn"] :
            [String(v), first === i + 1 ? "mark" : "cool"])],
          ["实测次数", line("count")],
          ["累计分钟", line("total")],
          ["当前峰值", line("peak")],
          ["首次位置", line("first")],
        ],
        result: "收到 6 条，实测 " + count + " 次，共 " + total + " 分钟。峰值 " + peak +
          " 分钟，最早出现在第 " + first + " 条。",
        why: "峰值首次出现时是第 " + ordinal + " 次实测。" +
          (missing < first ? "之前有一条缺测，原始位置比实测序号多 1。" : "缺测在它之后，两个序号相同。") +
          (ties > 1 ? "另有 " + (ties - 1) + " 条并列，首次位置保持不变。" : "这是唯一的最高值。") +
          (missing === 6 ? "末条本身缺测，调节它的分钟数不会改变结果。" : ""),
        data: {values, steps, count, total, peak, first, ordinal},
      };
    },
  },

  A07: {
    title: "删掉一个字，两个行尾会连起来吗？",
    context: "小档案由 A、前一行的行尾、X 组成。前行尾 1 表示 LF，2 表示 CR，3 表示 CRLF。X 的行尾 0 表示文件到此结束，1 表示 LF，2 表示 CRLF。有行尾时后面另有一行 B。每个字母、CR、LF 各占一字节，CRLF 合算一个行尾。偏移从 0 起算。",
    task: "先把保留 X 改成 0。若 X 的行尾是 LF，前行尾选哪种会少一行？再试试让 X 位于没有行尾的文件末端。",
    fields: [["前行尾", 1, 3, 2, 2], ["X 的行尾", 0, 2, 1, 1], ["保留 X", 0, 1, 1, 0]],
    run(left, right, keep) {
      const head = "A" + ["", "\n", "\r", "\r\n"][left];
      const tail = ["", "\nB", "\r\nB"][right];
      function inspect(text) {
        const bytes = [...text].map(c => c === "\r" ? "CR" : c === "\n" ? "LF" : c);
        const lines = [];
        let line = 1;
        for (let i = 0; i < text.length; i++) {
          lines.push(line);
          if (text[i] === "\n" || (text[i] === "\r" && text[i + 1] !== "\n")) line++;
        }
        return {bytes, lines, count: lines[lines.length - 1]};
      }
      const before = inspect(head + "X" + tail);
      const after = inspect(head + (keep ? "X" : "") + tail);
      const offsets = Array.from({length: before.bytes.length}, (_, i) => i);
      const cells = (values, top) => offsets.map(i => i >= values.length ? ["无", "dim"] :
        [String(values[i]), top && i === head.length ? "mark" :
          before.count !== after.count && !top && i >= head.length - 1 ? "warn" : "cool"]);
      return {
        heads: offsets.map(i => "偏" + i),
        rows: [
          ["原字节", cells(before.bytes, true)],
          ["原行号", cells(before.lines, true)],
          ["新字节", cells(after.bytes, false)],
          ["新行号", cells(after.lines, false)],
        ],
        result: "原有 " + before.count + " 行，修改后有 " + after.count + " 行。" +
          (before.count === after.count ? "行数保持不变。" : "少了一行，应拒绝这次修改。"),
        why: keep ? "X 仍然隔开两边的内容，所有字节位置不变。" :
          !right ? "X 是末行唯一的正文。清空后，前一行的行尾后面已经没有任何字节。" :
          before.count !== after.count ? "原本分开的 CR 和 LF 现在相邻，解析时只形成一个 CRLF 行尾。" :
          "原来属于 X 的行尾仍然独立。第二行变成空行，B 还是第三行。",
        data: {before, after},
      };
    },
  },

  A08: {
    title: "少存几个偏移，查一次要多读几行？",
    context: "六行正文依次为猫、可调个数的 X、A、南站、C、末。第三行用 CRLF 结束，末行无行尾，其余各行均以 LF 结束。每个汉字占 3 字节，字母、CR 和 LF 各占 1 字节。从第一行起按指定行数分组，每组只记第一行的起始偏移。查找时跳到不超过目标行的最近记录，再顺读到目标行。",
    task: "以第 6 行为目标，先每 3 行记一次，再每 4 行记一次。为什么间隔变大，这一次却少读了一行？调长第二行，看哪些偏移跟着变化。",
    fields: [["记录间隔（行）", 1, 6, 3, 4], ["目标行号", 1, 6, 6, 6], ["第二行 X 个数", 0, 8, 0, 0]],
    run(stride, target, count) {
      const encoder = new TextEncoder();
      const records = ["猫\n", "X".repeat(count) + "\n", "A\r\n", "南站\n", "C\n", "末"];
      const lengths = records.map(row => encoder.encode(row).length);
      let pos = 0;
      const starts = lengths.map(length => {
        const start = pos;
        pos += length;
        return start;
      });
      const marked = starts.map((_, i) => i % stride === 0);
      const offsets = starts.filter((_, i) => marked[i]);
      const group = Math.floor((target - 1) / stride);
      const first = group * stride + 1;
      const bytes = lengths.slice(first - 1, target).reduce((a, b) => a + b, 0);
      const calls = target - first + 1;
      return {
        heads: records.map((_, i) => "第" + (i + 1) + "行"),
        rows: [
          ["含尾字节", lengths.map(String)],
          ["行首偏移", starts.map(String)],
          ["索引", marked.map((save, i) => first === i + 1 ? ["跳到", "mark"] :
            save ? ["记录", "cool"] : ["不记", "dim"])],
          ["本次查找", records.map((_, i) => i + 1 === target ? ["取出", "mark"] :
            i + 1 >= first && i + 1 < target ? ["读过", "cool"] : ["未读", "dim"])],
        ],
        result: "索引存 " + offsets.length + " 个偏移。跳到偏移 " + offsets[group] +
          "，本次顺读 " + calls + " 行，共 " + bytes + " 字节。",
        why: "第 " + target + " 行所在组从第 " + first + " 行开始。" +
          (calls === 1 ? "这里直接读一次就得到目标。" :
            "要先读过 " + (calls - 1) + " 行才到目标。") +
          "间隔限制的是最坏情况下的读取行数，改变间隔也会改变分组起点。",
        data: {lengths, starts, offsets, first, bytes, calls},
      };
    },
  },

  B03: {
    title: "把一份预约提前一分钟",
    context: "七个格子各代表一分钟，从 0 开始。甲在 [0, 3) 借 2 台，丙在 [2, 6) 借 1 台。乙从指定时刻起借两分钟。预约到结束时刻立即归还，空出的设备可以当场转租。",
    task: "保持乙借 2 台、常备 3 台，把乙的开始时刻从 3 改到 2。峰值和累计台分钟会一起增加吗？",
    fields: [
      ["乙开始的分钟", 1, 5, 3, 2],
      ["乙借用台数", 1, 3, 2, 2],
      ["常备台数", 2, 5, 3, 3],
    ],
    run(start, amount, capacity) {
      const minutes = Array.from({length: 7}, (_, i) => i);
      const jobs = [[0, 3, 2], [start, start + 2, amount], [2, 6, 1]];
      const changes = Array(8).fill(0);
      for (const [left, right, machines] of jobs) {
        changes[left] += machines;
        changes[right] -= machines;
      }
      let used = 0;
      const load = minutes.map(i => (used += changes[i]));
      const peak = Math.max(...load);
      const duration = load.filter(n => n === peak).length;
      const total = load.reduce((s, n) => s + n, 0);
      const need = load.map(n => Math.max(n - capacity, 0));
      const extra = need.reduce((s, n) => s + n, 0);
      return {
        heads: minutes.map(String),
        rows: [
          ...jobs.map(([a, b, n], i) => ["甲乙丙"[i] + "借用", minutes.map(t =>
            a <= t && t < b ? [String(n), i === 1 ? "mark" : "cool"] : ["空", "dim"])]),
          ["净变化", minutes.map(t => (changes[t] > 0 ? "+" : "") + changes[t])],
          ["总占用", load.map(n => n === peak ? [n + "峰", "mark"] : String(n))],
          ["缺口", need.map(n => n ? [n + "台", "warn"] : ["0", "dim"])],
        ],
        result: "峰值 " + peak + " 台，共 " + duration + " 分钟。累计 " + total +
          " 台分钟，需临租 " + extra + " 台分钟。",
        why: (start < 3 ? "第 2 分钟三份预约重叠，合计 " + (3 + amount) + " 台。" :
          "乙开始时甲已经归还，两份预约没有重叠。") +
          "甲和丙固定使用 10 台分钟，乙使用 " + (2 * amount) + " 台分钟。移动乙不改变借用时长。",
        data: {load, changes, peak, duration, total, need, extra},
      };
    },
  },

  B07: {
    title: "同批发出能算作一次颠倒吗",
    context: "五张工单的标签用「发出→完成」记录分钟。每对只查一次。先发却后完成的两单填入完成时差。「同批」或「同完」不计，「顺」表示次序一致，圆点跳过重复或自身比较。",
    task: "乙仍在第 8 分钟完成，丁仍在第 5 分钟完成。把乙的发出时刻从 0 改到 1，原来乙与丙之间的两分钟时差还应计入吗？",
    fields: [["乙发出分钟", 0, 1, 0, 1], ["乙完成分钟", 4, 9, 8, 8], ["丁完成分钟", 3, 9, 5, 5]],
    run(start, second, fourth) {
      const labels = ["甲", "乙", "丙", "丁", "戊"];
      const sent = [0, start, 1, 2, 3];
      const done = [7, second, 6, fourth, 7];
      const pairs = [];
      let sum = 0, sameBatch = 0, sameFinish = 0;
      const rows = labels.map((label, i) => [
        label + " " + sent[i] + "→" + done[i],
        labels.map((other, j) => {
          if (j <= i) return ["·", "dim"];
          if (sent[i] === sent[j]) {
            sameBatch++;
            return ["同批", "cool"];
          }
          if (done[i] === done[j]) {
            sameFinish++;
            return ["同完", "cool"];
          }
          if (done[i] < done[j]) return "顺";
          const gap = done[i] - done[j];
          sum += gap;
          pairs.push(label + other);
          return [gap + "分", "mark"];
        }),
      ]);
      const focus = start === 1 ? "乙和丙同批发出，完成时间相差多少都不计。" :
        second > done[2] ? "乙比丙早发，晚 " + (second-done[2]) + " 分钟办完，这一对计入。" :
          second === done[2] ? "乙比丙早发，但两张同时完成。" : "乙比丙早发也早完成。";
      return {
        heads: labels,
        rows,
        result: "颠倒 " + pairs.length + " 对，完成时差总计 " + sum + " 分钟。涉及 " +
          pairs.join("、") + "。",
        why: focus + "共 10 对，先排除同批的 " + sameBatch + " 对，剩下的再排除同完的 " +
          sameFinish + " 对。",
        data: {pairs, sum, sameBatch, sameFinish},
      };
    },
  },

  C02: {
    title: "看八次读图如何争用缓存槽",
    context: "图有 5 行，每行 16 个有效像素，每像素 4 字节，行尾可加填充。起点为 0，坐标从 0 算。连续读 4 列，每列先读第 0 行再读对照行。缓存起初为空，每 16 字节一块，块号除以 4 的余数指定唯一槽位。",
    task: "对照第 4 行时，把每行填充从 0 改为 1 个像素。第三次读取还要重新取块吗？再试试对照第 1 行。",
    fields: [
      ["每行填充像素数", 0, 4, 0, 1],
      ["对照行号", 1, 4, 4, 4],
      ["起始列号", 0, 12, 0, 0],
    ],
    run(padding, row, start) {
      const slots = Array(4).fill(null);
      const seen = new Set();
      const visits = [];
      for (let col = start; col < start + 4; col++) {
        for (const r of [0, row]) {
          const address = (r * (16 + padding) + col) * 4;
          const block = Math.floor(address / 16);
          const slot = block % 4;
          const old = slots[slot];
          const state = old === block ? "命中" : seen.has(block) ? "重取" : "首次";
          visits.push({address, block, slot, old, state});
          slots[slot] = block;
          seen.add(block);
        }
      }
      const again = visits.filter(v => v.state === "重取");
      const misses = seen.size + again.length;
      const first = again[0];
      return {
        heads: visits.map((_, i) => "第" + (i + 1) + "次"),
        rows: [
          ["字节地址", visits.map(v => String(v.address))],
          ["要读的块", visits.map(v => String(v.block))],
          ["槽号", visits.map(v => String(v.slot))],
          ["槽内原块", visits.map(v => v.old === null ? ["空", "dim"] : String(v.old))],
          ["结果", visits.map(v => [v.state, v.state === "命中" ? "cool" : v.state === "重取" ? "warn" : "mark"])],
        ],
        result: "8 次读取中，命中 " + (8 - misses) + " 次，首次取块 " + seen.size + " 次，重复取块 " + again.length + " 次。",
        why: first ? "第 " + (visits.indexOf(first) + 1) + " 次需要块 " + first.block + "，槽 " + first.slot + " 已换成块 " + first.old + "，只能重取。" :
          "行跨度是 " + ((16 + padding) * 4) + " 字节。这八次访问中，每个不同的块只取一次，后续重读时仍在原槽。",
        data: {visits, misses},
      };
    },
  },

  C03: {
    title: "移动第二笔写入，数出实际复制的页",
    context: "进程 P 和 Q 起初都看到 ABCDEFGH，地址从 0 开始，每页 4 字节，共用页框 0 和 1。每个进程第一次写某页时才解除本页写保护，仍有另一进程共用才复制整页。第一笔由 P 写 x，第二笔写 y。两笔完成前进程都不会退出。",
    task: "让 P 写地址 1，Q 写地址 2，再把 Q 的地址换到 4。两次实验解除写保护的次数相同，为什么占用的页框数不同？",
    fields: [
      ["P 首次写入地址", 0, 7, 1, 1],
      ["第二笔地址", 0, 7, 2, 4],
      ["第二笔由谁写（0 为 P，1 为 Q）", 0, 1, 1, 1],
    ],
    run(first, second, who) {
      const frames = ["ABCD", "EFGH"];
      const table = [[0, 1], [0, 1]];
      const writable = [new Set(), new Set()];
      const shots = [];
      const record = (change, action) => shots.push({
        change, action, count: frames.length,
        pages: table.flatMap(mapping => mapping.map(n => frames[n])),
        mapping: table.map(m => m.join("、")),
      });
      record(-1, "尚未写");
      for (const [pid, address, letter] of [[0, first, "x"], [who, second, "y"]]) {
        const page = Math.floor(address / 4);
        const offset = address % 4;
        const old = table[pid][page];
        let action = "直接写";
        if (!writable[pid].has(page)) {
          writable[pid].add(page);
          action = "只解保护";
          if (table[1 - pid][page] === old) {
            table[pid][page] = frames.push(frames[old]) - 1;
            action = "复制页";
          }
        }
        const id = table[pid][page];
        frames[id] = frames[id].slice(0, offset) + letter + frames[id].slice(offset + 1);
        record(2 * pid + page, action);
      }
      const faults = writable[0].size + writable[1].size;
      const actor = who ? "Q" : "P";
      return {
        heads: ["起初", "P 写 " + first, actor + " 写 " + second],
        rows: [
          ...["P 第0页", "P 第1页", "Q 第0页", "Q 第1页"].map((label, i) =>
            [label, shots.map(s => [s.pages[i], i === s.change ? "mark" : "dim"])]),
          ...["P 的页框", "Q 的页框"].map((label, i) => [label, shots.map(s => s.mapping[i])]),
          ["本次处理", shots.map(s => [s.action, s.action === "复制页" ? "mark" : "cool"])],
          ["在用页框", shots.map(s => String(s.count))],
        ],
        result: "触发写保护异常 " + faults + " 次，复制 " + (frames.length - 2) + " 页，最后用 " + frames.length + " 个页框。",
        why: frames.length === 4 ? "两笔落在不同页，各自第一次写入时都还有另一方共用，因此复制了 8 字节。" :
          who ? "Q 首次写这一页时仍有写保护。P 已搬到新页框，旧页框只归 Q，解除保护就能写。" :
          "P 第二次写同一页时已独占新页框，也已经可以写，第二笔不再复制。",
        data: {shots, faults, copies: frames.length - 2},
      };
    },
  },

  C08: {
    title: "同样的计算量，调短时间片后谁先看到结果",
    context: "所有时长按毫秒计。预览 A、窗口 B、页码 C 在时刻 0 依次入队，B 需要 2 毫秒，C 需要 1 毫秒。队首一次最多算一个时间片，没做完回队尾。换人时先付切换费用，首次开工和同一人继续计算免费。首次开算即显示进度。",
    task: "把时间片从 4 调到 1，比较窗口 B 的第一次提示和完整内容各在何时出现。再去掉切换费用，看看整批完工时间还有没有差距。",
    fields: [
      ["每片毫秒数", 1, 8, 4, 1],
      ["换人耗时（毫秒）", 0, 3, 1, 1],
      ["预览所需毫秒数", 2, 10, 8, 8],
    ],
    run(q, cost, work) {
      const need = [work, 2, 1], left = need.slice();
      const ready = [0, 1, 2];
      const first = [], end = [], turns = [0, 0, 0];
      const order = [];
      let now = 0, previous = null;
      while (ready.length) {
        const task = ready.shift();
        if (task !== previous) {
          if (previous !== null) now += cost;
          order.push("ABC"[task]);
        }
        if (!turns[task]) first[task] = now;
        turns[task]++;
        const used = Math.min(left[task], q);
        now += used;
        left[task] -= used;
        if (left[task]) ready.push(task);
        else end[task] = now;
        previous = task;
      }
      const switches = order.length - 1;
      const wait = end.map((time, i) => time - need[i]);
      return {
        heads: ["预览 A", "窗口 B", "页码 C"],
        rows: [
          ["计算时长", need.map(String)],
          ["领取片数", turns.map(String)],
          ["首次开算", first.map((v, i) => [String(v), i === 1 ? "mark" : "cool"])],
          ["完成时刻", end.map(v => [String(v), v === now ? "warn" : "cool"])],
          ["累计等待", wait.map(String)],
        ],
        result: "B 在第 " + first[1] + " 毫秒先显示进度，第 " + end[1] + " 毫秒完成。整批用时 " + now + " 毫秒。",
        why: "把连续执行的同一人合起来，顺序是 " + order.join(" → ") + "。计算用 " + (work + 3) +
          " 毫秒，换人 " + switches + " 次，共加 " + switches * cost + " 毫秒。" +
          (turns[1] > 1 ? "B 只算了 1 毫秒就得回队尾，再等一次。" : "B 在第一个时间片内就能完成。"),
        data: {first, end, wait, turns, switches, now},
      };
    },
  },

  D04: {
    title: "看工位怎样排满八秒",
    context: "一个工位按到达顺序处理 A、B、C、D，分别在第 0、1、2、3 秒到达。A 用 3 秒，C、D 各用 1 秒，B 的用时可调。A、C、D 分别须在第 3、5、6 秒结束，压线合格。每格从所标时刻开始，占一秒。已接下的任务都会做完。",
    task: "固定一个等待位，把 B 的耗时从 3 秒改成 2 秒。只查空位和同时核对截止时间，哪一种能让 C 排进去？",
    fields: [["B 耗时（秒）", 1, 3, 3, 2], ["B 截止时刻（秒）", 4, 6, 5, 5], ["等待位", 0, 2, 1, 1]],
    run(duration, deadline, seats) {
      const jobs = [["A", 0, 3, 3], ["B", 1, duration, deadline], ["C", 2, 1, 5], ["D", 3, 1, 6]];
      const ticks = Array.from({length: 8}, (_, i) => i);
      function plan(check) {
        const accepted = [], rejected = {};
        for (const [name, at, cost, limit] of jobs) {
          const start = Math.max(at, accepted.at(-1)?.end ?? 0);
          const end = start + cost;
          const waiting = accepted.filter(item => item.start > at).length;
          if (start > at && waiting >= seats) rejected[name] = "已满";
          else if (check && end > limit) rejected[name] = "超时";
          else accepted.push({name, at, start, end, late: end > limit});
        }
        const good = accepted.filter(item => !item.late).length;
        return {accepted, rejected, good};
      }
      const plain = plan(false), checked = plan(true);
      function rows(label, plan) {
        const work = ticks.map(t => {
          const active = plan.accepted.find(x => x.start <= t && t < x.end);
          if (!active) return ["空", "dim"];
          return active.late ? [active.name + "迟", "warn"] : [active.name, "cool"];
        });
        const queue = ticks.map(t => {
          const names = plan.accepted.filter(x => x.at <= t && t < x.start).map(x => x.name).join("");
          return names ? [names, "mark"] : ["空", "dim"];
        });
        return [[label + "工位", work], [label + "排队", queue]];
      }
      const c = plan => plan.rejected.C ? "拒绝 C（" + plan.rejected.C + "）" : "接下 C";
      return {
        heads: ticks.map(t => t + "秒"),
        rows: [
          ["到达", ticks.map(t => t < 4 ? jobs[t][0] : ["无", "dim"])],
          ...rows("仅容量", plain), ...rows("查时限", checked),
        ],
        result: "仅查容量接下 " + plain.accepted.length + " 份，按时 " + plain.good + " 份。核对时限后接下 " + checked.accepted.length + " 份，按时 " + checked.good + " 份。",
        why: "B 最早在第 " + (3 + duration) + " 秒完成，截止时刻为第 " + deadline + " 秒。仅查容量时" + c(plain) + "，核对时限时" + c(checked) + "。带「迟」的工位格表示该任务会迟到。",
        data: {plain, checked},
      };
    },
  },

  D07: {
    title: "借第二次请求判断第一趟哪边慢",
    context: "时间用整数毫秒。甲从终端 0 发出，服务端 6 收、8 回，终端 8 收到。乙从终端 10 发出，服务端收到后用 2 毫秒处理再发回。两块钟走速相同，偏移是服务端读数减同时的终端读数。两次去程和回程都不能为负。只列甲允许的偏移。",
    task: "乙的终端接收时刻固定为 14。把服务端接收时刻从 14 改到 16，能否确定甲的回程更久？再试服务端 18、终端 13，看看两条记录还能不能同时成立。",
    fields: [["乙到达服务端（毫秒）", 10, 18, 14, 16], ["乙回到终端（毫秒）", 12, 17, 14, 14]],
    run(received, end) {
      const offsets = [0, 1, 2, 3, 4, 5, 6];
      const reply = received + 2;
      const lower = reply - end, upper = received - 10;
      const possible = offsets.filter(x => lower <= x && x <= upper);
      const decision = !possible.length ? "记录冲突" :
        possible.every(x => 6 - x > x) ? "甲去程更久" :
        possible.every(x => 6 - x < x) ? "甲回程更久" :
        possible.length === 1 ? "甲两程相等" : "甲的方向无法确定";
      const describe = x => x < 3 ? "去慢" : x > 3 ? "回慢" : "相等";
      const number = t => [String(t), t < 0 ? "warn" : "cool"];
      const why = possible.length
        ? "同时可行的偏移为 " + possible.join("、") + " 毫秒。偏移每增加 1，甲的去程就少 1 毫秒，回程就多 1 毫秒。"
        : "甲只允许 0 至 6 毫秒。乙需要的偏移与甲不重合，应先查请求配对和时钟记录。";
      return {
        heads: offsets.map(x => "偏移" + x),
        rows: [
          ["甲去程", offsets.map(x => number(6 - x))],
          ["甲回程", offsets.map(number)],
          ["乙去程", offsets.map(x => number(upper - x))],
          ["乙回程", offsets.map(x => number(x - lower))],
          ["甲的判断", offsets.map(x => possible.includes(x) ? [describe(x), "mark"] : ["排除", "dim"])],
        ],
        result: decision + "。乙的结果在服务端第 " + reply + " 毫秒发回，允许的偏移为 " + lower + " 至 " + upper + " 毫秒。",
        why,
        data: {possible, decision, reply, lower, upper},
      };
    },
  },

  D08: {
    title: "改派时间与关机时间要分别看",
    context: "第 0 秒发出撤机通知。甲乙丙丁于第 0、1、3、4 秒到达，分别工作 2、2、1、1 秒，原去旧机。从改派时刻起转去新机。新机第 0 秒先有戊做 2 秒。每台只有一工位，先到先做。关机时旧单刚好完成算交付，未完成及随后误派的都会丢失。新机按到达到完成计时，超时也继续做。每格从所标时刻起算一秒。",
    task: "先在第 4 秒改派，关机从第 4 秒推到第 5 秒。丙的结果能保住吗？再提前到第 0 秒改派，检查新机上谁要等太久。",
    fields: [["改派时刻（秒）", 0, 5, 4, 4], ["关机时刻（秒）", 0, 8, 4, 5], ["新机时限（秒）", 1, 6, 3, 3]],
    run(lag, stop, limit) {
      const jobs = [["戊", 0, 2], ["甲", 0, 2], ["乙", 1, 2], ["丙", 3, 1], ["丁", 4, 1]];
      const ticks = Array.from({length: 8}, (_, i) => i);
      const old = [], next = [];
      for (const [name, at, cost] of jobs) {
        const queue = name !== "戊" && at < lag ? old : next;
        const start = Math.max(at, queue.at(-1)?.end ?? 0);
        queue.push({name, at, start, end: start + cost});
      }
      const lost = old.filter(x => x.end > stop).map(x => x.name);
      const late = next.filter(x => x.end - x.at > limit).map(x => x.name);
      const earliest = Math.max(lag, old.at(-1)?.end ?? 0);
      function active(plan, t, failures, suffix) {
        const job = plan.find(x => x.start <= t && t < x.end);
        if (!job) return ["空", "dim"];
        return failures.includes(job.name) ? [job.name + suffix, "warn"] : [job.name, "cool"];
      }
      const oldResult = lost.length ? "旧机未能交付" + lost.join("、") : "旧机没有丢单";
      const newResult = late.length ? "新机上的" + late.join("、") + "超时" : "新机没有超时";
      return {
        heads: ticks.map(t => t + "秒"),
        rows: [
          ["甲乙丙丁去向", ticks.map(t => t < lag ? ["旧机", "mark"] : ["新机", "cool"])],
          ["旧机计划", ticks.map(t => active(old, t, lost, "丢"))],
          ["旧机实做", ticks.map(t => t >= stop ? ["关机", "dim"] : active(old, t, lost, "丢"))],
          ["新机实做", ticks.map(t => active(next, t, late, "迟"))],
          ["新机等候", ticks.map(t => {
            const waiting = next.filter(x => x.at <= t && t < x.start);
            return waiting.length ? [waiting.map(x => x.name).join(""), "mark"] : ["无", "dim"];
          })],
        ],
        result: "最早可在第 " + earliest + " 秒关机。当前安排下，" + oldResult + "，" + newResult + "。",
        why: (old.length ? "旧机若保持工作，最后完成时刻为 " + old.at(-1).end + " 秒，还要等到第 " + lag + " 秒改派。" : "第 0 秒已改派，旧机没有待交付的工作。") + "标「丢」的旧单无法完整交付，标「迟」的新机工单等待超过 " + limit + " 秒。",
        data: {old, next, lost, late, earliest},
      };
    },
  },

  E01: {
    title: "一张工单能连出几行",
    context: "工时每条 15 分钟，材料每条 400 分。以一张工单为起点，按单号依次左连接两张明细表。每格代表一行结果，标出再次计入的项目。缺一侧就补一格空值。",
    task: "保持两条工时，把材料从 2 条改成 1 条。哪一项仍然多算？再试试没有材料的情况。",
    fields: [["工时条数", 0, 4, 2, 2], ["材料条数", 0, 4, 2, 1]],
    run(times, parts) {
      const heads = Array.from({length: 4}, (_, j) => parts === 0 && j === 0 ? "无材料" : "料" + (j + 1));
      let count = 0, minutes = 0, cents = 0;
      const rows = Array.from({length: 4}, (_, i) => {
        const cells = heads.map((_, j) => {
          if (i >= Math.max(1, times) || j >= Math.max(1, parts)) return ["—", "dim"];
          count++;
          if (times) minutes += 15;
          if (parts) cents += 400;
          if (!times && !parts) return ["空行", "dim"];
          if (!times) return ["仅材料", "cool"];
          if (!parts) return ["仅工时", "cool"];
          if (i && j) return ["两项重", "warn"];
          if (i) return ["材料重", "mark"];
          if (j) return ["工时重", "mark"];
          return ["首配", "cool"];
        });
        return [times === 0 && i === 0 ? "无工时" : "工" + (i + 1), cells];
      });
      const rawMinutes = times * 15, rawCents = parts * 400;
      return {
        heads, rows,
        result: "连接产生 " + count + " 行。直接加总得 " + minutes + " 分钟、" + cents +
          " 分。按原始明细应为 " + rawMinutes + " 分钟、" + rawCents + " 分。",
        why: times && parts ?
          "按从左到右、从上到下读。每条工时出现 " + parts + " 次，每条材料出现 " + times +
          " 次。两表先分别汇总到每单一行就没有这种重复。" :
          "左连接保留工单。缺少的明细一侧只补一次空值，没有实际金额或工时可加。",
        data: {count, minutes, cents, rawMinutes, rawCents},
      };
    },
  },

  E07: {
    title: "哪一天有两份价格，哪一天没有价格",
    context: "核对第 0 至第 7 天。价表甲从第 0 天生效，乙只用两天，丙一直用到第 7 天结束。生效日算入，停用日不算。第 0、2、4、6 天各有一张工单，内连接时每匹配一份价表就产生一行。",
    task: "让甲第 4 天停用，乙第 2 天生效，丙第 5 天生效。为什么连接后仍是四行？再把甲改到第 2 天停用、丙改到第 4 天生效。",
    fields: [["甲停用日", 1, 8, 4, 2], ["乙生效日", 0, 6, 2, 2], ["丙生效日", 0, 7, 5, 4]],
    run(end, middle, start) {
      const days = Array.from({length: 8}, (_, i) => i);
      const intervals = [[0, end], [middle, middle + 2], [start, 8]];
      const active = intervals.map(([a, b]) => days.map(d => a <= d && d < b));
      const count = days.map(d => active.filter(line => line[d]).length);
      const gaps = days.filter(d => !count[d]);
      const overlaps = days.filter(d => count[d] > 1);
      const jobs = days.filter(d => d % 2 === 0);
      const missed = jobs.filter(d => !count[d]).length;
      const extra = jobs.reduce((sum, d) => sum + Math.max(0, count[d] - 1), 0);
      const joined = 4 - missed + extra;
      const rows = active.map((line, i) => ["价表" + "甲乙丙"[i], line.map((on, d) =>
        on ? ["生效", count[d] > 1 ? "mark" : "cool"] : ["—", "dim"])]);
      rows.push(["覆盖", count.map(n => n === 1 ? ["1 份", "cool"] :
        [n ? n + " 份" : "无价", "warn"])]);
      rows.push(["工单", days.map(d => d % 2 ? ["无单", "dim"] :
        !count[d] ? ["丢失", "warn"] : [count[d] + " 行", count[d] > 1 ? "warn" : "cool"])]);
      const describe = (list, issue) => list.length ? "第 " + list.join("、") + " 天" + issue + "。" : "";
      return {
        heads: days.map(i => "第" + i + "天"), rows,
        result: "四张工单漏掉 " + missed + " 张，另多计 " + extra + " 行，连接后共 " + joined + " 行。",
        why: describe(gaps, "缺少价格") + describe(overlaps, "有多份价格") +
          (extra && extra === missed ? "漏单与重复的行数正好相抵，总数看不出差异。" :
           days.some(d => d % 2 && count[d] !== 1) ? "没有工单的日子也存在定价问题，查工单会漏掉它。" :
           gaps.length || overlaps.length ? "每张工单都应恰好匹配一份价表。" : "八天都恰有一份价表生效。"),
        data: {count, gaps, overlaps, missed, extra, joined},
      };
    },
  },

  F03: {
    title: "复核名额分给哪几票",
    context: "A 至 E 每票占一个名额，复核费均为 3 元。延误损失和能挽回的比例见下表。按风险从高到低用满名额，另一方案只选净收益为正的票，按收益降序选择，平手按字母顺序。",
    task: "保持两个名额，把 C 的挽回比例从 80% 降到 20%。哪一票会补位？再逐点增加，找到 C 第一次回到名单的比例。",
    fields: [["名额数", 0, 5, 2, 2], ["C 的挽回比例（%）", 0, 100, 80, 20]],
    run(slots, effect) {
      const names = ["A", "B", "C", "D", "E"];
      const risk = [90, 80, 50, 40, 10];
      const loss = [10, 20, 40, 50, 60];
      const rescue = [20, 50, effect, 50, 50];
      const gain = risk.map((p, i) => p * loss[i] * rescue[i] / 100 - 300);
      const byRisk = risk.map((_, i) => i).slice(0, slots);
      const byGain = risk.map((_, i) => i).filter(i => gain[i] > 0)
        .sort((a, b) => gain[b] - gain[a] || a - b).slice(0, slots);
      const cost = plan => 7100 - plan.reduce((s, i) => s + gain[i], 0);
      const cells = (plan, color) => names.map((_, i) =>
        plan.includes(i) ? ["复核", color] : ["跳过", "dim"]);
      const cash = cents => String(cents / 100);
      const saved = cost(byRisk) - cost(byGain);
      const unused = slots - byGain.length;
      const why = !slots ? "没有复核名额，两套方案都保留 71 元原始期望成本。" :
        "C 的净收益为 0.5 × 40 × " + effect + "% − 3 = " + cash(gain[2]) + " 元。" +
        (unused ? "其余票没有正收益，因此留空 " + unused + " 个名额。" :
          "只有正收益才能入选，最后一个入选名额给了 " + names[byGain.at(-1)] + "。");
      return {
        heads: names,
        rows: [
          ["风险", risk.map(p => p + "%")],
          ["损失（元）", loss.map(String)],
          ["挽回比例", rescue.map(p => p + "%")],
          ["净收益（元）", gain.map(g => [cash(g), g > 0 ? "cool" : g < 0 ? "warn" : "dim"])],
          ["按风险", cells(byRisk, "mark")],
          ["按净收益", cells(byGain, "cool")],
        ],
        result: "期望成本分别为 " + cash(cost(byRisk)) + " 元和 " + cash(cost(byGain)) +
          " 元。按净收益分配可节省 " + cash(saved) + " 元。",
        why,
        data: {gain, byRisk, byGain, saved, cost: cost(byGain)},
      };
    },
  },

  F07: {
    title: "同一批标签，哪种平均支持换版",
    context: "120 本资料中，100 本应标编程，5 本应标排版，可同时标注。甲编程全对、排版全漏。乙的编程只会漏报，排版可能漏报或误报。每类 F1 为两倍命中数除以应标与实标之和。",
    task: "让乙的排版保持命中 4、误报 1，从漏报 12 个编程标签开始逐个减少。少漏到几个时，微平均和宏平均才都严格支持乙？",
    fields: [["乙漏报编程", 0, 20, 12, 3], ["乙命中排版", 0, 5, 4, 4], ["乙误报排版", 0, 3, 1, 1]],
    run(miss, hit, extra) {
      function entry(tp, fp, fn) {
        const denom = 2*tp + fp + fn;
        return {tp, fp, fn, denom, f1: 2*tp / denom};
      }
      function summary(a, b) {
        const size = a.denom + b.denom;
        return {micro: 2*(a.tp+b.tp) / size, macro: (a.f1+b.f1) / 2, rare: b.denom / size};
      }
      const stats = [entry(100, 0, 0), entry(0, 0, 5), entry(100-miss, 0, miss), entry(hit, extra, 5-hit)];
      const old = summary(stats[0], stats[1]);
      const next = summary(stats[2], stats[3]);
      const lead = key => Math.abs(old[key] - next[key]) < 1e-12 ? "平手" :
        old[key] > next[key] ? "甲领先" : "乙领先";
      const pct = n => (100*n).toFixed(2) + "%";
      const comparison = key => pct(old[key]) + " 对 " + pct(next[key]) + "，" + lead(key);
      return {
        heads: ["甲·编程", "甲·排版", "乙·编程", "乙·排版"],
        rows: [
          ["应标", stats.map(s => String(s.tp + s.fn))],
          ["实标", stats.map(s => String(s.tp + s.fp))],
          ["命中", stats.map(s => [String(s.tp), s.tp ? "cool" : "dim"])],
          ["误报", stats.map(s => [String(s.fp), s.fp ? "warn" : "dim"])],
          ["漏报", stats.map(s => [String(s.fn), s.fn ? "warn" : "dim"])],
          ["分母", stats.map(s => [String(s.denom), "mark"])],
          ["单类 F1", stats.map(s => String(Number(s.f1.toFixed(2))))],
        ],
        result: "按甲、乙顺序，微平均 " + comparison("micro") + "。宏平均 " + comparison("macro") + "。",
        why: "微平均合并计数后计算，排版的分母在甲占 " + pct(old.rare) +
          "，在乙占 " + pct(next.rare) + "。宏平均先算各类 F1，排版始终占一半。比较使用未舍入的数。",
        data: {stats, old, next},
      };
    },
  },

  G02: {
    title: "逐轮缩小回归范围",
    context: "版本号为 0 至 7。0 已通过，7 已失败。从指定的首次失败版本开始，之后全部失败。排查者只看试过的版本，每轮取已知通过与失败端点的中点，遇小数向下取整。",
    task: "固定首次失败版本为 5，把试验轮数从 0 加到 3。每次先猜会试哪个版本，再看候选栏。若首次失败改为 1，几轮就够了？",
    fields: [["首次失败版本", 1, 7, 5, 5], ["最多试验轮数", 0, 3, 1, 3]],
    run(boundary, rounds) {
      const versions = Array.from({length: 8}, (_, i) => i);
      const tested = new Map([[0, "通过"], [7, "失败"]]);
      const probes = [];
      let low = 0, high = 7;
      const evidence = focus => versions.map(i => {
        if (!tested.has(i)) return ["未试", "dim"];
        return [tested.get(i), i === focus ? "mark" : i < boundary ? "cool" : "warn"];
      });
      const rows = [["起点", evidence(null)]];
      while (low + 1 < high && probes.length < rounds) {
        const mid = Math.floor((low + high) / 2);
        probes.push(mid);
        if (mid < boundary) low = mid;
        else high = mid;
        tested.set(mid, mid < boundary ? "通过" : "失败");
        rows.push(["第" + probes.length + "轮", evidence(mid)]);
      }
      const options = versions.filter(i => low < i && i <= high);
      const next = options.length > 1 ? Math.floor((low + high) / 2) : null;
      rows.push(["首错候选", versions.map(i => options.includes(i) ?
        [options.length === 1 ? "确定" : "可能", "mark"] : ["排除", "dim"])]);
      return {
        heads: versions.map(String),
        rows,
        result: "除两端外试了 " + probes.length + " 次。" +
          (next === null ? "已定位，首次失败在版本 " + high + "。" :
           "还有 " + options.length + " 个候选，下一步试版本 " + next + "。"),
        why: "版本 " + low + " 已通过，版本 " + high + " 已失败。" +
          (next === null ? "两端已相邻，继续增加轮数也无需再试。" :
           "首错必须晚于通过位置，但可能恰好就是已知失败的右端。"),
        data: {low, high, probes, options, next},
      };
    },
  },

  G06: {
    title: "按了回车，读取器还在等什么？",
    context: "准备发送六行字幕，依次是甲、空行、END、乙、END、丙。第三行可加一个前缀 >。只有独占一行的 END 结束本段，前缀 > 只去掉一次，余下文字直接当台词。已到的行都带换行。开关 1 表示是，0 表示否。若输入已结束，未到的行不会再来。",
    task: "只送三行，切换第三行的前缀。什么时候能交出字幕？让第三行带前缀，再比较通道开放和输入已结束时的结果。",
    fields: [["已到行数", 0, 6, 3, 3], ["第三行带前缀", 0, 1, 1, 0], ["输入已结束", 0, 1, 0, 0]],
    run(received, escaped, closed) {
      const source = ["甲", "", escaped ? ">END" : "END", "乙", "END", "丙"];
      const lines = [];
      let stop = 0;
      const steps = source.map((text, i) => {
        if (i >= received) return closed ? "缺失" : "未到";
        if (stop) return "留存";
        if (text === "END") {
          stop = i + 1;
          return "结束";
        }
        lines.push(text.startsWith(">") ? text.slice(1) : text);
        return "台词";
      });
      const status = stop ? "交付" : closed ? "截断" : "等待";
      const left = stop ? received - stop : 0;
      const label = s => s === "" ? "空行" : s;
      return {
        heads: source.map((_, i) => "第" + (i + 1) + "行"),
        rows: [
          ["原计划", source.map(label)],
          ["本段处理", steps.map(s => [s, s === "结束" ? "mark" : s === "台词" ? "cool" :
            s === "缺失" ? "warn" : "dim"])],
          ["段内内容", steps.map((s, i) => s === "台词" ? [label(lines[i]), "cool"] : ["无", "dim"])],
        ],
        result: status + "。本次读到 " + lines.length + " 行台词。" +
          (stop ? "已到但尚未读取的还有 " + left + " 行。" : "这批台词尚不能交付。"),
        why: stop ? "第 " + stop + " 行是第一个未转义的 END，读完它立即返回。空行也占一行台词。" :
          (received >= 3 ? "第三行去掉前缀后是台词 END。" : "") +
          (closed ? "尚未读到结束标记，下一次读取将得到空串，报告输入不完整。" :
            "尚未收到结束标记，通道仍开着，读取器正在等下一行。"),
        data: {status, steps, lines, stop, left},
      };
    },
  },

  H02: {
    title: "移动轨道旁的定位点",
    context: "平面坐标以米为单位，横轴 x 向右、纵轴 y 向上。轨道只在 A(1,1) 与 B(4,4) 之间。P 是定位点，Q 是轨道最近点。若 Q 在两个整数格之间，图中用「邻」标出夹住它的两点。",
    task: "保持 y 为 4，把 x 从 2 移到 5。垂足越过 B 后，最近位置还能沿直线移动吗？",
    fields: [["定位点 x", 0, 5, 2, 5], ["定位点 y", 0, 5, 4, 4]],
    run(x, y) {
      const axis = [0, 1, 2, 3, 4, 5];
      const dot = 3 * (x - 1) + 3 * (y - 1);
      const raw = dot / 18;
      const t = Math.max(0, Math.min(1, raw));
      const q = 1 + 3 * t;
      const distance = Math.hypot(x - q, y - q);
      const rows = axis.slice().reverse().map(j => ["y=" + j, axis.map(i => {
        const point = i === x && j === y;
        const foot = i === q && j === q;
        if (point && foot) return ["P=Q", "mark"];
        if (point) return ["P", "mark"];
        if (foot) return [q === 1 ? "Q=A" : q === 4 ? "Q=B" : "Q", "cool"];
        if (i !== j || i < 1 || i > 4) return ["·", "dim"];
        const label = i === 1 ? "A" : i === 4 ? "B" : "段";
        return Math.abs(i - q) === 0.5 ? [label + "邻", "cool"] : label;
      })]);
      const why = raw < 0 ? "垂足落在 A 之前，比例截为 0，选起点 A。" :
        raw > 1 ? "垂足越过 B，比例截为 1，选终点 B。" :
        distance === 0 ? "定位点正好在线段上，无须移动。" :
        "垂足仍在线段内，保留投影比例。整数网格之间的位置也可以选。";
      return {
        heads: axis.map(i => "x=" + i),
        rows,
        result: "P(" + x + ", " + y + ") 最近的位置是 Q(" + q + ", " + q +
          ")，距离约 " + distance.toFixed(2) + " 米。",
        why: "方向向量为 (3, 3)，点积为 " + dot + "，除以长度平方 18 得到直线上的比例。" + why,
        data: {dot, raw, t, q, distance},
      };
    },
  },

  H06: {
    title: "移动三角板的第三个角",
    context: "俯视图每格 1 毫米。A 在 (0,0)，B 在 (4,0)，C 的纵坐标为 4。三个角的高度依次为 2、18、10 毫米。三角板是平面，数字表示各点高度，P 是探针，边界也算板内。",
    task: "把探针留在 (1,2)，将 C 的横坐标从 2 移到 4。为什么探针还在方框内，却测不到板面？",
    fields: [["C 的横坐标", 0, 4, 2, 4], ["探针 x", 0, 4, 1, 1], ["探针 y", 0, 4, 2, 2]],
    run(c, x, y) {
      const axis = [0, 1, 2, 3, 4];
      function weights(i, j) {
        const b = 4 * i - c * j;
        const z = 4 * j;
        return [16 - b - z, b, z];
      }
      function height(i, j) {
        const [wa, wb, wc] = weights(i, j);
        return Math.min(wa, wb, wc) < 0 ? null : (2 * wa + 18 * wb + 10 * wc) / 16;
      }
      const values = axis.map(j => axis.map(i => height(i, j)));
      const rows = axis.slice().reverse().map(j => ["y=" + j, axis.map(i => {
        const mark = i === x && j === y;
        const h = values[j][i];
        if (h === null) return mark ? ["P外", "warn"] : ["·", "dim"];
        const corner = i === 0 && j === 0 ? "A" : i === 4 && j === 0 ? "B" :
          i === c && j === 4 ? "C" : "";
        if (mark) return ["P" + corner + h, "mark"];
        return corner ? [corner + h, "cool"] : String(h);
      })]);
      const w = weights(x, y);
      const value = values[y][x];
      const outside = w.findIndex(n => n < 0);
      const note = outside >= 0 ? "角 " + "ABC"[outside] + " 的权重为负，探针越过了对边。" :
        w.includes(0) ? "至少一个权重为零，探针在边界上。" : "三个权重都为正，探针在板内。";
      return {
        heads: axis.map(i => "x=" + i),
        rows,
        result: "探针 P(" + x + ", " + y + ")" +
          (value === null ? " 不在板面上。" : " 的高度为 " + value + " 毫米。"),
        why: "A、B、C 的权重分别是 " + w.map(n => n + "/16").join("、") + "。" + note,
        data: {values, w, value},
      };
    },
  },

  H08: {
    title: "从一串同价预约里挑最早的",
    context: "五天的完工分钟依次是 0、1、1、3、6。每天都在同一整数分钟接货。车到早了付司机等待费，到晚了付交接台占用费，表中按五天合计，单位为元。「后移」是预约再晚一分钟多付的钱，负数表示节省。",
    task: "早到每分钟仍收 3 元，把晚到单价从 2 降到 1。哪几分钟原本同价，现在还一样吗？",
    fields: [["早到每分钟费用", 1, 5, 3, 3], ["晚到每分钟费用", 1, 5, 2, 1], ["试约分钟", 0, 6, 1, 1]],
    run(early, late, choice) {
      const times = [0, 1, 2, 3, 4, 5, 6];
      const finished = [0, 1, 1, 3, 6];
      const waiting = times.map(x => early * finished.reduce((s, t) => s + Math.max(0, t-x), 0));
      const storage = times.map(x => late * finished.reduce((s, t) => s + Math.max(0, x-t), 0));
      const total = times.map(x => waiting[x] + storage[x]);
      const change = times.map(x => {
        const ready = finished.filter(t => t <= x).length;
        return late * ready - early * (finished.length - ready);
      });
      const first = change.findIndex(n => n >= 0);
      const best = total[first];
      const ties = times.filter(x => total[x] === best);
      const ready = finished.filter(t => t <= choice).length;
      const direction = change[choice] < 0 ? "少付 " + -change[choice] + " 元。" :
        change[choice] ? "多付 " + change[choice] + " 元。" : "不变。";
      return {
        heads: times.map(x => x + "分"),
        rows: [
          ["货等车", storage.map(String)],
          ["车等货", waiting.map(String)],
          ["合计", total.map(n => n === best ? [String(n), "cool"] : String(n))],
          ["后移", change.map(n => n === 0 ? ["持平", "mark"] :
            n < 0 ? [String(n), "cool"] : ["+" + n, "warn"])],
          ["比较", times.map(x => x === choice ? [total[x] === best ? "试约优" : "试约", "mark"] :
            total[x] === best ? ["最低", "cool"] : ["·", "dim"])],
        ],
        result: "最低 " + best + " 元。最优预约时刻为第 " + ties.join("、") + " 分钟。当前试约共 " +
          total[choice] + " 元。",
        why: "到第 " + choice + " 分钟，有 " + ready + " 天已完工、" + (5-ready) +
          " 天还未完工。再晚一分钟，多付 " + ready * late + " 元，省下 " + (5-ready) * early +
          " 元，合计" + direction,
        data: {waiting, storage, total, change, first, best, ties},
      };
    },
  },

  H09: {
    title: "能按小数升交货时多赚多少",
    context: "每升 X 用甲 2 份、乙 1 份，每升 Y 用甲 1 份、乙 2 份。Y 每升赚 4 元。每格是一张整升排产单，数字是净收入，甲或乙表示缺哪种料，双缺表示两种都缺。「优」是选定的计划，「同」是同分计划。并列时先少做 X，再少做 Y。",
    task: "保持乙 8 份、X 每升赚 5 元，把甲从 7 份加到 8 份。若产品必须整升交货，增加的利润是否与允许小数升时一样？",
    fields: [["甲库存", 5, 9, 7, 8], ["乙库存", 5, 9, 8, 8], ["X 每升净收入", 3, 8, 5, 5]],
    run(a, b, price) {
      const axis = [0, 1, 2, 3, 4];
      const income = (x, y) => price*x + 4*y;
      const feasible = (x, y) => 2*x + y <= a && x + 2*y <= b;
      let best = 0, bx = 0, by = 0;
      for (const x of axis) {
        for (const y of axis) {
          if (feasible(x, y) && income(x, y) > best) {
            best = income(x, y);
            bx = x;
            by = y;
          }
        }
      }
      const rows = axis.slice().reverse().map(y => ["Y=" + y, axis.map(x => {
        const shortA = 2*x + y > a;
        const shortB = x + 2*y > b;
        if (shortA || shortB) return [shortA && shortB ? "双缺" : shortA ? "甲" : "乙", "dim"];
        const amount = income(x, y);
        if (x === bx && y === by) return [amount + "优", "mark"];
        if (amount === best) return [amount + "同", "cool"];
        return String(amount);
      })]);
      // 产量按六分之一升计，三个非零候选都能用整数表示。
      const candidates = [[3*a, 0], [0, 3*b], [4*a - 2*b, 4*b - 2*a]];
      const [cx, cy] = candidates.sort(([x, y], [p, q]) => income(p, q) - income(x, y))[0];
      const sixths = income(cx, cy);
      const show = n => {
        const factor = [6, 3, 2, 1].find(k => n % k === 0);
        return factor === 6 ? String(n/6) : n/factor + "/" + 6/factor;
      };
      return {
        heads: axis.map(x => "X=" + x),
        rows,
        result: "整升方案选 X " + bx + " 升、Y " + by + " 升，赚 " + best +
          " 元。允许小数升时最多赚 " + show(sixths) + " 元。",
        why: "整升方案余甲 " + (a-2*bx-by) + " 份、乙 " + (b-bx-2*by) +
          " 份。若可以拆分，一份最优解是 X " + show(cx) + " 升、Y " + show(cy) +
          " 升，收入差 " + show(sixths - 6*best) + " 元。",
        data: {bx, by, best, cx, cy, sixths},
      };
    },
  },

  I01: {
    title: "同一段源码的三把位置尺",
    context: "源码是 总=\"🚲\"+价，所有编号从 0 起。下标 3 的内容可选 0 为 A、1 为 仓、2 为 🚲。每个字符对应它前面的边界，最后是行尾。选择一个字符，查看起点和终点。",
    task: "选中下标 6 的「价」，把引号里的 🚲 换成 A。UTF-8 字节、Python 码点、UTF-16 码元三种起点各往左移动多少？",
    fields: [
      ["引号内选项", 0, 2, 2, 0],
      ["选中字符下标", 0, 6, 6, 6],
    ],
    run(choice, index) {
      const chars = ["总", "=", '"', ["A", "仓", "🚲"][choice], '"', "+", "价"];
      const encoder = new TextEncoder();
      const bytes = [0], units = [0], points = [0];
      for (const ch of chars) {
        bytes.push(bytes[bytes.length - 1] + encoder.encode(ch).length);
        units.push(units[units.length - 1] + ch.length);
        points.push(points.length);
      }
      const show = values => values.map((n, i) => i === index ? [String(n), "mark"] :
        i === index + 1 ? [String(n), "cool"] : String(n));
      const interval = values => "[" + values[index] + ", " + values[index + 1] + ")";
      return {
        heads: chars.concat("行尾"),
        rows: [
          ["边界", points.map(i => i === index ? ["起点", "mark"] : i === index + 1 ? ["终点", "cool"] : ["·", "dim"])],
          ["码点", show(points)],
          ["UTF-8 字节", show(bytes)],
          ["UTF-16 码元", show(units)],
        ],
        result: "选中「" + chars[index] + "」，码点范围 " + interval(points) + "，字节范围 " + interval(bytes) + "，码元范围 " + interval(units) + "。",
        why: "起点前有 " + index + " 个码点，占 " + bytes[index] + " 字节和 " + units[index] +
          " 个 UTF-16 码元。选中字符自身占 " + (bytes[index + 1] - bytes[index]) + " 字节和 " +
          (units[index + 1] - units[index]) + " 个码元。",
        data: {bytes, units, points, selected: chars[index]},
      };
    },
  },

  I06: {
    title: "同一个测试结果能证明括号多余吗",
    context: "编辑器要把 9 − (甲 运算符 乙) 里的括号去掉。加减同级，默认从左往右分组，乘法优先。验收时既核对整数答案，又核对先组合哪两项。甲、乙各占一个位置，即使数字相同也要区分。",
    task: "先用 9 − (7 − 0) 比较两份公式，再把乙改成 2。为什么原先的测试看不出错误？把括号里的运算换成乘法，看看何时可以放心去掉括号。",
    fields: [
      ["甲", 1, 8, 7, 7],
      ["乙", 0, 9, 0, 2],
      ["括号内运算（1 加、2 减、3 乘）", 1, 3, 2, 2],
    ],
    run(a, b, kind) {
      const sign = ["", "+", "−", "×"][kind];
      const calc = (x, y) => kind === 1 ? x + y : kind === 2 ? x - y : x * y;
      const inner = calc(a, b);
      const kept = 9 - inner;
      const sameTree = kind === 3;
      const next = sameTree ? inner : 9 - a;
      const bare = sameTree ? 9 - next : calc(next, b);
      const sameValue = bare === kept;
      const firstStep = a + sign + b;
      const lastStep = "9−" + (inner < 0 ? "负" + Math.abs(inner) : inner);
      const expression = "9 − (" + a + " " + sign + " " + b + ")";
      return {
        heads: ["保留括号", "去掉括号"],
        rows: [
          ["先组合", [["甲与乙", "mark"], [sameTree ? "甲与乙" : "9与甲", sameTree ? "mark" : "warn"]]],
          ["先计算", [firstStep, sameTree ? firstStep : "9−" + a]],
          ["中间值", [String(inner), String(next)]],
          ["再计算", [lastStep, sameTree ? lastStep : next + sign + b]],
          ["结果", [[String(kept), "cool"], [String(bare), sameValue ? "cool" : "warn"]]],
        ],
        result: expression + " 得 " + kept + "，删除括号后得 " + bare + "。运算树" + (sameTree ? "相同。" : "已经改变。"),
        why: sameTree ? "乘法比外层的减法优先。甲与乙仍先相乘，可以省略这一对括号。" :
          "同级运算默认先做 9 − " + a + "，原式却要先做 " + firstStep + "。" +
          (sameValue ? "乙恰好为零，数值上的差别消失了，运算树仍须保留。" :
            "最终结果相差 " + Math.abs(kept - bare) + "，需要保留括号。"),
        data: {inner, next, kept, bare, sameTree, sameValue},
      };
    },
  },

  I08: {
    title: "转动一组寄存器，跟住旧 A 的去向",
    context: "取 A、B、C、D 中前几格，同时让每格得到下一格的旧值，末格得到旧 A。机器按字母顺序逐条写，可先把旧 A 暂存到 T。每格显示数字与来源，例如 2·B 表示来自最初 B 的 2。B、C、D 的初值分别是 2、3、4。",
    task: "先看三格直接轮换时旧 A 在哪一步丢掉，再打开暂存。把 A 的初值改成 2，关闭暂存，为什么最终数字仍然全对？",
    fields: [
      ["参与轮换的格数", 2, 4, 3, 3],
      ["暂存旧 A（0 关，1 开）", 0, 1, 0, 1],
      ["A 的初值", 1, 5, 1, 1],
    ],
    run(n, save, first) {
      const names = Array.from("ABCD".slice(0, n));
      const original = Object.fromEntries(names.map((key, i) => [key, i ? i + 1 : first]));
      const cells = Object.fromEntries(names.map(key => [key, key]));
      const target = [...names.slice(1), "A"];
      const shots = [{label: "初始", cells: {...cells}}];
      function move(dest, src) {
        cells[dest] = cells[src];
        shots.push({label: dest + "←" + src, dest, cells: {...cells}});
      }
      if (save) move("T", "A");
      for (let i = 0; i < n - 1; i++) move(names[i], names[i + 1]);
      const last = names[n - 1];
      move(last, save ? "T" : "A");
      const label = src => original[src] + "·" + src;
      const rows = [...names, "T"].map((key, i) => {
        const trace = shots.map((s, t) => {
          const src = s.cells[key];
          if (!src) return ["空", "dim"];
          if (t === shots.length - 1 && key === last && src !== "A") return [label(src), "warn"];
          return [label(src), s.dest === key ? "mark" : "dim"];
        });
        trace.push(key === "T" ? ["不限", "dim"] : [label(target[i]), "cool"]);
        return [key, trace];
      });
      const got = names.map(key => cells[key]);
      const match = original[cells[last]] === first;
      return {
        heads: [...shots.map(s => s.label), "目标"],
        rows,
        result: "共执行 " + (shots.length - 1) + " 条复制。末格 " + last + " 得到 " + label(cells[last]) +
          "，应取 " + label("A") + "。",
        why: save ? "执行 A←B 前先留一份旧 A。末格从 T 读取，轮换中每个来源都保住了。" :
          "执行 A←B 时，旧 A 就已被覆盖。末格再读 A，只能得到旧 B。" +
          (match ? "两格初值碰巧相同，数字对了，来源却错了。" : "此时 B 的旧值出现两次，A 的旧值一次也没有。"),
        data: {shots, got, target, match},
      };
    },
  },

  J03: {
    title: "回访代号刚过期，副本还能用吗",
    context: "演练用的维修单在第 0 小时关闭。回访代号从结单开始计时，到期整点起禁止使用。主表已有一份，另有一份延迟到达的副本，仍用原截止时刻，过期到达就拒收。两处每隔几小时一起清理已过期的代号，第一轮在满一个间隔时执行。每格显示该整点接收和清理后的状态。时长仅供演算。",
    task: "保留 4 小时，每隔 3 小时清理。把副本到达时刻从第 3 小时推到第 4 小时。主表还有值时，副本会被接收吗？改成每 2 小时清理又怎样？",
    fields: [["用途持续（小时）", 2, 5, 4, 4], ["副本到达（小时）", 1, 6, 3, 4], ["清理间隔（小时）", 1, 3, 3, 3]],
    run(expiry, arrival, interval) {
      const hours = Array.from({length: 8}, (_, i) => i);
      const sweep = hours.map(t => t > 0 && t % interval === 0);
      const removed = hours.find(t => sweep[t] && t >= expiry);
      const accepted = arrival < expiry;
      const main = [], copy = [], counts = [];
      for (const t of hours) {
        const state = t < expiry ? ["可用", "cool"] : t < removed ? ["已停用", "warn"] : ["已清", "dim"];
        main.push(state);
        if (t < arrival) copy.push(["未到", "dim"]);
        else if (!accepted) copy.push(["拒收", "mark"]);
        else copy.push(state);
        const stored = t >= removed ? 0 : 1 + Number(accepted && arrival <= t);
        counts.push(stored);
      }
      const delay = removed - expiry;
      return {
        heads: hours.map(t => t + "小时"),
        rows: [
          ["清理任务", sweep.map(run => run ? ["执行", "mark"] : ["无", "dim"])],
          ["主表", main],
          ["副本", copy],
          ["仍存份数", counts.map((n, t) => n && t >= expiry ? [String(n), "warn"] : String(n))],
        ],
        result: "第 " + expiry + " 小时停用，第 " + removed + " 小时清掉。" + (accepted ? "副本能用 " + (expiry - arrival) + " 小时。" : "副本到达时用途已结束，拒绝接收。"),
        why: (delay ? "过期后仍存放 " + delay + " 小时，这段时间内不可读取。" : "到期时正好运行清理，不存在停用后的留存间隔。") + "复制不延长回访期限，缩短清理间隔也不会提前终止用途。",
        data: {expiry, accepted, removed, delay, counts, main, copy},
      };
    },
  },

  J04: {
    title: "旧任务能否跨过一次撤权",
    context: "第 0 分钟，授权 41 下的交班报告入队。撤权后空两分钟，同一人重新获得同一用途的授权 42。每格表示一个整分钟，先处理授权变化，再检查任务。开始和交付都要检查，计算中途不检查。比较只问当前有无资格和要求授权号仍是 41 两种策略。",
    task: "固定第 2 分钟开算、用时 3 分钟。把撤权时刻从第 3 分钟移到第 4 分钟，观察交付时两种策略为何改变或保持决定。",
    fields: [["撤权时刻（分）", 1, 5, 3, 4], ["开算时刻（分）", 1, 4, 2, 2], ["计算用时（分）", 1, 3, 3, 3]],
    run(revoke, start, cost) {
      const renew = revoke + 2, release = start + cost;
      const ticks = Array.from({length: 8}, (_, t) => t);
      const grants = ticks.map(t => t < revoke ? 41 : t < renew ? null : 42);
      function trace(bind) {
        const valid = t => bind ? grants[t] === 41 : grants[t] !== null;
        const begin = valid(start), sent = begin && valid(release);
        const decision = !begin ? "开算前停止" : sent ? "交付" : "放弃结果";
        const cells = ticks.map(t => {
          if (t === 0) return ["入队", "mark"];
          if (t < start) return ["等待", "dim"];
          if (t === start) return begin ? ["开算", "cool"] : ["停止", "warn"];
          if (!begin || t > release) return ["完结", "dim"];
          if (t < release) return ["计算", "cool"];
          if (!sent) return ["放弃", "warn"];
          return grants[t] === 41 ? ["交付", "cool"] : ["误交", "warn"];
        });
        return {decision, cells};
      }
      const loose = trace(false), tied = trace(true);
      const state = t => grants[t] === null ? "无授权" : "授权 " + grants[t];
      return {
        heads: ticks.map(t => t + "分"),
        rows: [
          ["当前授权", grants.map(g => g === null ? ["无", "warn"] : g === 41 ? ["41", "cool"] : ["42", "mark"])],
          ["只查资格", loose.cells],
          ["绑定 41", tied.cells],
        ],
        result: "只查资格会" + loose.decision + "，绑定授权号会" + tied.decision + "。",
        why: "开算检查时为" + state(start) + "，原计划交付时为" + state(release) + "。" +
          (loose.decision !== tied.decision ? "42 是另一段授权，不能接手 41 下的旧任务。" :
            tied.decision === "交付" ? "开算和交付都在撤权之前。" : "任务在遇到无授权的检查点时停止。"),
        data: {grants, release, loose: loose.decision, tied: tied.decision},
      };
    },
  },

  J07: {
    title: "把旧版交接单放到轮换时间线上",
    context: "A 在第 60 分钟停止制单，已制单的允许延迟 6 分钟。第 66 分钟开始整体停止受理 A。这里让同一张 A 单在不同时刻到达。",
    task: "把制单时刻往前移 1 分钟。整体窗口没变，为什么这张单却会早 1 分钟过期？",
    fields: [["制单时刻（分钟）", 55, 59, 59, 58]],
    run(issued) {
      const ticks = [60, 61, 62, 63, 64, 65, 66];
      const ages = ticks.map(t => t - issued);
      const valid = ticks.map(t => t < 66 && t - issued <= 6);
      return {
        heads: ticks.map(String),
        rows: [
          ["新制", ticks.map(() => ["B", "cool"])],
          ["收旧", ticks.map(t => t < 66 ? ["开", "mark"] : ["关", "dim"])],
          ["单龄", ages.map(age => [String(age), age > 6 ? "warn" : "mark"])],
          ["此单", valid.map(ok => ok ? ["可验", "mark"] : ["到期", "dim"])],
        ],
        result: "A 版整体允许核验到第 65 分钟。这一单最晚可以在第 " + (issued + 6) + " 分钟送达。",
        why: "只有制单时刻恰好为 59 的旧单可以等到 65。时间条件合格后，仍须完成这张单本身的核验。",
        data: {ages, valid},
      };
    },
  },

  K04: {
    title: "停写前还有多少条记录没追上",
    context: "基线已复制，积压 12 条。每秒先接收新增，再应用当秒能处理的记录。在线秒数用完便停止新增，继续追赶。图中只列开始和前 6 秒，不计核对和切换所需时间。",
    task: "保持每秒新增 4 条，把每秒应用上限从 3 提到 6。多等一秒再停写，两种速度下的积压各往哪个方向变？",
    fields: [["每秒新增", 0, 6, 4, 4], ["每秒应用上限", 1, 8, 3, 6], ["在线秒数", 0, 6, 4, 4]],
    run(inflow, rate, online) {
      const heads = ["起点", "1 秒", "2 秒", "3 秒", "4 秒", "5 秒", "6 秒"];
      const pending = [12], incoming = [0], applied = [0];
      for (let i = 1; i <= 6; i++) {
        incoming.push(i <= online ? inflow : 0);
        const total = pending[i - 1] + incoming[i];
        applied.push(Math.min(total, rate));
        pending.push(total - applied[i]);
      }
      const left = pending[online], pause = Math.ceil(left / rate);
      const phase = heads.map((_, i) => {
        if (i === 0) return ["基线", "dim"];
        if (i <= online) return ["在线", "cool"];
        return i <= online + pause ? ["停写", "mark"] : ["已追平", "dim"];
      });
      const trend = inflow > rate ? "增加 " + (inflow - rate) + " 条" :
        inflow === rate ? "不变" : "最多减少 " + (rate - inflow) + " 条";
      return {
        heads,
        rows: [
          ["阶段", phase],
          ["新增", incoming.map((n, i) => i ? [String(n), n ? "cool" : "dim"] : "—")],
          ["应用", applied.map((n, i) => i ? [String(n), n ? "mark" : "dim"] : "—")],
          ["积压", pending.map((n, i) => [String(n), n === 0 ? "cool" :
            i && n > pending[i - 1] ? "warn" : "mark"])],
        ],
        result: "在线 " + online + " 秒后积压 " + left + " 条。停写后还需 " + pause + " 个整秒追平。",
        why: "在线时积压每秒" + trend + "。停写后只处理剩余记录，每秒最多 " + rate +
          " 条。" + (online + pause > 6 ? "图中未画出全部追赶时间。" : "追平后仍需核对内容和写入权限。"),
        data: {pending, incoming, applied, left, pause},
      };
    },
  },

  K07: {
    title: "读到第几台才看见新版",
    context: "A 至 E 原来都存第 41 版。按字母顺序写满指定台数就停止，其余仍旧。写完后才有机器离线。读取按 E 至 A 的顺序等在线机器回复，凑齐指定台数就取最大版本，不再写入。",
    task: "三台写好后，先读两台，再读三台，哪次一定遇到新版本？改回读两台，分别让 AB 和 DE 离线。同样剩三台，为什么读到的版本不同？",
    fields: [["写好几台", 1, 5, 3, 3], ["读取几台", 1, 5, 2, 3], ["离线（0 无、1 AB、2 DE）", 0, 2, 0, 0]],
    run(w, r, failure) {
      const heads = [..."ABCDE"];
      const down = ["", "AB", "DE"][failure];
      const online = heads.filter(id => !down.includes(id));
      const versions = heads.map((_, i) => i < w ? 42 : 41);
      const responders = online.slice().reverse().slice(0, r);
      const fresh = responders.filter(id => versions[heads.indexOf(id)] === 42);
      const complete = responders.length === r;
      const returned = complete ? (fresh.length ? 42 : 41) : null;
      const witness = heads.map((id, i) => {
        if (down.includes(id)) return ["离线", "dim"];
        if (!responders.includes(id)) return ["未取", "dim"];
        return versions[i] === 42 ? ["相交", "cool"] : ["仍旧", "warn"];
      });
      const onlineOld = online.filter(id => versions[heads.indexOf(id)] === 41).length;
      return {
        heads,
        rows: [
          ["落盘版本", versions.map(v => [String(v), v === 42 ? "mark" : "dim"])],
          ["读时状态", heads.map(id => down.includes(id) ? ["离线", "warn"] : ["在线", "cool"])],
          ["回复次序", heads.map(id => responders.includes(id) ?
            ["第" + (responders.indexOf(id) + 1) + "台", "mark"] : ["—", "dim"])],
          ["读写交集", witness],
        ],
        result: complete ? responders.join("、") + " 回复，读写交集有 " + fresh.length +
          " 台，返回第 " + returned + " 版。" :
          "需要 " + r + " 台，只能收到 " + responders.length + " 份不同回复，本次不能返回版本。",
        why: "在线旧副本有 " + onlineOld + " 台。逆序读取时，旧副本总比新副本先回复。" +
          (!complete ? "未凑齐规定台数，不能把部分回复当成完整结果。" :
           !fresh.length ? "这次可以完全绕开写好的副本。" :
           "任取 " + r + " 台在线机器，至少有 " + fresh.length + " 台存着新版。"),
        data: {versions, responders, fresh, returned, onlineOld},
      };
    },
  },

  L03: {
    title: "合批以后应该读哪一列",
    context: "短句从 2、5、7、4 中依次取前几个词元，再补若干个填充 0。物理列号和真实位置都从 0 开始。三种读法分别取物理末列、有效长度减一、有效标记中最后一个 1。",
    task: "固定两个词元和两个填充，把填充从右侧移到左侧。哪种读法会从正确变成误读？再把填充数改为零。",
    fields: [["真实词元数", 2, 4, 2, 2], ["填充数", 0, 3, 2, 2], ["左填充（0 否，1 是）", 0, 1, 0, 1]],
    run(length, pad, left) {
      const tokens = [2, 5, 7, 4].slice(0, length);
      const padding = Array(pad).fill(0);
      const ids = left ? padding.concat(tokens) : tokens.concat(padding);
      const mask = ids.map(x => Number(x !== 0));
      let count = 0;
      const positions = mask.map(use => use ? count++ : -1);
      const end = ids.length - 1;
      const fromLength = count - 1;
      const correct = mask.lastIndexOf(1);
      const choice = j => ids.map((_, i) => {
        if (i !== j) return ["·", "dim"];
        return i === correct ? ["读对", "cool"] : ["误读", "warn"];
      });
      const why = !pad ? "没有填充，物理列号与句内位置相同，三种读法重合。" :
        left ? "左侧有 " + pad + " 个填充，真实序列整体右移。长度减一只得到句内位置 " +
          fromLength + "，还要加上左侧的填充数才能找到对应列。" :
          "右侧补了 " + pad + " 个零。物理末列 " + end + " 是填充，读取前应该回到最后一个有效位置。";
      return {
        heads: ids.map((_, i) => "列 " + i),
        rows: [
          ["词元编号", ids.map(x => x ? [String(x), "mark"] : ["0", "dim"])],
          ["有效标记", mask.map(String)],
          ["句内位置", positions.map(p => p < 0 ? ["—", "dim"] : String(p))],
          ["物理末列", choice(end)],
          ["长度减一", choice(fromLength)],
          ["最后有效列", choice(correct)],
        ],
        result: "应从第 " + correct + " 列读取词元 " + ids[correct] +
          " 对应的输出。它在原句中的位置是 " + positions[correct] + "。",
        why,
        data: {ids, mask, positions, end, fromLength, correct},
      };
    },
  },

  L06: {
    title: "把词表收到的两路梯度叠起来",
    context: "词表只有雨和停，输入共四个词元。查表取平均得到 h，分别乘两个表值后做 softmax，目标是停，损失是负自然对数。正梯度要调低参数，负梯度要调高。只在展示时舍入。",
    task: "保持雨为 1、停为 −1，把四次读入中的雨从两次改成三次。哪一格的两路贡献恰好抵消？再改成四次，没被读取的词还会变吗？",
    fields: [["雨的表值", -2, 2, 1, 1], ["停的表值", -2, 2, -1, -1], ["读入雨的次数", 0, 4, 2, 3]],
    run(rain, stop, n) {
      const count = [n, 4 - n];
      const h = (n * rain + (4 - n) * stop) / 4;
      const p = 1 / (1 + Math.exp(h * (stop - rain)));
      const direct = [p * h, -p * h];
      const dh = p * (rain - stop);
      const read = count.map(x => x * dh / 4);
      const total = direct.map((x, i) => x + read[i]);
      const clean = x => Math.abs(x) < 1e-10 ? 0 : x;
      const fmt = x => String(Number(clean(x).toFixed(2)));
      const paint = a => a.map(x => [fmt(x), !clean(x) ? "dim" : x > 0 ? "mark" : "cool"]);
      const moves = total.map(x => !clean(x) ? ["不变", "dim"] :
        x > 0 ? ["调低", "mark"] : ["调高", "cool"]);
      const cancelled = total.findIndex((x, i) => !clean(x) && clean(direct[i]));
      const note = cancelled !== -1 ? "「" + ["雨", "停"][cancelled] + "」的两路贡献相反且等大。" :
        !h ? "h 为零使输出路径失去贡献，查表路径还要看两格的差。" :
        rain === stop ? "两格相同，传回 h 的信号恰好抵消。" :
        "查表梯度按实际读取次数分摊，输出梯度则覆盖整个词表。";
      return {
        heads: ["雨", "停"],
        rows: [
          ["表值", [String(rain), String(stop)]],
          ["读取次数", count.map(String)],
          ["原始分数", [fmt(h * rain), fmt(h * stop)]],
          ["输出梯度", paint(direct)],
          ["查表梯度", paint(read)],
          ["总梯度", paint(total)],
          ["更新方向", moves],
        ],
        result: "h = " + fmt(h) + "，预测停的概率为 " + fmt(100 * (1 - p)) + "%。" + note,
        why: "把预测雨的概率乘两格之差，传回 h 的梯度约为 " + fmt(dh) +
          "。每次读取分得四分之一，再按各词的读取次数累加。两路相加后才决定更新方向。",
        data: {count, h, p, direct, read, total},
      };
    },
  },

  L07: {
    title: "平移位置时哪一对箭头变了",
    context: "初始键在位置 0，查询在后方若干格。快组的查询朝右、键朝上，慢组都朝右。各箭头长度为 1，每格分别逆时针转 90° 和 45°。格内先画查询再画键，总分为两组点积之和。",
    task: "原先相隔一格，先让查询和键都往后挪四格，再模拟漏挪键。只查快组能发现问题吗？改成相隔两格，哪种错误会碰巧躲过总分检查？",
    fields: [["原先相隔几格", 0, 7, 1, 2], ["向后平移几格", 0, 8, 4, 4]],
    run(distance, shift) {
      const arrows = ["→", "↗", "↑", "↖", "←", "↙", "↓", "↘"];
      function turn(i, j, speed, keyStart) {
        const q = i * speed % 8;
        const k = (j * speed + keyStart) % 8;
        const score = Math.cos((q - k) * Math.PI / 4);
        return {pair: arrows[q] + "·" + arrows[k], score};
      }
      const states = [[distance, 0], [distance + shift, shift], [distance + shift, 0]]
        .map(([i, j]) => {
          const fast = turn(i, j, 2, 2);
          const slow = turn(i, j, 1, 0);
          return {i, j, fast, slow, sum: fast.score + slow.score};
        });
      const changed = (a, b) => Math.abs(a - b) > 1e-9;
      const fmt = x => String(Number(x.toFixed(2)));
      const scores = f => states.map((s, n) => [fmt(f(s)),
        !n ? "mark" : changed(f(s), f(states[0])) ? "warn" : "cool"]);
      const [start, moved, stale] = states;
      const diff = changed(stale.sum, start.sum);
      const why = !shift ? "平移量为零，三次使用的绝对位置相同。" :
        "同步时相对距离仍为 " + distance + " 格，漏挪键时变为 " + stale.i + " 格。" +
        (diff ? "观察哪组的夹角余弦变了，就能找到分数变化的来源。" :
          "这次总分碰巧相同。角度有周期，余弦也不区分正负转角，需要换一组位置再核对。");
      return {
        heads: ["原始", "同步挪", "只挪查询"],
        rows: [
          ["查询位置", states.map(s => String(s.i))],
          ["键位置", states.map(s => String(s.j))],
          ["快组方向", states.map(s => s.fast.pair)],
          ["快组点积", scores(s => s.fast.score)],
          ["慢组方向", states.map(s => s.slow.pair)],
          ["慢组点积", scores(s => s.slow.score)],
          ["总分", scores(s => s.sum)],
        ],
        result: "同步平移后总分仍为 " + fmt(moved.sum) + "，只挪查询时为 " + fmt(stale.sum) + "。",
        why,
        data: states,
      };
    },
  },

  L08: {
    title: "十张草稿签里要改写哪几张",
    context: "目标与草稿各有十张等可能的签，分别代表雨、雪、雾的概率。草稿固定有一张雾，两套签中雪都占剩余份额。每个词尽量直接保留，其余按目标缺口分配。重抽指改写时改用原目标分布。",
    task: "目标设为五张雨、两张雾，先看七张草稿雪里能留下几张。再让目标与草稿完全相同，此时还需要按缺口抽签吗？",
    fields: [["目标雨签数", 0, 6, 5, 2], ["目标雾签数", 0, 4, 2, 1], ["草稿雨签数", 0, 9, 2, 2]],
    run(rain, fog, guess) {
      const words = ["雨", "雪", "雾"];
      const target = [rain, 10 - rain - fog, fog];
      const draft = [guess, 9 - guess, 1];
      const direct = draft.map((n, i) => Math.min(n, target[i]));
      const gap = target.map((n, i) => n - direct[i]);
      const reject = 10 - direct.reduce((s, n) => s + n, 0);
      const accept = draft.map((n, i) => !n ? ["无签", "dim"] :
        [direct[i] + "/" + n, direct[i] < n ? "mark" : "cool"]);
      const repair = gap.map(n => !reject ? ["免抽", "dim"] :
        [n + "/" + reject, n ? "cool" : "dim"]);
      const finalPct = direct.map((n, i) => (n + gap[i]) * 10);
      const wrongPct = direct.map((n, i) => 10*n + reject*target[i]);
      const excess = wrongPct.findIndex((n, i) => n > finalPct[i]);
      const note = !reject ? "所有词的份额都合适，改写分支不会发生。" :
        excess < 0 ? "本次两种改写方法恰好一致，直接保留的份额没有改变剩余目标的比例。" :
        "直接重抽会让「" + words[excess] + "」多出 " + (wrongPct[excess] - finalPct[excess]) +
        " 个百分点。重抽给它分到的份额超过了剩余缺口。";
      return {
        heads: words,
        rows: [
          ["目标签数", target.map(String)],
          ["草稿签数", draft.map(String)],
          ["直接保留", direct.map(n => [String(n), n ? "cool" : "dim"])],
          ["抽中后接受", accept],
          ["待补签数", gap.map(n => [String(n), n ? "mark" : "dim"])],
          ["改写时选中", repair],
          ["按缺口补", finalPct.map(n => [n + "%", "cool"])],
          ["直接重抽", wrongPct.map((n, i) => [n + "%", n === finalPct[i] ? "dim" : "warn"])],
        ],
        result: "直接保留 " + (10 - reject) + " 张，要改写 " + reject + " 张。" + note,
        why: reject ? "改写时只在缺少的 " + reject + " 张中抽。最终概率由直接保留与改写补足两部分相加。" :
          "缺口总数为零，此时若还用缺口的比例来分配，就会除以零。",
        data: {target, draft, direct, gap, reject, finalPct, wrongPct},
      };
    },
  },

  N03: {
    title: "逐条读入等待时长，看峰值交接",
    context: "读数从下标 0 开始，单位为毫秒。每次只看最近 k 条，读满 k 条才报告峰值，并列时保留最新的位置。「历次峰」列出每次读完后当时的结果，9@0 表示下标 0 的 9 毫秒。",
    task: "窗口宽度设为 3，已读条数从 6 增至 7。原来的 8 还在窗口内，为什么峰值位置已经换了？",
    fields: [["窗口宽度 k", 1, 5, 3, 3], ["已读条数", 1, 8, 6, 7]],
    run(k, count) {
      const values = [9, 4, 4, 3, 8, 2, 8, 1];
      const queue = [];
      const peaks = [];
      let expired, removed;
      for (let i = 0; i < count; i++) {
        expired = [];
        removed = [];
        while (queue.length && queue[0] <= i - k) expired.push(queue.shift());
        while (queue.length && values[queue.at(-1)] <= values[i]) removed.push(queue.pop());
        queue.push(i);
        peaks.push(i + 1 >= k ? queue[0] : null);
      }
      const left = Math.max(count - k, 0);
      const top = peaks.at(-1);
      const peak = top === null ? "还差 " + (k - count) + " 条才满窗。" :
        "当前峰值 " + values[top] + " 毫秒，出现在下标 " + top + "。";
      const event = (expired.length ? "下标 " + expired.join("、") + " 刚过期。" : "") +
        (removed.length ? "下标 " + removed.join("、") + " 被新值淘汰，它们不大于新值且到得更早。" :
          "新值没有从队尾淘汰其他候选。");
      return {
        heads: values.map((_, i) => String(i)),
        rows: [
          ["读数", values.map((v, i) => i < count ? String(v) : [String(v), "dim"])],
          ["范围", values.map((_, i) => i >= count ? ["未读", "dim"] :
            i < left ? ["窗外", "dim"] : ["窗内", "cool"])],
          ["候选", values.map((_, i) => i < left || i >= count ? ["—", "dim"] :
            i === queue[0] ? ["队首", "mark"] : queue.includes(i) ? ["保留", "cool"] : ["淘汰", "warn"])],
          ["历次峰", values.map((_, i) => i >= count ? ["—", "dim"] :
            peaks[i] === null ? ["未满", "dim"] : values[peaks[i]] + "@" + peaks[i])],
        ],
        result: peak + "候选下标从队首起依次为 " + queue.join("、") + "。",
        why: "刚读入下标 " + (count - 1) + " 的 " + values[count - 1] + " 毫秒。" + event,
        data: {queue, peaks, expired, removed},
      };
    },
  },

  N07: {
    title: "换掉代表后，原来的长链还在吗",
    context: "七条消息按接收顺序编号 0 到 6。回放可跳过消息，相邻采样秒数至少增加指定间隔。每种长度只保留末值最小的代表，末值相同保留原代表。格号代表长度，「前驱」记下当时接在谁后面，「回放」标出当前一条最长链。",
    task: "间隔保持 3 秒，把已读条数从 3 增至 5。长度一和二的代表都换了，长度三的消息还会指向原来的前驱吗？",
    fields: [["最低间隔（秒）", 1, 5, 3, 3], ["已读条数", 1, 7, 3, 5]],
    run(gap, count) {
      const times = [5, 8, 11, 2, 5, 14, 17];
      const owner = [], prev = [], actions = [];
      for (let i = 0; i < count; i++) {
        let p = 0;
        while (p < owner.length && times[owner[p]] + gap <= times[i]) p++;
        if (p < owner.length && times[owner[p]] <= times[i]) {
          actions.push("略过");
          prev.push(null);
          continue;
        }
        prev.push(p === 0 ? -1 : owner[p-1]);
        actions.push((p === owner.length ? "添格" : "改格") + (p+1));
        owner[p] = i;
      }
      const chain = [];
      for (let i = owner.at(-1); i >= 0; i = prev[i]) chain.unshift(i);
      const conflict = owner.findIndex((v, i) => i > 0 && owner[i-1] > v);
      const hint = conflict < 0 ? "当前代表恰好按接收顺序排列。换一个已读条数，观察能否继续直接使用它们。" :
        "若照抄代表，下标会从 " + owner[conflict-1] + " 倒退到 " + owner[conflict] +
        "。要沿每条消息保存的旧前驱回去找。";
      const cells = render => times.map((_, i) => i < count ? render(i) : ["未读", "dim"]);
      return {
        heads: times.map((_, i) => "下标" + i),
        rows: [
          ["采样秒", times.map((t, i) => i < count ? String(t) : [String(t), "dim"])],
          ["读入时", cells(i => actions[i])],
          ["前驱", cells(i => prev[i] === null ? "—" : prev[i] < 0 ? "起点" : String(prev[i]))],
          ["当前代表", cells(i => owner.includes(i) ? ["长" + (owner.indexOf(i)+1), "cool"] : ["—", "dim"])],
          ["回放", cells(i => chain.includes(i) ? ["第" + (chain.indexOf(i)+1) + "条", "mark"] : ["跳过", "dim"])],
        ],
        result: "最多保留 " + chain.length + " 条。按下标 " + chain.join("、") +
          " 回放，采样秒数为 " + chain.map(i => times[i]).join("、") + "。",
        why: "按长度递增取代表，下标依次为 " + owner.join("、") + "。" + hint,
        data: {chain, owner, prev, conflict},
      };
    },
  },

  O04: {
    title: "两台模拟车怎样同时换位",
    context: "直道 L、C、R，侧格 D 只与 C 相邻。甲从 L 去 R，乙反向。每步各走一格或等待，不得同格或相向交换。允许跟随时，能进入对方刚腾出的格子。每列表示一拍结束时的位置。",
    task: "先关闭跟随，找出是哪几拍多花了时间。再拆掉侧格，检查只靠轮流等待能否换位。",
    fields: [["允许跟随（0 否，1 是）", 0, 1, 1, 0], ["保留侧格（0 否，1 是）", 0, 1, 1, 1]],
    run(follow, bay) {
      const moves = {L: "CL", C: bay ? "CDLR" : "CLR", R: "CR", D: "CD"};
      const queue = [["LR"]];
      const seen = new Set(["LR"]);
      let solution = null;
      for (const path of queue) {
        const state = path.at(-1);
        if (state === "RL") {
          solution = path;
          break;
        }
        const [a, b] = state;
        for (const c of moves[a]) for (const d of moves[b]) {
          if (c === d || (a === d && b === c)) continue;
          if (!follow && (a === d || b === c)) continue;
          if (!seen.has(c + d)) {
            seen.add(c + d);
            queue.push(path.concat(c + d));
          }
        }
      }
      const path = solution || ["LR", "CR", "RC"];
      const heads = path.map((_, i) => !solution && i === 2 ? "试走" : "时刻 " + i);
      const rows = ["L", "C", "R", "D"].map(place => [place, path.map((s, i) => {
        if (!bay && place === "D") return ["撤去", "dim"];
        if (!s.includes(place)) return ["·", "dim"];
        const name = s[0] === place ? "甲" : "乙";
        return [name, !solution && i === 2 ? "warn" : name === "甲" ? "mark" : "cool"];
      })]);
      rows.push(["检查", path.map((s, i) => {
        if (i === 0) return "出发";
        const [a, b] = path[i-1];
        if (s === b+a) return ["交换", "warn"];
        if (s[0] === b || s[1] === a) return ["跟随", "cool"];
        return i === path.length-1 ? "到达" : "一方等";
      })]);
      return {
        heads, rows,
        result: solution ? "最短用时 " + (solution.length-1) + " 步。每列依次读甲和乙，可写成 " +
          solution.join(" → ") + "。" : "无解。最后一列是被拒绝的试走，甲乙在 C 与 R 之间相向交换。",
        why: !solution ? "直道上不许同格或对调，左右次序就无法改变。搜索只到过 LR、CR、LC 三个状态。" :
          follow ? "借助 D 让出 C。两次进入刚腾出的中心格都走不同的边，不会发生交换。" :
          "甲让进 D 和乙进入 C 必须拆成两步。乙离开 C 和甲回到 C 也要拆开，共增加两步。",
        data: {solution, states: Array.from(seen)},
      };
    },
  },

  O06: {
    title: "让终点误差沿着旧迹回传",
    context: "初值全零，先从 A 到 B，第二步走到 C 或回到 A，第三步抵达终点。第二步奖励为零，末步得 8 分。折扣 0.8，步长 0.5。旧迹每步乘 0.8λ，再给出发地加 1。显示保留三位小数以内，步次标出出发地。",
    task: "保持首步奖励为零，λ 为 0.5。让第三步改从 A 出发，为什么 A 的迹能大于 1？再把 λ 降到零，B 还能收到终点的奖励吗？",
    fields: [["第二步回到 A（0 否，1 是）", 0, 1, 0, 1], ["λ × 10", 0, 10, 5, 5], ["首步奖励", -2, 2, 0, 0]],
    run(repeat, tenths, first) {
      const path = [0, 1, repeat ? 0 : 2];
      const rewards = [first, 0, 8];
      const names = ["A", "B", "C"];
      const value = [0, 0, 0];
      const trace = [0, 0, 0];
      const decay = 0.8 * tenths / 10;
      const history = path.map((state, i) => {
        const future = i === 2 ? 0 : value[path[i + 1]];
        const error = rewards[i] + 0.8 * future - value[state];
        for (let j = 0; j < 3; j++) {
          trace[j] = decay * trace[j] + (j === state ? 1 : 0);
          value[j] += 0.5 * error * trace[j];
        }
        return {error, trace: trace.slice(), value: value.slice()};
      });
      const fmt = x => String(Number(x.toFixed(3)));
      const series = (key, j) => history.map((s, i) => {
        const n = s[key][j];
        return [fmt(n), n === 0 ? "dim" : n < 0 ? "warn" : path[i] === j ? "mark" : "cool"];
      });
      const last = history[2];
      const msg = repeat ? "末步又从 A 出发，旧迹衰减两次后还要加 1。" :
        "末步从 C 出发，A 的迹只剩首次访问后衰减两次的部分。";
      return {
        heads: path.map((s, i) => "第" + (i + 1) + "步·" + names[s]),
        rows: [
          ["奖励", rewards.map(String)],
          ["本步误差", history.map(s => fmt(s.error))],
          ...names.map((name, i) => [name + " 的迹", series("trace", i)]),
          ...names.map((name, i) => [name + " 的估值", series("value", i)]),
        ],
        result: "λ = " + tenths / 10 + "，每步旧迹乘 " + fmt(decay) +
          "。末步 A 的迹为 " + fmt(last.trace[0]) + "，最终估值约为 " + fmt(value[0]) + "。",
        why: msg + "末步误差约为 " + fmt(last.error) + "，A 在这一步的改变量约为 " +
          fmt(0.5 * last.error * last.trace[0]) + "。所有房间使用同一次误差。",
        data: history,
      };
    },
  },

  O07: {
    title: "把最慢的行程截到四分之一趟",
    context: "甲有八次等可能的行程，按耗时从慢到快标号，每趟拆成四份。乙每次固定 14 分钟。先要求所选尾部的平均不超过 20 分钟，再在合格路线中选全体平均较低的。用未舍入的数比较。",
    task: "保持最慢一趟为 41 分钟，把尾部从 8 份放宽到 16 份。甲第一次达标时需要从第几慢的行程里取几份？",
    fields: [["甲最慢一趟（分钟）", 20, 60, 41, 41], ["取最慢的几份（共 32 份）", 1, 32, 8, 16]],
    run(slowest, quota) {
      const times = [slowest, 12, 8, 8, 8, 8, 8, 8];
      const used = times.map((_, i) => Math.min(Math.max(quota - 4*i, 0), 4));
      const sum = times.reduce((a, b) => a + b, 0);
      const total = times.reduce((a, b, i) => a + used[i]*b, 0);
      const tail = total / quota;
      const mean = sum / 8;
      const pass = total <= 20*quota;
      const best = !pass || sum > 112 ? "乙" : sum === 112 ? "并列" : "甲";
      const edge = Math.ceil(quota/4) - 1;
      const fmt = n => String(Number(n.toFixed(2)));
      const color = n => !n ? "dim" : n === 4 ? "mark" : "cool";
      const reason = !pass ? "甲的尾部平均超过 20 分钟，先被淘汰。" :
        sum === 112 ? "甲乙都合格，全体平均恰好相同。" :
        "两条路线都合格，最后按全体平均比较，" + best + " 更快。";
      return {
        heads: times.map((_, i) => "第" + (i + 1) + "慢"),
        rows: [
          ["分钟", times.map(String)],
          ["取用份额", used.map(n => [n + "/4", color(n)])],
          ...[1, 2, 3, 4].map(k => ["第" + k + "份", used.map(n =>
            k <= n ? ["取", color(n)] : ["留", "dim"])]),
        ],
        result: "甲全体平均 " + fmt(mean) + " 分钟，最慢 " + quota + "/32 的平均约为 " +
          fmt(tail) + " 分钟。" + reason,
        why: "第 " + (edge + 1) + " 慢的行程取 " + used[edge] + " 份。" +
          "入选小份的原耗时合计 " + total + "，除以 " + quota +
          " 得尾部均值。相同耗时的行程可互换，不影响判断。",
        data: {times, used, tail, mean, pass, best, edge},
      };
    },
  },

  P03: {
    title: "读数过期后，均值还确定吗？",
    context: "半小时分成 6 段，每段 5 分钟。设备在第 1 段开始时报告 600 瓦，在可调的另一段开始时报告 0 瓦。每次读数覆盖指定段数，下一次上报会替代旧值。未覆盖时只知道功率在 0 至 600 瓦之间。",
    task: "让读数有效 3 段，把第二次上报从第 4 段推迟到第 6 段。哪些格子从确认停机变为未知？整段平均功率还唯一吗？",
    fields: [["零功率上报段号", 2, 6, 4, 6], ["读数有效段数", 1, 6, 3, 3]],
    run(second, lifetime) {
      const periods = [1, 2, 3, 4, 5, 6];
      const reports = periods.map(i => i === 1 ? 600 : i === second ? 0 : null);
      let last = null, expiry = 0, minutes = 0, wh = 0;
      const steps = periods.map((i, offset) => {
        if (reports[offset] !== null) {
          last = reports[offset];
          expiry = i + lifetime;
        }
        const power = i < expiry ? last : null;
        if (power !== null) {
          minutes += 5;
          wh += power * 5 / 60;
        }
        return {power, wh, minutes};
      });
      const unknown = 30 - minutes;
      const minWatts = wh * 2;
      const maxWatts = (wh + unknown * 600 / 60) * 2;
      return {
        heads: periods.map(i => "第" + i + "段"),
        rows: [
          ["上报瓦数", reports.map(p => p === null ? ["未报", "dim"] : [String(p), "mark"])],
          ["可用功率", steps.map(({power: w}) => w === null ? ["未知", "warn"] :
            [w + "瓦", w === 0 ? "cool" : "mark"])],
          ["覆盖分钟", steps.map(s => String(s.minutes))],
          ["已知瓦时", steps.map(s => String(s.wh))],
        ],
        result: "已确认 " + minutes + " 分钟，耗电 " + wh + " 瓦时。整段平均功率" +
          (unknown ? "在 " + minWatts + " 至 " + maxWatts + " 瓦之间。" : "为 " + minWatts + " 瓦。"),
        why: "确认 0 瓦的时段也计入覆盖。" + (unknown ?
          "另有 " + unknown + " 分钟未知，可能额外消耗 0 至 " + unknown * 10 + " 瓦时。半小时均值要把瓦时数乘 2。" :
          "全部时段都有读数覆盖，耗电量除以半小时就是平均功率。"),
        data: {steps, minutes, wh, minWatts, maxWatts},
      };
    },
  },

  P06: {
    title: "一毫秒会出现在几笔耗时里？",
    context: "整理任务依次起步、读入、准备、拆列、解码、求和、收尾。起步、准备、收尾各 1 毫秒，求和 2 毫秒。整理直接调用读入和解析，解析负责拆列与求和，中途调用解码。各阶段严格串行。自 2 表示本层执行 2 毫秒，等 2 表示等待子调用 2 毫秒。",
    task: "把解码缩短两毫秒。哪几个函数的累计耗时都会变短？比较累计之和的下降量与整个任务节约的时间。",
    fields: [["读入毫秒", 1, 6, 4, 4], ["拆列毫秒", 1, 6, 3, 3], ["解码毫秒", 0, 6, 5, 3]],
    run(read, split, decode) {
      const names = ["整理", "读入", "解析", "解码"];
      const spans = [1, read, 1, split, decode, 2, 1];
      const stacks = [[0], [0, 1], [0], [0, 2], [0, 2, 3], [0, 2], [0]];
      const own = names.map(() => 0);
      const total = names.map(() => 0);
      let elapsed = 0;
      const periods = spans.map(ms => {
        const start = elapsed;
        elapsed += ms;
        return start + "–" + elapsed;
      });
      const rows = [["时段", periods]];
      names.forEach((name, i) => {
        const cells = stacks.map((path, j) => {
          if (!path.includes(i)) return ["无", "dim"];
          const ms = spans[j];
          const direct = path[path.length - 1] === i;
          total[i] += ms;
          if (direct) own[i] += ms;
          return [direct ? "自" + ms : "等" + ms, direct ? "cool" : ms ? "mark" : "dim"];
        });
        rows.push([name, cells]);
      });
      const sum = total.reduce((a, b) => a + b, 0);
      return {
        heads: ["起步", "读入", "准备", "拆列", "解码", "求和", "收尾"],
        rows,
        result: "整个任务 " + elapsed + " 毫秒。各函数累计耗时合计 " + sum +
          " 毫秒，其中 " + (sum - elapsed) + " 毫秒重复计算。",
        why: "解析累计 " + total[2] + " 毫秒，自身 " + own[2] + " 毫秒。" +
          (decode ? "解码的 " + decode + " 毫秒被解码、解析和整理各记一次。" :
            "解码只占一个时刻，未消耗时间。") +
          "每一段只看自身，四项相加为 " + own.join(" + ") + " = " + elapsed + "。",
        data: {elapsed, periods, own, total, sum},
      };
    },
  },

  Q03: {
    title: "让五格队列绕回开头",
    context: "五个格子从 0 编号。队列最初装满 A、B、C、D、E，A 位于指定队首。先读走若干项，再从 F、G、H、I、J 中按顺序整批追加。余量不足时整批拒绝。首是读下标，尾是下一次尝试写入的下标。",
    task: "队首设为 3，先读三项。分别追加三项和四项，哪些格子会变？再把五项全读走、追加零项，对比空和满时的下标。",
    fields: [
      ["起始队首", 0, 4, 3, 3],
      ["先读走几项", 0, 5, 3, 3],
      ["整批追加几项", 0, 5, 3, 4],
    ],
    run(start, removed, amount) {
      const buf = Array(5).fill("");
      for (let i = 0; i < 5; i++) buf[(start + i) % 5] = "ABCDE"[i];
      const initial = buf.slice();
      let head = start;
      for (let i = 0; i < removed; i++) {
        buf[head] = "";
        head = (head + 1) % 5;
      }
      const afterRead = buf.slice();
      const accepted = amount <= removed;
      let used = 5 - removed;
      if (accepted) {
        for (let i = 0; i < amount; i++) {
          buf[(head + used) % 5] = "FGHIJ"[i];
          used++;
        }
      }
      const tail = (head + used) % 5;
      const order = Array.from({length: used}, (_, i) => buf[(head + i) % 5]).join("");
      const paint = cells => cells.map(ch => ch ? [ch, "ABCDE".includes(ch) ? "cool" : "mark"] : ["空", "dim"]);
      return {
        heads: ["0", "1", "2", "3", "4"],
        rows: [
          ["原来", paint(initial)],
          ["读走后", paint(afterRead)],
          ["追加后", paint(buf)],
          ["最终下标", buf.map((_, i) => i === head && i === tail ? ["首尾", "mark"] :
            i === head ? ["首", "cool"] : i === tail ? ["尾", "mark"] : ["·", "dim"])],
        ],
        result: (accepted ? "成功追加 " + amount + " 项。" : "余量不足，拒绝整批。") +
          "现有 " + used + " 项，按队首顺序读出为「" + (order || "空") + "」。",
        why: "读走后腾出 " + removed + " 格，申请追加 " + amount + " 项。" +
          (head === tail ? "最终首尾同在 " + head + "，由数量判断为" + (used ? "满。" : "空。") :
            "最终从 " + head + " 开始读，下次可以从 " + tail + " 开始写。"),
        data: {head, tail, used, order, accepted, buf, afterRead},
      };
    },
  },

  Q06: {
    title: "故障换了编号，迟来的确认还能恢复测量吗",
    context: "计件仪从等待开始，先收到一次速率，再依次收到故障 2、新故障、一次确认和速率 9。单位为件/分。故障时保留先前正常读数，拒绝新测量。确认码与当前故障码相同才回到等待，清掉旧测量。空格写作「无」。",
    task: "保持新故障码为 0，把确认码从 2 调到 0。最后收到的速率 9 何时能显示？再把初始速率调到 0，区分故障码零、旧读数零和没有数据。",
    fields: [
      ["初始速率", 0, 9, 0, 0],
      ["新故障码", 0, 3, 0, 0],
      ["确认码", 0, 3, 2, 0],
    ],
    run(rate, next, ack) {
      let kind = "等待", live = null, saved = null, code = null;
      const log = [];
      const events = [["速率", rate], ["故障", 2], ["故障", next], ["确认", ack], ["速率", 9]];
      for (const [event, value] of events) {
        let ok = true;
        if (event === "故障") {
          if (kind === "正常") saved = live;
          kind = "故障";
          code = value;
          live = null;
        } else if (event === "确认") {
          ok = kind === "故障" && value === code;
          if (ok) {
            kind = "等待";
            saved = code = null;
          }
        } else if (kind === "故障") {
          ok = false;
        } else {
          kind = "正常";
          live = value;
        }
        log.push({ok, kind, code, live, saved});
      }
      const show = value => value === null ? ["无", "dim"] : [String(value), "mark"];
      return {
        heads: events.map((_, i) => "第" + (i + 1) + "次"),
        rows: [
          ["收到", events.map(([event, value]) => event + value)],
          ["处理", log.map(s => s.ok ? ["接受", "cool"] : ["拒绝", "warn"])],
          ["状态", log.map(s => s.kind)],
          ["当前速率", log.map(s => show(s.live))],
          ["故障码", log.map(s => show(s.code))],
          ["故障前速率", log.map(s => show(s.saved))],
        ],
        result: code === null ? "第 4 次确认通过，回到等待。第 5 次才显示新速率 9 件/分。" :
          "仪表仍显示故障 " + code + "，故障前速率 " + saved + " 件/分。新测量被拒绝。",
        why: "当前故障码是 " + next + "，确认码是 " + ack + "。" +
          (next !== ack ? "两码不同，旧读数仍要保留。" : next === 2 ?
            "两次故障码相同，只凭代码无法识别这是哪一次的确认。" :
            "两码相同，确认时先清掉旧值，等下一次测量。"),
        data: {log},
      };
    },
  },

  Q07: {
    title: "换个方向复制字幕",
    context: "轨道 ABCDEF，位置 0 到 5。把连续的三帧复制到另一处，保留目标外的画面。目标与原来可以重叠。方向 0 从左到右，1 从右到左。",
    task: "先把位置 0 开头的三帧写到位置 1。第几步会读到被覆盖的 B 所在的位置？改成倒序，再把起点和目标交换。",
    fields: [["源起点", 0, 3, 0, 0], ["目标起点", 0, 3, 1, 1], ["复制方向", 0, 1, 0, 1]],
    run(start, target, reverse) {
      const original = [..."ABCDEF"];
      const current = original.slice();
      const expected = original.slice();
      expected.splice(target, 3, ...original.slice(start, start + 3));
      const rows = [["开始", original]];
      let first = null;
      for (let step = 1; step <= 3; step++) {
        const offset = reverse ? 3 - step : step - 1;
        const read = start + offset, write = target + offset;
        if (current[read] !== original[read] && !first) first = {step, read, value: current[read]};
        current[write] = current[read];
        rows.push([read + "→" + write, current.map((v, i) => i === write ?
          [v, v === expected[i] ? "mark" : "warn"] : i === read ? [v, "cool"] : v)]);
      }
      rows.push(["预期", expected]);
      const overlap = Math.max(0, 3 - Math.abs(target - start));
      const safe = first === null;
      return {
        heads: original.map((_, i) => String(i)), rows,
        result: (reverse ? "倒序" : "正序") + "写成 " + current.join("") + "，" + (safe ?
          "与预期一致。" : "第 " + first.step + " 步首次读到被改过的内容。"),
        why: !safe ? "位置 " + first.read + " 原来是 " + original[first.read] + "，现在却读到 " + first.value +
          "。第一次写入就盖住了稍后要读的帧。" : target === start ? "原地抄回，所有帧保持原样。" :
          overlap ? "有 " + overlap + " 格重叠。每次写入都避开了之后还要读取的源格。" :
          "两个范围没有重叠，换个方向试试，结果应当一样。",
        data: {safe, current, expected, first},
      };
    },
  },

  Q08: {
    title: "把散落的空位接起来",
    context: "八格录音区，A 占第 1 格，B 占第 4 格，C 占第 7 格，其他位置为空。删除选择为 0 表示都保留，1、2、3 分别表示删 A、B、C。新段 D 只能连续存放，总从左侧第一段足够长的空位开始。",
    task: "五格空位够存三格吗？删掉 B 之后，最大的连续空位多了几格？再把申请增加到六格。",
    fields: [["申请格数", 1, 8, 3, 3], ["删除选择", 0, 3, 0, 2]],
    run(size, remove) {
      const before = [..."A··B··C·"];
      const free = before.map(v => v === "·" || v === " ABC"[remove]);
      let consecutive = 0, longest = 0, total = 0, start = null;
      const lengths = free.map((empty, i) => {
        if (empty) total++;
        consecutive = empty ? consecutive + 1 : 0;
        if (consecutive === size && start === null) start = i - size + 1;
        longest = Math.max(longest, consecutive);
        return consecutive;
      });
      const after = before.map((v, i) => free[i] ? "·" : v);
      return {
        heads: before.map((_, i) => String(i + 1)),
        rows: [["原占用", before], ["删除后", after],
          ["连续空", lengths.map(n => [String(n), n === longest ? "cool" : "dim"])],
          ["申请后", after.map((v, i) => start !== null && i >= start && i < start + size ? ["D", "mark"] : v)]],
        result: "申请前共空 " + total + " 格，最长连续 " + longest + " 格。" +
          (start === null ? "本次放不下。" : "D 从第 " + (start + 1) + " 格开始。"),
        why: "「连续空」表示到当前格为止，向左能数出的连续空位数。" +
          (total < size ? "即使把空位全部接起来也不够。" : start === null ?
            "总数够，空位却被旧录音隔开了。" : "第一次积到 " + size + " 格就能放下，不必等到最长的那一段。"),
        data: {total, longest, start},
      };
    },
  },

  R04: {
    title: "四种配置，两条提速路径",
    context: "对同一本书排版，所有配置输出相同。全关用 100 毫秒，只开字形批处理 G 用 80 毫秒。调整只开字体缓存 F 和两项全开的耗时。行列中的收益均为开启前用时减开启后用时，单位毫秒，负数表示变慢。右下格是联合收益减两项单独收益之和。",
    task: "只开 F 固定为 70 毫秒，把全开从 60 改为 75。已启用 F 时，再开 G 节省的时间是否会变成负数？",
    fields: [["只开 F（毫秒）", 60, 90, 70, 70], ["全开（毫秒）", 40, 100, 60, 75]],
    run(fOnly, both) {
      const base = 100, gOnly = 80;
      const f = [base - fOnly, gOnly - both];
      const g = [base - gOnly, fOnly - both];
      const joint = base - both;
      const interaction = joint - f[0] - g[0];
      const time = n => [String(n), "dim"];
      const saving = n => [(n > 0 ? "+" : "") + n, n < 0 ? "warn" : n > 0 ? "cool" : "dim"];
      const delta = n => n > 0 ? "省 " + n : n < 0 ? "多用 " + (-n) : "省 0";
      const compare = interaction > 0 ? "多省 " + interaction : interaction < 0 ? "少省 " + (-interaction) : "相差 0";
      return {
        heads: ["G 关", "G 开", "开 G 收益"],
        rows: [
          ["F 关", [time(base), time(gOnly), saving(g[0])]],
          ["F 开", [time(fOnly), time(both), saving(g[1])]],
          ["开 F 收益", [saving(f[0]), saving(f[1]), [String(interaction), "mark"]]],
        ],
        result: "全开共省 " + joint + " 毫秒。比两项单独收益相加" + compare + " 毫秒。",
        why: "先开 F 省 " + f[0] + " 毫秒，再开 G " + delta(g[1]) + " 毫秒。换个顺序，先开 G 省 " +
          g[0] + " 毫秒，再开 F " + delta(f[1]) + " 毫秒。两条路径到达同一配置。",
        data: {f, g, joint, interaction},
      };
    },
  },

  R06: {
    title: "一条通知能给下载续期吗",
    context: "第 0 毫秒启动总时限与空闲时限，第 1 毫秒收到正文，第 3 毫秒收到通知或正文，第 6 毫秒计划收到末字节。只有正文会更新空闲期限。恰好到点先处理事件，再检查到期。两个计时器同时到期优先记总超时。期限格表示处理当时事件后，计时器最迟允许等到的毫秒数。",
    task: "空闲间隔设为 3 毫秒，总时限设为 6。把第 3 毫秒的通知换成正文，再把总时限减到 5。结局分别由哪条规则决定？",
    fields: [["空闲间隔（毫秒）", 1, 5, 3, 3], ["总时限（毫秒）", 2, 8, 6, 6], ["第 3 毫秒（0 通知，1 正文）", 0, 1, 0, 1]],
    run(idle, total, payload) {
      const events = ["启动", "正文", "无", payload ? "正文" : "通知", "无", "无", "末字节"];
      const idleCells = [], totalCells = [], actions = [];
      let expires = idle, result = "", end = -1;
      for (let t = 0; t < events.length; t++) {
        if (result) {
          idleCells.push(["停", "dim"]);
          totalCells.push(["停", "dim"]);
          actions.push(["结束", "dim"]);
          continue;
        }
        const kind = events[t];
        if (kind === "正文") expires = t + idle;
        idleCells.push([String(expires), kind === "正文" ? "mark" : "cool"]);
        totalCells.push(String(total));
        if (kind === "末字节") result = "完成";
        else if (t === total) result = "总超时";
        else if (t === expires) result = "空闲超时";
        if (result) {
          end = t;
          actions.push([result, result === "完成" ? "cool" : "warn"]);
        } else {
          actions.push(kind === "正文" ? ["续期", "mark"] : kind === "通知" ? "不续期" : t ? "等" : "计时");
        }
      }
      const note = end < 3 ? "第 3 毫秒的事件已来不及处理。" :
        payload ? "第 3 毫秒的正文把空闲期限延到第 " + (3 + idle) + " 毫秒。" :
        "第 3 毫秒的通知没有刷新空闲期限，期限仍是第 " + (1 + idle) + " 毫秒。";
      return {
        heads: events.map((_, t) => t + "毫秒"),
        rows: [["计划事件", events], ["空闲期限", idleCells], ["总期限", totalCells], ["处理", actions]],
        result: "第 " + end + " 毫秒" + (result === "完成" ? "完成下载。" : "触发" + result + "。"),
        why: note + "总期限一直是第 " + total + " 毫秒。" + (result === "完成" ? "末字节按时到达，先交付。" : "一旦到期，后面的计划事件不再生效。"),
        data: {end, result, expires},
      };
    },
  },

  R07: {
    title: "多测几轮，平均节省就变了吗",
    context: "甲乙丙三台设备各用两本书测一组，记旧版减新版的毫秒数，正数代表新版更快。甲每组为 6、10，乙只测一组，为 0、4。丙每组第一本比本机均值少 2，第二本多 2，本机平均多花的时间可调。重复时沿用同样的结果。观察按配对轮次等权和按设备等权的差别。",
    task: "甲测一组不变，把丙从一组增加到三组。哪个平均值变了方向？把丙的组数改回来，再调它每次多花的毫秒数。",
    fields: [["甲测几组", 1, 3, 1, 1], ["丙测几组", 1, 3, 1, 3], ["丙平均多花（毫秒）", 1, 9, 6, 6]],
    run(a, c, cost) {
      const groups = [a, 1, c];
      const centers = [8, 2, -cost];
      const sum = list => list.reduce((s, x) => s + x, 0);
      const values = groups.map((n, i) => Array.from({length: 2 * n}, (_, j) => centers[i] + (j % 2 ? 2 : -2)));
      const n = sum(groups) * 2;
      const meanByRun = sum(values.flat()) / n;
      const meanByDevice = sum(centers) / 3;
      function label(x) {
        if (x === 0) return "打平";
        return (x > 0 ? "省 " : "多花 ") + Math.abs(x).toFixed(2) + " 毫秒";
      }
      const cell = x => [String(x), x < 0 ? "warn" : x > 0 ? "cool" : "dim"];
      const rounds = [1, 2, 3, 4, 5, 6];
      const rows = values.map((list, i) => [
        ["甲", "乙", "丙"][i],
        [...rounds.map(j => j > list.length ? ["未测", "dim"] : cell(list[j-1])),
          [String(centers[i]), "mark"], String(list.length)],
      ]);
      const different = Math.sign(meanByDevice) !== Math.sign(meanByRun);
      return {
        heads: [...rounds.map(j => "第" + j + "轮"), "本机均值", "轮数"],
        rows,
        result: "按 " + n + " 轮平均，" + label(meanByRun) + "。按 3 台设备平均，" + label(meanByDevice) + "。",
        why: "按轮算，丙占 " + (2 * c) + "/" + n + "。按设备算，丙始终占三分之一。" + (different ? "两种权重给出了不同的快慢判断。" : "这次快慢判断一致。") + "重复测量不会增加独立抽取的设备数。",
        data: {n, meanByRun, meanByDevice, values, different},
      };
    },
  },

  S05: {
    title: "隔几天看一次，最大回撤还在吗",
    context: "七个虚构净值依次为 100、第 1 天输入乘 10、120、第 3 天输入乘 10、110、125、130。从第 0 天起等间隔取样。样本回撤等于当时累计峰值减当日值，再除以累计峰值。并列取最近峰、最早谷。",
    task: "保持第 1 天净值 150、第 3 天净值 90，把取样间隔从 1 天改成 2 天。原来的峰和谷哪几个还在？",
    fields: [["第 1 天（十点为一格）", 12, 16, 15, 15], ["第 3 天（十点为一格）", 6, 11, 9, 9], ["取样间隔（天）", 1, 3, 1, 2]],
    run(top, bottom, step) {
      const values = [100, top * 10, 120, bottom * 10, 110, 125, 130];
      function measure(gap) {
        const peaks = [], drops = [];
        let current = 0, peak = null, valley = null, worst = 0;
        for (let day = 0; day < values.length; day += gap) {
          if (values[day] >= values[current]) current = day;
          const drop = (values[current] - values[day]) / values[current];
          peaks[day] = values[current];
          drops[day] = drop;
          if (drop > worst) {
            worst = drop;
            peak = current;
            valley = day;
          }
        }
        return {peaks, drops, peak, valley, worst};
      }
      const sample = measure(step), full = measure(1);
      const pct = n => (100 * n).toFixed(2) + "%";
      function cells(mapper) {
        return values.map((v, i) => i % step ? ["略", "dim"] : mapper(v, i));
      }
      return {
        heads: values.map((_, i) => i + " 天"),
        rows: [
          ["原值", values.map((n, i) => [String(n), i % step ? "dim" : "cool"])],
          ["样本峰", cells((_, i) => [String(sample.peaks[i]), "cool"])],
          ["回撤约", cells((_, i) => [Math.round(100 * sample.drops[i]) + "%", sample.drops[i] ? "warn" : "dim"])],
          ["最深一段", cells((_, i) => i === sample.peak ? ["峰", "mark"] :
            i === sample.valley ? ["谷", "warn"] : ["取样", "cool"])],
        ],
        result: "逐日最大回撤 " + pct(full.worst) + "。每隔 " + step +
          " 天取一次，测得 " + pct(sample.worst) + "。",
        why: sample.valley === null ? "样本里没有下跌，但被跳过的观测仍可能出现回撤。" :
          "样本的最深下跌从第 " + sample.peak + " 天的 " + values[sample.peak] + " 到第 " +
          sample.valley + " 天的 " + values[sample.valley] + "。只删观测点不会增大原来的最大回撤。",
        data: {values, sample, full},
      };
    },
  },

  S06: {
    title: "总值相同，换份清单也相同吗",
    context: "每三份旧凭证换两份新凭证，按账户合并后发整份，零头按每整份 15 元补现。甲有两笔，第一笔固定一份。乙只有一笔。总值按新估值乘实发份数再加已付现金。单笔试算和跨户合算只供对照，只有按户合计符合规定。",
    task: "让三笔各一份。按户、逐笔和混在一起办，估值 15 元时总值都一样吗？把估值改成 18 元，为什么现金没有跟着变？",
    fields: [["甲第二笔旧份数", 1, 8, 1, 1], ["乙的旧份数", 1, 8, 1, 1], ["新凭证估值（元/份）", 12, 18, 15, 18]],
    run(second, other, price) {
      function exchange(old) {
        const whole = Math.floor(2 * old / 3);
        const cash = (2 * old % 3) * 5;
        return [old, whole, cash, whole * price + cash];
      }
      function sum(parts) {
        return parts[0].map((_, i) => parts.reduce((n, row) => n + row[i], 0));
      }
      const a1 = exchange(1), a2 = exchange(second), b = exchange(other);
      const a = exchange(1 + second);
      const correct = sum([a, b]);
      const split = sum([a1, a2, b]);
      const pooled = exchange(1 + second + other);
      const gap = pooled[1] - split[1];
      const line = (label, amounts) => [label, amounts.map(String)];
      const alternative = (label, amounts) => [label, amounts.map((n, i) =>
        [String(n), n === correct[i] ? "dim" : "warn"])];
      return {
        heads: ["旧份", "发整份", "补偿元", "总值元"],
        rows: [
          line("甲第一笔", a1), line("甲第二笔", a2), line("乙一笔", b), line("甲合并", a),
          ["按户合计", correct.map(n => [String(n), "cool"])],
          alternative("逐笔合计", split), alternative("跨户合计", pooled),
        ],
        result: "按户共发 " + correct[1] + " 份，补 " + correct[2] + " 元。估值每份 " + price +
          " 元时，两户共值 " + correct[3] + " 元。",
        why: !gap ? "这次三种算法的结果碰巧相同。把两项可调份数都设成一份，试试零头能否合成整份。" :
          "跨户合算比逐笔多发 " + gap + " 份，少付 " + 15 * gap + " 元。" +
          (price === 15 ? "估值与折现价相同，金额抵消却改变了交付内容。" :
           "补偿按原价结清，两种错法的总值相差 " + Math.abs(pooled[3] - split[3]) + " 元。"),
        data: {a1, a2, b, a, correct, split, pooled},
      };
    },
  },

  S07: {
    title: "净收零枚还要付多少点",
    context: "同日有两份独立协议，甲固定收 8 枚外币，乙固定付 5 枚。柜台买一枚付 7 点，卖价可调。收付同属一份协议才能抵销。金额以点计，正数为收入，负数为支出。逐笔换和跨约抵销只作比较。",
    task: "甲付 3 枚、乙收 0 枚时，两份协议共净收零枚。卖价从 9 点改到 7 点，按约兑换为什么也变成零点？再让乙收到 6 枚。",
    fields: [["甲付几枚", 0, 12, 3, 3], ["乙收几枚", 0, 12, 0, 0], ["柜台卖价（点/枚）", 7, 11, 9, 7]],
    run(payA, receiveB, ask) {
      function group(receive, pay) {
        const n = receive - pay;
        const gross = receive * 7 - pay * ask;
        return [receive, pay, n, gross, n * (n >= 0 ? 7 : ask)];
      }
      const a = group(8, payA);
      const b = group(receiveB, 5);
      const valid = a.map((n, i) => n + b[i]);
      const mixed = group(8 + receiveB, 5 + payA);
      const opposite = a[2] * b[2] < 0;
      const illegal = Math.abs(mixed[4] - valid[4]);
      const saved = valid[4] - valid[3];
      function present(n) {
        return n > 0 ? "+" + n : String(n);
      }
      function cells(values, total) {
        return values.map((n, i) => {
          if (i < 2) return String(n);
          if (i === 4 && total) return [present(n), n === valid[4] ? "cool" : "warn"];
          return [present(n), n === 0 ? "dim" : n < 0 ? "mark" : "cool"];
        });
      }
      return {
        heads: ["收（枚）", "付（枚）", "净枚数", "逐笔换", "抵销后"],
        rows: [
          ["甲协议", cells(a, false)], ["乙协议", cells(b, false)],
          ["按约合计", cells(valid, true)], ["跨约错算", cells(mixed, true)],
        ],
        result: "按约抵销后本币变化 " + present(valid[4]) + " 点，较逐笔兑换节省 " + saved +
          " 点。" + (illegal ? "跨协议混算会多算 " + illegal + " 点。" : "跨协议混算也得到同一金额。"),
        why: opposite ? "两份净额方向相反。跨约会额外抵掉 " + Math.min(Math.abs(a[2]), Math.abs(b[2])) +
          " 枚，每枚价差 " + (ask - 7) + " 点。" + (ask === 7 ? "没有价差也不能跨协议抵销。" : "") :
          "两份协议之间没有反向余量可配对。这次跨约结果碰巧相同，仍要按协议保留回执。",
        data: {a, b, valid, mixed, saved, illegal},
      };
    },
  },

  T05: {
    title: "哪一份通过报告仍然有效？",
    context: "待合入的修改和测试流程固定，主线可以选 M1 或 M2。编译、预算两项都要通过。消息按报告编号依次到达，只采用当前主线各任务中尝试编号最大、同次更新序号最大的报告。次与序写成「尝试/更新」。",
    task: "选 M2，先收 4 份报告，然后逐份前进到 7。为什么第 5 份让原有的通过失效，第 7 份却不能让结果退回运行中？",
    fields: [["主线编号", 1, 2, 2, 2], ["已收报告数", 0, 7, 5, 7]],
    run(base, received) {
      const stream = [
        [1, "编译", 1, 1, "通过"], [1, "预算", 1, 1, "通过"],
        [2, "编译", 1, 1, "通过"], [2, "预算", 1, 2, "通过"],
        [2, "预算", 2, 1, "排队"], [2, "预算", 2, 3, "通过"],
        [2, "预算", 2, 2, "运行"],
      ];
      const active = new Map();
      for (let i = 0; i < received; i++) {
        const [version, job, attempt, update] = stream[i];
        if (version !== base) continue;
        const old = active.get(job);
        if (old === undefined || attempt > stream[old][2] ||
            (attempt === stream[old][2] && update > stream[old][3])) active.set(job, i);
      }
      const statuses = ["编译", "预算"].map(job => active.has(job) ? stream[active.get(job)][4] : "缺失");
      const ready = statuses.every(s => s === "通过");
      const selected = stream.map(([v, job], i) => i >= received ? "未到" :
        v !== base ? "异版" : active.get(job) === i ? "采用" : "过期");
      const statusRow = stream.map((record, i) => selected[i] === "未到" ? ["待收", "dim"] :
        [record[4], selected[i] !== "采用" ? "dim" : record[4] === "通过" ? "cool" : "warn"]);
      return {
        heads: stream.map((_, i) => "报" + (i + 1)),
        rows: [
          ["主线", stream.map(row => "M" + row[0])],
          ["任务", stream.map(row => row[1])],
          ["次/序", stream.map(row => row[2] + "/" + row[3])],
          ["状态", statusRow],
          ["判断", selected.map(s => [s, s === "采用" ? "mark" : "dim"])],
        ],
        result: "M" + base + " 的编译" + statuses[0] + "，预算" + statuses[1] +
          (ready ? "。按当前报告可以放行。" : "。当前还不能放行。"),
        why: base === 1 ? "M1 只看前两份报告。即使另一版本的任务排队或完成，也不会改变 M1 的状态。" :
          received < 4 ? "前两份通过属于 M1。需要分别等到 M2 的编译和预算报告。" :
          received === 4 ? "两项都有对应的通过记录。下一份报告会登记一次新的预算检查。" :
          received === 5 ? "预算进入第 2 次尝试，排队状态替代了第 1 次的通过。" :
          "第 2 次预算检查的更新 3 已通过。更新 2 即使更晚送到，也无法覆盖它。",
        data: {statuses, ready, selected},
      };
    },
  },

  T07: {
    title: "同一个工具名，先尝试哪个位置？",
    context: "虚构的校刊工具名为印。工作目录编号 1、2、3 依次对应 /甲、/乙、/丙。写法 1 为印，按相对目录 bin、绝对目录 /库、/旧 依次尝试，首次能运行就停止。写法 2 为 ./印，3 为 bin/印，只试指定位置。共享版状态 0 为缺失，1 为禁用，2 为可用。表中列出各目录下名为印的文件。",
    task: "使用写法 1，从 /甲 切换到 /乙。为什么不用改搜索目录也能换版本？再试写法 3，检查禁用时还能不能去 /库 找。",
    fields: [["工作目录编号", 1, 3, 1, 2], ["写法编号", 1, 3, 1, 1], ["共享版状态", 0, 2, 2, 2]],
    run(cwd, style, shared) {
      const place = ["", "/甲", "/乙", "/丙"][cwd];
      const cmd = ["", "印", "./印", "bin/印"][style];
      const folders = [place, place + "/bin", "/库", "/旧"];
      const status = [cwd === 3 ? 0 : 2, [0, 1, 2, 0][cwd], shared, 2];
      const labels = ["缺失", "禁用", "可用"];
      const plan = style === 1 ? [1, 2, 3] : style === 2 ? [0] : [1];
      const attempts = [];
      let chosen = -1;
      for (const i of plan) {
        attempts.push(i);
        if (status[i] === 2) {
          chosen = i;
          break;
        }
      }
      const attemptsRow = folders.map((_, i) => {
        const k = attempts.indexOf(i);
        if (k < 0) return ["未试", "dim"];
        return ["第" + (k + 1) + "次", i === chosen ? "mark" : "warn"];
      });
      return {
        heads: ["当前", "本地", "共享", "旧版"],
        rows: [
          ["目录", folders],
          ["文件", status.map(s => [labels[s], s === 2 ? "cool" : "dim"])],
          ["尝试", attemptsRow],
          ["决定", folders.map((_, i) => i === chosen ? ["选中", "mark"] :
            attempts.includes(i) ? [labels[status[i]], "warn"] : ["略过", "dim"])],
        ],
        result: "从 " + place + " 输入 " + cmd + "，尝试 " + attempts.length + " 次。" +
          (chosen < 0 ? "没有启动。" : "选中 " + folders[chosen] + "/印。"),
        why: style === 1 ? "bin 在本次指向 " + place + "/bin。当前目录本身不在搜索表里。" +
          (chosen === 1 ? "第一处即可运行，后面都不必再试。" :
            "继续查找时，禁用和缺失的位置都会跳过。") :
          "名称里有斜杠，只检查 " + folders[plan[0]] + "/印。该处" +
            labels[status[plan[0]]] + "，无论成败均不再尝试其他目录。",
        data: {folders, status, attempts, chosen},
      };
    },
  },

  T08: {
    title: "补丁里的一次改动会占几行？",
    context: "旧稿为六行，依次是甲、乙、丙、丁、戊、己。从指定旧行开始连续删除，随后在原位置插入零到两行，按 X、Y 的顺序取用。预演时前后各保留一行未改的上下文。减号只读旧稿，加号只写新稿，保留动作同时推进两份稿子的行号。",
    task: "从第 3 行删一行，再插入两行。比较最后一个保留动作在两份稿件里的行号。让删和增的数量相等，还能从总行数看出改动吗？",
    fields: [["起始旧行号", 2, 4, 3, 3], ["删除行数", 0, 2, 1, 2], ["插入行数", 0, 2, 2, 2]],
    run(start, remove, add) {
      const old = [..."甲乙丙丁戊己"];
      const actions = [["保留", old[start - 2]]];
      for (let i = 0; i < remove; i++) actions.push(["减", old[start - 1 + i]]);
      for (let j = 0; j < add; j++) actions.push(["加", "XY"[j]]);
      actions.push(["保留", old[start - 1 + remove]]);
      const first = start - 1;
      let before = first, after = first;
      const oldLines = actions.map(([op]) => op === "加" ? null : before++);
      const newLines = actions.map(([op]) => op === "减" ? null : after++);
      const oldCount = before - first, newCount = after - first;
      const header = remove + add ? "@@ -" + first + "," + oldCount + " +" + first + "," + newCount + " @@" : "";
      const last = actions[actions.length - 1][1];
      const color = op => op === "加" ? "cool" : op === "减" ? "warn" : "mark";
      const cells = lines => lines.map((n, i) => n === null ? ["无", "dim"] :
        [String(n), color(actions[i][0])]);
      return {
        heads: actions.map((_, i) => "第" + (i + 1) + "步"),
        rows: [
          ["动作", actions.map(([op]) => [op, color(op)])],
          ["正文", actions.map(([, text]) => text)],
          ["旧行号", cells(oldLines)],
          ["新行号", cells(newLines)],
        ],
        result: header ? "块标题 " + header + "。新稿共有 " + (6 + add - remove) + " 行。" :
          "没有实际修改，工具不会生成差异块。这里仅展示两行定位用的原文。",
        why: "保留的「" + last + "」原是第 " + (before - 1) + " 行，现在是第 " + (after - 1) + " 行。" +
          (remove === add ? remove ? "增删相抵，行号相同也可能换过正文。" : "两个行号都没有移动。" :
            "两行保留文字在新旧范围里各计一次，新增和删除则各只占一份稿子的行号。"),
        data: {actions, oldLines, newLines, oldCount, newCount, header},
      };
    },
  },

  U01: {
    title: "只换一位，工单还读得完吗",
    context: "操作 A、B、C 的信号分别为 0、01、10。收到五位，第一位和第四位固定为 0。读完 k 位就到边界 k，表中按末尾操作分开数走法。边界 0 有一种空读法，每次必须完整读完一个操作。",
    task: "第二位和第五位都保持 1，第三位从 0 改成 1。两种完整读法会变成一种还是全都走不通？",
    fields: [["第二位", 0, 1, 1, 1], ["第三位", 0, 1, 0, 1], ["第五位", 0, 1, 1, 1]],
    run(b, c, e) {
      const bits = "0" + b + c + "0" + e;
      const words = ["0", "01", "10"];
      const cuts = [0, 1, 2, 3, 4, 5];
      const paths = cuts.map(() => []);
      paths[0].push("");
      const via = words.map(() => cuts.map(() => 0));
      for (const i of cuts) {
        for (const [k, word] of words.entries()) {
          if (!bits.startsWith(word, i)) continue;
          const j = i + word.length;
          via[k][j] += paths[i].length;
          for (const prefix of paths[i]) paths[j].push(prefix + "ABC"[k]);
        }
      }
      const ways = paths.map(items => items.length);
      const readings = paths[5];
      const last = ways.findLastIndex(n => n > 0);
      const hint = readings.length ? "末尾为 A、B、C 的读法分别有 " +
        via.map(v => v[5]).join("、") + " 种。每张工单按它的末项只统计一次。" :
        "最长只能恰好读完前 " + last + " 位，余下的 " + bits.slice(last) +
        " 无法拼成完整操作。前面有走法不保证读得完。";
      return {
        heads: cuts.map(i => "边界" + i),
        rows: [
          ["刚读位", cuts.map(i => i === 0 ? "开始" : bits[i-1])],
          ...via.map((counts, k) => ["末项" + "ABC"[k], counts.map(n =>
            n ? [String(n), "cool"] : ["0", "dim"])]),
          ["读法数", ways.map(n => n === 0 ? ["0", "warn"] : n > 1 ? [String(n), "mark"] : "1")],
        ],
        result: "信号 " + bits + " 有 " + readings.length + " 种完整读法。" +
          (readings.length ? "可读成 " + readings.join("、") + "。" : ""),
        why: hint,
        data: {bits, ways, via, readings},
      };
    },
  },

  U04: {
    title: "把行末的填充位换成有效像素",
    context: "一行最多八个像素，从左取指定宽度，颜色依次为白、黑、灰、蓝、自选、白、灰、蓝。白黑灰蓝对应编号 0、1、2、3。每像素占两位，从高位开始装，末尾补零。格子里的数字表示第几个像素。",
    task: "第五个像素保持黑色，把宽度从 5 改成 6。多了一个白色像素，为什么两个字节的数值都没变？",
    fields: [["行宽（像素）", 5, 8, 5, 6], ["第五个色号", 0, 3, 1, 1]],
    run(width, color) {
      const names = ["白", "黑", "灰", "蓝"];
      const pixels = [0, 1, 2, 3, color, 0, 2, 3].slice(0, width);
      const bytes = [0, 0];
      for (let x = 0; x < width; x++) {
        bytes[Math.floor(x / 4)] |= pixels[x] << (6 - 2 * (x % 4));
      }
      const bits = [7, 6, 5, 4, 3, 2, 1, 0];
      const rows = [];
      for (const [i, byte] of bytes.entries()) {
        const group = i === 0 ? "第一" : "第二";
        const slots = bits.map((_, pos) => i * 4 + Math.floor(pos / 2));
        const shade = x => x >= width ? "dim" : x % 2 === 0 ? "cool" : "mark";
        rows.push(["像素归属" + (i + 1), slots.map(x => x < width ?
          [String(x + 1) + names[pixels[x]], shade(x)] : ["填充", "dim"])]);
        rows.push([group + "字节", bits.map((b, pos) => [String((byte >> b) & 1), shade(slots[pos])])]);
      }
      const padding = 16 - 2 * width;
      const white = width === 5 ? "第二个字节的第 5、4 位仍是填充。" :
        "第二个字节的第 5、4 位属于第六个像素。白色编号是 00，和零填充数值相同。";
      return {
        heads: bits.map(b => "位" + b),
        rows,
        result: "两个字节分别为 " + bytes[0] + "、" + bytes[1] +
          "。有效 " + (width * 2) + " 位，填充 " + padding + " 位。",
        why: white + "第五个像素是" + names[color] + "色，放在第二个字节的最高两位，贡献 " +
          (color * 64) + "。解码还需要行宽。",
        data: {pixels, bytes, padding},
      };
    },
  },

  V01: {
    title: "窗口关闭之后，谁还持有文档和图像",
    context: "一个窗口持有文档，文档各持有一份面板和图像。面板可以强持有文档，也可以只做弱引用。每个打印任务另持一份文档，每个预览另持一份图像。每格是收到的强引用数，降到零便释放对象及它持有的引用。模型不主动回收环。",
    task: "把面板回指从强改为弱。保留一个打印任务和两个预览，依次看关闭窗口、打印结束和预览退出三个时刻。图像在哪一步才可以释放？",
    fields: [
      ["面板回指（0 弱，1 强）", 0, 1, 1, 0],
      ["打印任务数", 0, 4, 1, 1],
      ["独立预览数", 0, 3, 2, 2],
    ],
    run(strong, jobs, views) {
      const children = [[1, 2], strong ? [0] : [], []];
      const counts = [1 + jobs + strong, 1, 1 + views];
      const shots = [counts.slice()];
      function drop(id) {
        if (--counts[id] === 0) {
          for (const child of children[id]) drop(child);
        }
      }
      drop(0);
      shots.push(counts.slice());
      for (let i = 0; i < jobs; i++) drop(0);
      shots.push(counts.slice());
      for (let i = 0; i < views; i++) drop(2);
      shots.push(counts.slice());
      const heads = ["起初", "关窗口后", "打印结束", "预览退出"];
      const rows = ["文档", "面板", "图像"].map((name, id) => [name, shots.map((s, t) =>
        s[id] === 0 ? ["已释放", "dim"] :
          [String(s[id]), t === 3 ? "warn" : id === 0 ? "mark" : "cool"])]);
      const released = [0, 1, 2].map(id => shots.findIndex(s => s[id] === 0));
      const stage = ["起初", "关闭窗口时", "最后一个打印任务结束时", "最后一个预览退出时"];
      return {
        heads, rows,
        result: strong ? "外部使用者全部退出后，文档、面板和图像还各有 1 份强引用。" :
          "文档和面板在" + stage[released[0]] + "释放。图像在" + stage[released[2]] + "释放。",
        why: strong ? "文档与面板各自保留对方，文档还保留图像。图像没有回指，仍会被留住。" :
          (jobs ? "窗口关闭后还有 " + jobs + " 份打印任务需要文档。" : "面板的弱引用不增加计数，关窗口时文档就能释放。") +
          (views ? "文档释放时，图像仍被 " + views + " 个预览使用。" : "没有独立预览，图像随文档一起释放。"),
        data: {shots, released},
      };
    },
  },

  V03: {
    title: "把两个计数器移到不同缓存行",
    context: "每格 4 字节，每 4 格共用一条缓存行。核心 A 和 B 各写自己的计数器三次。A 从指定格开始，B 在它右侧。两核从 A 起轮流连写，最后一轮只写剩余次数。每行第一次写为首次取得，换核心写记一次转移。",
    task: "保持交替写入，把两个计数器从相隔 1 格改成相隔 4 格。再让两个核心各连写三次，比较写权限转移次数。",
    fields: [
      ["A 所在格号", 0, 3, 0, 0],
      ["B 比 A 靠右几格", 1, 4, 1, 4],
      ["每轮每核连写几次", 1, 3, 1, 1],
    ],
    run(start, distance, batch) {
      const order = [];
      for (let sent = 0; sent < 3; sent += batch) {
        const n = Math.min(batch, 3 - sent);
        order.push(...Array(n).fill("A"), ...Array(n).fill("B"));
      }
      const owners = new Map();
      let transfers = 0;
      const writes = order.map(core => {
        const cell = core === "A" ? start : start + distance;
        const line = Math.floor(cell / 4);
        const prior = owners.get(line);
        const status = !prior ? "首次" : prior === core ? "沿用" : "转移";
        if (status === "转移") transfers++;
        owners.set(line, core);
        return {core, cell, line, prior: prior || "无", status};
      });
      return {
        heads: writes.map((_, i) => "第" + (i + 1) + "笔"),
        rows: [
          ["写入核心", writes.map(w => [w.core, w.core === "A" ? "mark" : "cool"])],
          ["格号", writes.map(w => String(w.cell))],
          ["缓存行", writes.map(w => String(w.line))],
          ["原写入者", writes.map(w => w.prior)],
          ["写权限", writes.map(w => [w.status, w.status === "转移" ? "warn" : w.status === "首次" ? "mark" : "cool"])],
        ],
        result: "6 笔写入共触及 " + owners.size + " 条缓存行，写权限转移 " + transfers + " 次。",
        why: "A 写第 " + start + " 格，B 写第 " + (start + distance) + " 格。" +
          (owners.size === 1 ? "二者同属第 0 行，顺序 " + order.join("") + " 每换一次核心就要转移一次权限。" :
            "它们分属第 0 行和第 1 行，各自保持本行的写权限，切换核心也不需要转移。"),
        data: {writes, transfers, lines: owners.size},
      };
    },
  },

  W01: {
    title: "把等待移到起播之前",
    context: "点击记为第 0 秒，六段声音按顺序播放。前两段在第 1、2 秒到齐，第三段到齐后每秒再到一段。每段必须完整到齐才能播。先存够指定段数才起播，下载时间不随播放变化。所有时间都以秒为单位，起播前等待单独记录。",
    task: "保持每段 4 秒，第三段在第 11 秒到齐。把预存量从一段调到三段，卡顿和整章听完的时刻分别怎样变化？",
    fields: [["预存段数", 1, 3, 1, 3], ["第三段到齐（秒）", 6, 14, 11, 11], ["每段时长（秒）", 2, 5, 4, 4]],
    run(count, third, length) {
      const arrival = [1, 2, third, third + 1, third + 2, third + 3];
      const first = arrival[count - 1];
      const starts = [], ends = [], pauses = [];
      let end = first;
      for (const at of arrival) {
        const start = Math.max(at, end);
        pauses.push(start - end);
        starts.push(start);
        end = start + length;
        ends.push(end);
      }
      const stall = pauses.reduce((sum, p) => sum + p, 0);
      return {
        heads: arrival.map((_, i) => "段 " + (i + 1)),
        rows: [
          ["到齐", arrival.map((t, i) => [String(t), i < count ? "mark" : "dim"])],
          ["开播", starts.map((t, i) => [String(t), pauses[i] ? "warn" : "cool"])],
          ["播完", ends.map(t => String(t))],
          ["段前等待", pauses.map((p, i) => i === 0 ? ["首等" + first, "mark"] :
            p > 0 ? ["停" + p, "warn"] : ["无", "cool"])],
        ],
        result: "第 " + first + " 秒出声，途中停顿 " + stall + " 秒，第 " + end + " 秒听完。",
        why: "前两段从起播算起能连续播 " + (2 * length) + " 秒，播到第 " + ends[1] + " 秒。第三段在第 " + third +
          " 秒到齐，" + (stall ? "还需停下等 " + stall + " 秒。" : "可以直接接上。") +
          "纯播放用 " + (6 * length) + " 秒，起播等待和中途停顿要分开加。",
        data: {arrival, starts, ends, pauses, first, stall, end},
      };
    },
  },

  W07: {
    title: "预测能听多久，揭开实际停顿",
    context: "下一段有四秒声音，四档文件按音质从低到高为 32、48、64、80 千字节。每次先等 200 毫秒，再收正文，传输耗时向上取整到毫秒。预计到齐时旧缓冲至少还要有 500 毫秒。先用估计速度选最高合格档，之后才知道实测速率。各档都显示假如下载它会怎样。",
    task: "留四秒缓冲，估计每秒收 20 千字节。把实测速度从 20 降到 12，选择会不会变？把估计也改成 12，再看能否避免停顿。",
    fields: [["缓冲（秒）", 2, 6, 4, 4], ["估计（千字节每秒）", 10, 24, 20, 20], ["实测（千字节每秒）", 9, 24, 20, 12]],
    run(buffer, estimate, actual) {
      const sizes = [32, 48, 64, 80];
      const duration = (kb, rate) => 200 + Math.ceil(kb * 1000 / rate);
      const budget = buffer * 1000 - 500;
      const predicted = sizes.map(kb => duration(kb, estimate));
      const choice = predicted.reduce((best, time, index) => time <= budget ? index : best, -1);
      const elapsed = sizes.map(kb => duration(kb, actual));
      const stall = elapsed.map(t => Math.max(0, t - buffer * 1000));
      const left = elapsed.map(t => Math.max(0, buffer * 1000 - t));
      const verdict = choice < 0 ? "无可选档，需另定播放策略。" :
        "选 " + sizes[choice] + " 千字节。实际停顿 " + stall[choice] + " 毫秒，新段接上后共有 " + (left[choice] + 4000) + " 毫秒可播。";
      const why = choice < 0 ? "最低档预计也要 " + predicted[0] + " 毫秒。没有留足余量不一定真的停顿。" :
        "选中档预计要 " + predicted[choice] + " 毫秒。实际到齐时旧缓冲还剩 " + left[choice] + " 毫秒。下载期间若已停顿，这段停顿不会再从新段里扣除。";
      return {
        heads: sizes.map(kb => kb + "千字节"),
        rows: [
          ["预计毫秒", predicted.map(t => [String(t), t <= budget ? "cool" : "warn"])],
          ["事前选择", predicted.map((t, i) => i === choice ? ["选中", "mark"] : t <= budget ? ["可选", "cool"] : ["不够", "dim"])],
          ["实测毫秒", elapsed.map(t => String(t))],
          ["停顿毫秒", stall.map(t => t ? [String(t), "warn"] : ["无", "cool"])],
          ["余量毫秒", left.map(t => [String(t), t < 500 ? "warn" : "cool"])],
        ],
        result: "总耗时预算 " + budget + " 毫秒。" + verdict,
        why,
        data: {predicted, elapsed, choice, stall, left, budget},
      };
    },
  },

  X03: {
    title: "改一个读键，重排五条指令",
    context: "按 a 至 e 的顺序记账。a 写甲，b 抄一个键到丙，c 写乙，d 读乙和丙写丁，e 读丁写戊。若启用共用日志，每条还要写同一个「记」键。只要两条访问同一键且至少一条写入，就保留原先后顺序。",
    task: "把 b 的来源从甲改成戊，观察 c 能否与它同批。再启用共用日志，看看每批剩几条。",
    fields: [["抄表来源（1 甲、2 乙、3 戊）", 1, 3, 1, 3], ["共用日志（0 关、1 开）", 0, 1, 0, 0]],
    run(source, log) {
      const heads = ["a", "b", "c", "d", "e"];
      const reads = ["", ["甲", "乙", "戊"][source - 1], "", "乙丙", "丁"];
      const writes = ["甲", "丙", "乙", "丁", "戊"].map(key => key + (log ? "记" : ""));
      const parents = [], batches = [];
      for (let i = 0; i < heads.length; i++) {
        const deps = [];
        for (let j = 0; j < i; j++) {
          const laterKeys = reads[i] + writes[i];
          const conflict = [...writes[j]].some(k => laterKeys.includes(k)) ||
            [...reads[j]].some(k => writes[i].includes(k));
          if (conflict) deps.push(j);
        }
        parents.push(deps.map(j => heads[j]).join(""));
        batches.push(1 + Math.max(0, ...deps.map(j => batches[j])));
      }
      const count = Math.max(...batches);
      const rows = [
        ["读", reads.map(s => s || "无")],
        ["写", writes.map(s => [s, log ? "mark" : "cool"])],
        ["前驱", parents.map(s => s ? [s, "mark"] : ["无", "dim"])],
      ];
      for (let batch = 1; batch <= count; batch++) {
        rows.push(["批 " + batch, batches.map(n => n === batch ? ["执行", "cool"] :
          n > batch ? ["等待", "dim"] : ["完成", "dim"])]);
      }
      return {
        heads, rows,
        result: "b 读取" + reads[1] + "。五条指令最少分成 " + count + " 批，同批可以一起执行。",
        why: log ? "所有指令都写「记」，即使业务键不同也要依次更新这个位置。" :
          ["a 先写甲，b 才能抄甲。c 可以提前和 a 同批。",
           "b 要先抄旧乙，c 才能改乙。只检查先写后读会漏掉这条约束。",
           "b 先抄戊，e 最后才改戊。a、b、c 之间没有冲突，可以同批。"][source - 1],
        data: {parents, batches, count},
      };
    },
  },

  X06: {
    title: "多分一分钟，谁反而拿得更少",
    context: "三个项目按权重分一批整分钟，10 号权重固定为 5。先把总分钟乘各自权重，再整除总权重。发完各自的商，剩余分钟按余数从大到小每组补一，余数相同则编号小者优先。另算总量加一后从头分的结果。",
    task: "保持权重 5、3、1，分别分 4 和 5 分钟。30 号的余数增加，为什么少领了一分钟？试试把 30 号的权重调成 3。",
    fields: [["总分钟数", 0, 18, 4, 5], ["20 号权重", 1, 6, 3, 3], ["30 号权重", 1, 6, 1, 1]],
    run(total, second, third) {
      const weights = [5, second, third];
      const sum = 5 + second + third;
      const heads = ["10 号", "20 号", "30 号"];
      function allocate(size) {
        const base = weights.map(w => Math.floor(size * w / sum));
        const rem = weights.map(w => size * w % sum);
        const left = size - base.reduce((a, b) => a + b, 0);
        const order = [0, 1, 2].sort((a, b) => rem[b] - rem[a] || a - b);
        const bonus = base.map((_, i) => Number(order.indexOf(i) < left));
        const granted = base.map((n, i) => n + bonus[i]);
        return {base, rem, left, order, bonus, granted};
      }
      const now = allocate(total), next = allocate(total + 1);
      const change = now.granted.map((n, i) => next.granted[i] - n);
      const lower = change.findIndex(d => d < 0);
      const rank = state => state.order.map(i => heads[i]).join("、");
      const award = state => state.rem.map((n, i) => [String(n), state.bonus[i] ? "mark" : "dim"]);
      return {
        heads,
        rows: [
          ["权重", weights.map(String)], ["先发", now.base.map(String)], ["余数", award(now)],
          ["补发", now.bonus.map(n => n ? ["加一", "mark"] : ["无", "dim"])],
          [total + " 分钟", now.granted.map(n => [String(n), "cool"])],
          ["新余数", award(next)],
          [(total + 1) + " 分钟", next.granted.map(n => [String(n), "cool"])],
          ["变化", change.map(d => [d > 0 ? "+" + d : String(d), d < 0 ? "warn" : d ? "cool" : "dim"])],
        ],
        result: "总权重 " + sum + "。原先补 " + now.left + " 分钟，新方案补 " + next.left + " 分钟。" +
          (lower < 0 ? "这次没有项目少领。" : heads[lower] + "失去一次补发，反而少领一分钟。"),
        why: "余数排行原为 " + rank(now) + "，重算后为 " + rank(next) +
          "。每次只给排行靠前的项目补足剩余分钟。",
        data: {weights, now, next, change},
      };
    },
  },

  X07: {
    title: "同一张调拨单多到一次，能多用几小时",
    context: "东有 6 小时，西有 4 小时。东先用 2 小时，发出一张给西的调拨单 T 并扣减。西按单号只认领一次。三轮投递中从第一轮起连续送达指定次数。最后西申请用时，不够就整笔拒绝。错法每收到一次就加一次。",
    task: "调拨 3 小时，西申请用 8 小时。让 T 从送达一次变成两次，哪种记法会误放行？再把次数调到零，找出那 3 小时记在哪里。",
    fields: [["调拨小时", 1, 4, 3, 3], ["同一单送达次数", 0, 3, 1, 2], ["西申请小时", 1, 12, 8, 8]],
    run(amount, deliveries, request) {
      const heads = ["开班", "东用2", "东发T", "首轮", "二轮", "三轮", "西申请"];
      function simulate(once) {
        let east = 6, west = 4, transit = 0, used = 0, accepted = false;
        const states = [];
        function record(label) {
          states.push({label, east, west, transit, used, total: east + west + transit + used});
        }
        record("初始");
        east -= 2;
        used += 2;
        record("用2");
        east -= amount;
        transit = amount;
        record("调" + amount);
        for (let round = 1; round <= 3; round++) {
          if (round > deliveries) record("未到");
          else if (once && round > 1) record("重发");
          else {
            west += amount;
            transit = 0;
            record("收" + amount);
          }
        }
        accepted = west >= request;
        if (accepted) { west -= request; used += request; }
        record(accepted ? "通过" : "拒绝");
        return {states, accepted};
      }
      const good = simulate(true), bad = simulate(false);
      function values(trace, key) {
        return trace.states.map((s, i) => [String(s[key]), s[key] !== good.states[i][key] ?
          "warn" : key === "transit" && s[key] ? "mark" : s[key] ? "cool" : "dim"]);
      }
      const extra = bad.states[6].total - 10;
      return {
        heads,
        rows: [
          ["按单处理", good.states.map(s => [s.label, s.label === "重发" ? "mark" : "cool"])],
          ["东可用", values(good, "east")], ["西可用", values(good, "west")],
          ["在途", values(good, "transit")], ["已用", values(good, "used")],
          ["合计", values(good, "total")], ["错法西可用", values(bad, "west")], ["错法合计", values(bad, "total")],
        ],
        result: "申请前西有 " + good.states[5].west + " 小时，按单处理应" + good.states[6].label +
          "。逐次加账会" + bad.states[6].label + (extra ? "，比开班总量多出 " + extra + " 小时。" : "，总量仍为十小时。"),
        why: !deliveries ? "T 已发出，尚未认领。" + amount + " 小时只计入在途，双方都不能使用。" :
          extra ? "首轮之后的 " + (deliveries - 1) + " 次只是同单重发。重复入账" +
            (good.accepted !== bad.accepted ? "使西站误以为额度足够。" : "这次没改变受理结果，仍然破坏总量守恒。") :
            "T 只送达一次。西增加的额度正好等于在途减少的额度，两种记法暂时一致。",
        data: {good, bad, extra},
      };
    },
  },

  Y02: {
    title: "搜索结果看到第几位才分胜负",
    context: "甲依次返回 A、D、E，乙返回 B、C、A。A 相关等级为 3，D 和 E 都为 0。增益为 2 的等级次方减 1，按名次乘折扣。只有评测深度内的书计分，理想顺序从全部五本中挑选。",
    task: "固定 B、C 都为 2 级，把深度从 2 改到 3，谁会反超？再把 B 改成 3 级，比较两边只看首位的得分。",
    fields: [["评测深度", 1, 3, 2, 3], ["B 的等级", 0, 3, 2, 2], ["C 的等级", 0, 3, 2, 2]],
    run(k, b, c) {
      const grades = {A: 3, B: b, C: c, D: 0, E: 0};
      const best = Object.keys(grades).sort((x, y) => grades[y] - grades[x]).slice(0, 3);
      const discount = [1, 1 / Math.log2(3), 0.5];
      const make = ids => {
        const parts = ids.map((x, i) => i < k ? (2 ** grades[x] - 1) * discount[i] : 0);
        return {ids, parts, score: parts.reduce((x, y) => x + y, 0)};
      };
      const first = make(["A", "D", "E"]);
      const second = make(["B", "C", "A"]);
      const ideal = make(best);
      const ratios = [first.score / ideal.score, second.score / ideal.score];
      const winner = Math.abs(ratios[0] - ratios[1]) < 1e-12 ?
        "两边打平" : ratios[0] > ratios[1] ? "甲领先" : "乙领先";
      const books = order => order.ids.map((x, i) => [x + "·" + grades[x], i < k ? "mark" : "dim"]);
      const values = order => order.parts.map((x, i) =>
        i < k ? [x.toFixed(2), x > 0 ? "cool" : "dim"] : ["不计", "dim"]);
      return {
        heads: ["第一位", "第二位", "第三位"],
        rows: [
          ["折扣", discount.map((v, i) => [v.toFixed(2), i < k ? "mark" : "dim"])],
          ["甲·等级", books(first)], ["甲贡献", values(first)],
          ["乙·等级", books(second)], ["乙贡献", values(second)],
          ["理想·等级", books(ideal)], ["理想贡献", values(ideal)],
        ],
        result: "NDCG@" + k + " 分别为甲 " + ratios[0].toFixed(3) + "、乙 " +
          ratios[1].toFixed(3) + "，" + winner + "。",
        why: "甲累计 " + first.score.toFixed(3) + "，乙累计 " + second.score.toFixed(3) +
          "，共同除以理想得分 " + ideal.score.toFixed(3) + "。" +
          (k < 3 ? "乙排第三的 A 还没有参与计分。" : "乙排第三的 A 按一半折扣贡献 3.5 分。"),
        data: {first, second, ideal, ratios},
      };
    },
  },

  Z01: {
    title: "追踪一次调用的去向",
    context: "早班有 8 台，借出几台后，晚班归还 2 台。函数只算一次减法，外面的库存只能由调用者更新。",
    task: "把接收方式调到 1，函数已经算出了数，为什么账面库存仍然没变？",
    fields: [["借出数量", 0, 8, 3, 3], ["方式 0 打印 / 1 只返回 / 2 返回并保存", 0, 2, 2, 1]],
    run(amount, mode) {
      const newStock = 8 - amount;
      const kept = mode === 2 ? newStock : 8;
      const change = kept + 2;
      return {
        heads: ["库存", "接到的值", "已显示"],
        rows: [
          ["开门", ["8", "·", "·"]],
          ["调用结束", [[String(kept), mode === 2 ? "mark" : "warn"],
            [mode ? String(newStock) : "None", mode ? "cool" : "warn"], mode ? "·" : String(newStock)]],
          ["晚班归还", [[String(change), change === newStock + 2 ? "mark" : "warn"], "·", "·"]],
        ],
        result: "晚班账面 " + change + " 台，实际应该有 " + (newStock + 2) + " 台。",
        why: [
          "函数把数写到屏幕，默认返回 None。外层没有重新给库存赋值。",
          "函数交回了数字，但外层没有保存返回值。借出 0 台时，错误会被相同的数值遮住。",
          "接住返回值后，归还操作就在更新过的库存上继续。即使剩下 0 台，也要保存这个值。",
        ][mode],
        data: {kept, change},
      };
    },
  },

  Z02: {
    title: "盘点草稿到底复制了哪一层？",
    context: "原表两行各存一个数量 4、7。复制方式 0 只换名字，1 复制外层，2 连每行一起复制。对草稿第一行做一次编辑，动作 0 改行内数字，1 用新行替换整行。格内字母代表同一个行对象，数字是它的内容。",
    task: "只复制外层时，哪种编辑会改变原表？再把复制方式改成 0，观察替换整行的结果。",
    fields: [["复制方式", 0, 2, 1, 1], ["编辑动作", 0, 1, 0, 1], ["新数量", 0, 9, 6, 6]],
    run(mode, operation, value) {
      const old = [[4], [7]];
      const copy = mode === 0 ? old : mode === 1 ? old.slice() : old.map(row => row.slice());
      const labels = new Map([[old[0], "A"], [old[1], "B"]]);
      if (mode === 2) labels.set(copy[0], "C").set(copy[1], "D");
      const view = () => [...old, ...copy].map(row => [labels.get(row) + "·" + row[0],
        old.includes(row) && copy.includes(row) ? "mark" : "cool"]);
      const before = view();
      if (operation === 0) copy[0][0] = value;
      else {
        copy[0] = [value];
        labels.set(copy[0], "E");
      }
      const shared = old[0] === copy[0];
      const affected = operation === 0 ? mode !== 2 : mode === 0;
      return {
        heads: ["原一", "原二", "稿一", "稿二"],
        rows: [["编辑前", before], ["编辑后", view()]],
        result: "原表第一项为 " + old[0][0] + "，草稿为 " + copy[0][0] + "。第一行" +
          (shared ? "仍是同一行。" : "分别指向不同对象。"),
        why: (operation === 0 ? "这次改动沿名字进入了行内。" : "这次换掉的是外层表里的一个位置。") +
          (affected ? "这一步也写到了原表。" : "这一步只写到了草稿。") +
          (value === 4 ? "新数量和原来一样，仅从数字看不出这一步的影响。" : ""),
        data: {first: old[0][0], changed: copy[0][0], shared, secondShared: old[1] === copy[1]},
      };
    },
  },

  Z03: {
    title: "一条归还记录要加到谁的账上？",
    context: "按顺序读五笔流水。正数归还，负数借出。灯先借 2 件，相机借 1 件，然后灯归还若干，相机归还 1 件，最后又借走 1 盏灯。没见过的器材标成空，出现后即使净数为零也保留。",
    task: "读到第 4 笔时，为什么相机的 0 不能改为空？把灯的归还数改成 3，有没有时刻两件器材合计为零，各自却没归零？",
    fields: [["读到第几笔", 0, 5, 4, 3], ["灯的归还数", 0, 4, 2, 3]],
    run(end, returned) {
      const moves = [["灯", -2], ["机", -1], ["灯", returned], ["机", 1], ["灯", -1]];
      const ledger = new Map();
      const history = moves.map(([name, delta], i) => {
        if (i >= end) return null;
        ledger.set(name, (ledger.get(name) ?? 0) + delta);
        return new Map(ledger);
      });
      const lines = ["灯", "机"].map(name => [name, history.map(step => {
        if (!step) return ["未读", "dim"];
        if (!step.has(name)) return ["空", "dim"];
        const value = step.get(name);
        return [String(value), value === 0 ? "mark" : "cool"];
      })]);
      const total = Array.from(ledger.values()).reduce((a, b) => a + b, 0);
      return {
        heads: moves.map(([n, v]) => n + (v >= 0 ? "+" : "") + v),
        rows: lines,
        result: "已读 " + end + " 笔，登记 " + ledger.size + " 种，合计净变化 " + total + "。",
        why: end === 0 ? "登记表还没有任何键，合计从 0 起算。" : end === 1 ? "相机还没有流水，保留空位。" :
          total === 0 && ledger.get("灯") !== 0 ? "合计为零，灯和相机的变化互相抵消。单看合计会漏掉品类差异。" :
          "灯和相机各有自己的累计值。净数为零说明已读的借还量相抵，仍有流水可以核对。",
        data: {total, ledger},
      };
    },
  },

  Z04: {
    title: "问到第几次才值得建索引？",
    context: "一份流水在查询期间保持不变。每次查询命中一行。读一行、登记一个单号、查一次索引、交付一个单号各算一步。逐次扫描总要看完整张表。建索引只做一次，建时每行要读一次、登记一次。",
    task: "在六行流水上查询两次，再加到三次。省下的扫描工作在什么时候足够抵掉建表？把行数改成 1 试试。",
    fields: [["流水行数", 1, 20, 6, 6], ["查询次数", 1, 8, 2, 3]],
    run(n, q) {
      const scan = n * q + q;
      const index = n * 2 + q + q;
      const saved = scan - index;
      const point = n === 1 ? null : Math.floor(2 * n / (n - 1)) + 1;
      return {
        heads: ["读行", "登记", "查表", "交付", "总步数"],
        rows: [["扫描", [String(n * q), "0", "0", String(q), [String(scan), saved < 0 ? "mark" : ""]]],
          ["索引", [String(n), String(n), String(q), String(q), [String(index), saved > 0 ? "mark" : ""]]]],
        result: saved === 0 ? "两种方法同为 " + scan + " 步。" :
          (saved > 0 ? "建索引" : "逐次扫描") + "少用 " + Math.abs(saved) + " 步。",
        why: point === null ? "只有一行时，查表和扫描每次都花一步，索引还多两步准备。" :
          "两边交付成本相等。每次查表比扫描省 " + (n - 1) + " 步，准备要花 " + 2 * n +
          " 步。到第 " + point + " 次查询，建表才严格更省。这些步数不能直接换算成运行时间。",
        data: {scan, index, point},
      };
    },
  },

  Z05: {
    title: "在四天里移动两条边界",
    context: "周一到周四的净变化依次是 3、−2、4、−1 台。选择两个边界，左边较小，右边较大。两者相等时不包含任何一天。",
    task: "选取边界 1 和 4，再把右边界移到 3。少算了周四，净归还数为什么反而增加？",
    fields: [["边界一", 0, 4, 1, 1], ["边界二", 0, 4, 4, 3]],
    run(a, b) {
      const left = Math.min(a, b), right = Math.max(a, b);
      const days = [3, -2, 4, -1];
      const sums = [0];
      for (const value of days) sums.push(sums.at(-1) + value);
      const included = i => left < i && i <= right;
      const total = sums[right] - sums[left];
      return {
        heads: ["开门", "周一晚", "周二晚", "周三晚", "周四晚"],
        rows: [
          ["边界", sums.map((_, i) => [String(i), i === left || i === right ? "cool" : "dim"])],
          ["当天", sums.map((_, i) => [i ? String(days[i - 1]) : "·", included(i) ? "mark" : "dim"])],
          ["累计", sums.map((v, i) => [String(v), i === left || i === right ? "cool" : "dim"])],
        ],
        result: "共 " + (right - left) + " 天，累计差 " + sums[right] + " − " + sums[left] + " = " + total + " 台。",
        why: left === right ? "同一时刻的累计减去自己，得到零。若要求非空，就得另外排除这组边界。" :
          "从右边界的累计里扣掉到左边界为止的所有日子，留下高亮的当天变化。移走负数那天，余下合计会变大。",
        data: {left, right, total},
      };
    },
  },

  Z06: {
    title: "改变中间一天，观察最佳区间",
    context: "四天的净归还量为 3、可调、4、2。要求至少选一天。每天都算两个数，分别记录今天结尾的最优值和到今天为止的最优值。",
    task: "把第二天从 −5 调到 −3 再到 −2。第三天从这里重开和延长前段各有什么好处？",
    fields: [["第二天净变化", -8, 5, -5, -3]],
    run(value) {
      const changes = [3, value, 4, 2];
      const end = [], best = [], decisions = [];
      for (const [i, n] of changes.entries()) {
        const previous = i ? end[i - 1] : 0;
        const here = n + Math.max(0, previous);
        end.push(here);
        best.push(i ? Math.max(best[i - 1], here) : here);
        decisions.push(i === 0 ? "开始" : previous > 0 ? "延长" : previous === 0 ? "并列" : "重开");
      }
      return {
        heads: ["周一", "周二", "周三", "周四"],
        rows: [
          ["当天", changes.map(String)],
          ["选择", decisions.map(v => [v, v === "并列" ? "warn" : "dim"])],
          ["结尾", end.map(n => [String(n), "mark"])],
          ["历史", best.map(n => [String(n), "cool"])],
        ],
        result: "最后一天的最佳结尾为 " + end[3] + " 台，四天内的最大和为 " + best[3] + " 台。",
        why: end[1] === 0 ? "前两天正好抵消。周三重开和延长同分，若优先短段，就在周三重开。" :
          end[1] < 0 ? "周二的最佳结尾小于零。延长会让周三变差，应该从周三重新开始。" :
          "周二结尾仍有正贡献，接上周三会比只选周三更好。",
        data: {changes, end, best},
      };
    },
  },

  Z07: {
    title: "两处取错人，结果会怎样",
    context: "候补顺序是甲、乙。甲要求延期，接着通知一人。两个滑块的 0 表示从队首取人，1 表示误从队尾取人。",
    task: "把两个操作都改成从队尾取。只检查最后留下谁，会漏掉哪一步？",
    fields: [["延期取人方向", 0, 1, 0, 1], ["通知取人方向", 0, 1, 0, 1]],
    run(later, send) {
      const queue = ["甲", "乙"];
      const moved = later ? queue.pop() : queue.shift();
      queue.push(moved);
      const mid = queue.slice();
      const called = send ? queue.pop() : queue.shift();
      return {
        heads: ["队首", "队尾位置", "本次取走"],
        rows: [
          ["开始", ["甲", "乙", "·"]],
          ["延期后", [...mid, [moved, later ? "warn" : "mark"]]],
          ["通知后", [queue[0], ["空", "dim"], [called, send ? "warn" : "mark"]]],
        ],
        result: "通知" + called + "，最后留下" + queue[0] + "。",
        why: later && send ? "两次方向都错，最后仍剩甲。只做延期后就停下来检查，队首仍是甲，错误会立刻暴露。" :
          later ? "延期时取出乙又放回原位，甲并没有真正移到后面。" :
          send ? "延期后的队首是乙，通知却取了队尾的甲。" : "甲先移到队尾，再从队首取出乙。两次选择都要看操作发生时的顺序。",
        data: {mid, called, left: queue[0]},
      };
    },
  },

  Z08: {
    title: "哪些错误能逃过这份测试？",
    context: "现有库存 3 台。测试依次申请 1、4、3、0 台，再传入布尔值 true。每次都从库存 3 开始。三份程序各有一处错误，甲一借完就当超量，乙接受 0，丙把 true 当作 1。格内的「错」表示与正确结果不同。",
    task: "先只跑前两条。加入恰好借完的申请，能抓住哪一个错误？再逐项补到五条，看什么情况仍会漏掉。",
    fields: [["运行前几条", 1, 5, 2, 5]],
    run(count) {
      const cases = [1, 4, 3, 0, true];
      function lend(n, program) {
        if (typeof n !== "number" && program !== 3) return "类型错";
        if (n <= 0 && program !== 2) return "数值错";
        if (n > 3 || (program === 1 && n === 3)) return "不足";
        return "余" + (3 - Number(n));
      }
      const expected = cases.map(n => lend(n, 0));
      const detected = [];
      const rows = [["预期", expected]];
      for (const program of [1, 2, 3]) {
        const actual = cases.map(n => lend(n, program));
        const index = actual.slice(0, count).findIndex((s, i) => s !== expected[i]);
        if (index !== -1) detected.push("甲乙丙"[program - 1]);
        rows.push(["甲乙丙"[program - 1], actual.map((s, i) => i >= count ? ["未跑", "dim"] :
          s === expected[i] ? ["一致", "cool"] : ["错·" + s, "warn"])]);
      }
      return {
        heads: cases.map(String), rows,
        result: detected.length ? "发现 " + detected.join("、") + " 的错误。" : "三份错版全部通过了现有测试。",
        why: count === 5 ? "三种错误各有一个能暴露它的用例。还有别的错误可能通过，试着再写一条小数输入。" :
          "下一项将测试" + ["", "超过库存", "刚好借完", "申请数为零", "布尔值冒充整数"][count] + "。先猜哪一格会出现差异。",
        data: {detected, expected},
      };
    },
  },
};
if (typeof module !== "undefined") module.exports = workshopModels;
