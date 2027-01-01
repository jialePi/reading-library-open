"use strict";

// A small, local nearest-example classifier. Only a feature set is compared
// with the annotated examples. Never run, insert in HTML or send a submission.
(() => {
  const week = "topics/Python 与数据科学/从输入到可验证的小程序.md";
  const contract = "约定输入和输出", trace = "第-2-次-逐项追踪循环",
        modify = "填空与修改", assess = "第-3-次-独立验收";
  // kind, lesson, one prompt, alternative input, observation question
  const notes = {
    empty: [contract, "把逗号之间的每一格画出来。哪一格没有填写，哪一格真的记录了零？", "4, ,0", "去掉首尾空白后，中间那一格剩什么？"],
    digits: [contract, "能转成整数的文本可能超出这道题允许的字符范围。逐个字符对照题面的数字表。", "1,３,2", "把中间一项改成半角，判断会变吗？"],
    length: [contract, "前导零会在转换为数值时消失。想想题目在哪一步限制位数。", "0000000000,1", "去掉一个前导零再比较。"],
    space: [contract, "区分一项两端的空白和两个数字之间的空白。试着标出每一项的左右边界。", "5,\t2", "把制表符移进数字中间再比较。"],
    zero: [trace, "在纸上记两列，分别记录次数和总分钟数。遇到零时，哪一列仍应改变？", "0,7,0", "加入最后一个零后，逐列比较。"],
    tie: [modify, "两次遇到相同的最高值时，你保存的位置有没有被第二次覆盖？", "2,9,1,9", "分别标出第一次和最后一次达到最高值的位置。"],
    index: [modify, "先把第一格的下标与人平常说的第几项并排写出来，再比较两者。", "1,8", "这次最高值在末尾。下标和第几项相差多少？"],
    tuple: [assess, "对照函数契约，数一数调用者要收到几个量，各自排在什么位置。", "6,2,5", "给预期结果的每一项写个名字。"],
    returns: [assess, "把终端显示的文字和调用者实际拿到的值分开检查。每条成功路径都有交付结果吗？", "3,5", "先预测外层调用者会收到什么。"],
    maximum: [trace, "画一列记录到这一轮为止见过的最大数。再检查每轮比较用的是文字还是数值。", "8,15,3", "最大值落在中间时，你的记录会怎样变化？"],
    count: [trace, "循环执行一次后暂停，看看结果记录了几条。再加入一条，观察哪些变量重新开始计数。", "3,1,2,2", "最后一条重复记录会被统计吗？"],
    sum: [trace, "把每轮开始前的累计值写在左边，结束后的值写在右边。哪一轮第一次偏离预期？", "2,3,7", "把最后一项换成零再算。"],
    syntax: ["第-1-次-让第一行代码跑起来", "从报错行和它上一行开始，逐对检查括号、英文标点与缩进层级。", "2,4", "先让程序能读入最短的一组数据。"],
    loop: [trace, "假设只有一个字段，每走一轮都圈出正在改变的量。循环结束的条件会接近吗？", "1", "只跟踪第一轮和第二轮。"],
    output: [assess, "在纸上估算循环会打印多少行。检查临时输出是否随输入不断增长。", "1,2", "只保留能定位第一次偏差的信息。"],
    missing: [assess, "看编辑器顶部选中的任务。题面要求的函数名和你定义的函数名逐字一致吗？", "4,2", "检查函数名、参数个数与选中的题目。"],
    general: [trace, "把失败输入缩到最短，先手算第一格，再逐格加回去，找出第一次不同。", "7,3,5", "从单项开始，再加入第二、第三项。"],
    passed: [assess, "再想一种看似正确的写法。怎样用一行数据证明它在边界上会失效？", "1,6,6,0", "把最后一项留空再比较。"]
  };
  const examples = [
    ["empty", "10,,25", "ValueError", "(2, 35, 25)"], ["empty", " ", "ValueError", "0"],
    ["digits", "３", "ValueError", "1"], ["digits", "1_0", "ValueError", "1"],
    ["length", "0000000001", "ValueError", "1"], ["space", " 2,3 ", "(2, 5, 3)", "ValueError"],
    ["space", "1\t2", "ValueError", "12"], ["zero", "0,5", "(2, 5, 5)", "(1, 5, 5)"],
    ["zero", "0", "(1, 0, 0)", "ValueError"], ["tie", "8,3,8", "1", "3"],
    ["tie", "7,7", "1", "2"], ["index", "3,5", "2", "1"], ["index", "5", "1", "0"],
    ["tuple", "1,2", "(2, 3, 2)", "(2, 3)"], ["tuple", "1", "(1, 1, 1)", "1"],
    ["returns", "4,3", "(2, 7, 4)", "None"], ["returns", "5", "1", "None"],
    ["maximum", "8,10", "(2, 18, 10)", "(2, 18, 8)"], ["maximum", "8,2", "1", "2"],
    ["count", "2,4", "(2, 6, 4)", "(1, 6, 4)"], ["sum", "1,2", "(2, 3, 2)", "(2, 2, 2)"]
  ];
  function features(input, expected, actual) {
    const fields = String(input).split(","), clean = fields.map(s => s.trim());
    const f = new Set();
    if (expected === "ValueError") {
      if (clean.some(s => !s)) f.add("blank");
      else if (clean.some(s => /^\d{10,}$/.test(s))) f.add("width");
      else if (clean.some(s => /\s/u.test(s))) f.add("space");
      else f.add("alphabet");
    } else {
      const tuple = expected.startsWith("(");
      f.add(tuple ? "summary" : "position");
      const nums = clean.map(Number);
      if (nums.includes(0)) f.add("zero");
      if (fields.some((s,i) => s !== clean[i])) f.add("space");
      if (actual === "None") f.add("absent");
      else if (actual === "ValueError") f.add("rejected");
      else if (tuple) {
        const parts = s => s.replace(/[()\s]/g, "").split(",");
        const a = parts(actual), e = parts(expected);
        if (a.length !== 3) f.add("shape");
        else a.forEach((v,i) => { if (v !== e[i]) f.add("column" + i); });
      } else {
        const max = Math.max(...nums);
        if (nums.indexOf(max) !== nums.lastIndexOf(max) && +actual === nums.lastIndexOf(max)+1) f.add("later");
        else if (+actual === +expected - 1) f.add("offset");
      }
    }
    return f;
  }
  const library = examples.map(([label,...args]) => [label, features(...args)]);
  function classify(attempt) {
    const {passed, reason, input, expected, actual} = attempt;
    if (passed) return "passed";
    const known = {syntax:"syntax", missing:"missing", timeout:"loop", output:"output", limit:"loop", unsupported:"general"};
    if (Object.hasOwn(known,reason)) return known[reason];
    const f = features(input, String(expected), String(actual));
    let label = "general", best = .50;
    for (const [kind, sample] of library) {
      const common = [...f].filter(x => sample.has(x)).length;
      const score = common / (sample.size + f.size - common);
      if (score > best) { best = score; label = kind; }
    }
    return label;
  }
  const fourWeeks = "零基础前四周学习路线.md";
  const g1Doc = "知识体系补全/G1.md";
  const g3Doc = "知识体系补全/G3.md";
  const m26Doc = "知识体系补全/M26.md";
  const p1cDoc = "知识体系补全/P1-c.md";
  const p3Doc = "知识体系补全/P3-native.md";
  const week24Hints = {
    snapshot: [fourWeeks, "第-2-周理解数据引用与运行成本", "先画出外层列表和每一行的指向。修改副本中的一行后，原表和副本其他行都不能跟着变。", "[[4]] * 2", "把两行改成独立的新列表，再给结果第一行追加 8 看看。"],
    counts: [fourWeeks, "第-2-周理解数据引用与运行成本", "从容量 1 开始，只有在容量严格小于 n 时才扩容。每次搬移的数量等于扩容前的容量。", "5", "当 n = 4 时容量已经装满，需要搬移第 5 次吗？"],
    brute_nonempty: [fourWeeks, "第-3-周从暴力解走到可解释的算法", "题目要求至少选一项。空列表抛出 ValueError，全负数时答案仍是其中最大的负数，不能用 0 兜底。", "[-3, -1, -2]", "列出全部非空连续段，哪一段的和最大？"],
    max_nonempty: [fourWeeks, "第-3-周从暴力解走到可解释的算法", "每读到一个数 v，判断是接在旧后缀后（ending + v）还是从 v 重新开始。ending 和 best 都从首项初始化。", "[2, -5, 4, 3]", "读到 4 时，ending 应该取哪一个值？"],
    equal_range: [fourWeeks, "第-4-周边界容器选择与测试", "两次二分都在 [lo, hi) 里查找。求下界时，lo 左边的数都 < x。求上界时，lo 左边的数都 <= x。列表里没有 x 时，两个边界都指向 x 的插入位置。只有插在末尾时，它们才都等于列表长度。", "[1, 2, 2, 2, 5], 2", "把 3 和 6 分别插入原列表，哪个会排在 5 前面？"],
    batch: [fourWeeks, "第-4-周边界容器选择与测试", "按三步检查：先检验容量/配额并抛出 ValueError；再服务最多 quota 张初始工单；然后按容量接收新工单，最后清空队列。", '["A", "B"], ["C", "D"], 2, 1', "如果把 quota 改成 0，队列里还能接进几张新工单？"],
    parse_minutes: [g1Doc, "第二次--校验与失败路径", "先按换行拆行（保留空末列），表头精确等于 'subject\\tminutes'。出错时抛出含准确物理行号 line N 的 ValueError（空文件或坏表头为 line 1，只有表头为 line 2）。", "'subject\\tminutes\\nMath\\t\\n'", "先 strip() 整行会不会把末尾的制表符删掉？"],
    parse_peaks: [g1Doc, "独立任务--学习时长汇总", "前两项仍统计全部记录的条数和总分钟数，字典里每个学科改为记录单次最大值 max(prev, minutes)，不要写成累加。", "'subject\\tminutes\\nMath\\t20\\nMath\\t5\\n'", "第二次读到较小的 5 时，总和与学科最大值各应怎么变？"],
    brute_routes: [g3Doc, "第-3-次不看示例独立验收", "只有一站 [[]] 时返回 (0, 1)；无法走到最后一站返回 (-1, 0)。遇到更短距离时重置步数和走法数，等长时累加走法数。", "[[1, 2, 3], [3], [3], []]", "多出直达边 0 → 3 后，原来的两条两步路线还能计入最短走法数吗？"],
    shortest_routes: [g3Doc, "第-3-次不看示例独立验收", "因为边严格指向更大编号，可按 0..n-1 顺序松弛。不要修改传入的 graph，更新最短距离时把 ways[v] 设为 ways[u]，等长时加上 ways[u]。", "[[2, 1], [4], [3, 4], [4], []]", "邻居顺序写成 [2, 1] 时，为什么按站点编号遍历仍然正确？"],
    summarize_activity: [m26Doc, "1-先看一行代表什么", "先把 '\\r\\n' 换成 '\\n'，若仍含 '\\r' 则抛出 ValueError。用 (reader, day) 去重，'?' 与 0 也算冲突；passed 里必须放整数 0/1 或 None，不能放布尔值。", "'reader\\tday\\tdone\\n01\\t1\\t0\\n01\\t1\\t?\\n'", "同一天先交 0 再交 '?' 应该合并还是整批拒绝？"],
    m26_pandas: [m26Doc, "3-一次比较两套目标", "read_csv 需设 dtype=str、keep_default_na=False、na_filter=False 以保留 '01' 与 '?'。去重后若仍有重复 (reader, day) 要抛出 ValueError，达标矩阵转回 Python int 0/1 或 None。", "'reader\\tday\\tdone\\n01\\t1\\t0\\n1\\t1\\t4\\n'", "不加 dtype=str 时，reader '01' 和 '1' 会变成什么？"],
    p1_c: [p1cDoc, "m01", "先判断总长度 9 <= n <= 16 再计算 n - 8，避免无符号下溢。失败时不要修改 id 或 *seats；main() 用 int 接 fgetc() 并在 EOF 后检查 ferror(stdin) 与残留半行。", "'BOOK K1 2\\nBOOK A 1'", "末尾少了换行符 LF 时，退出码和标准输出应该是什么？"],
    p3_cpp: [p3Doc, "m18", "先确认 argc == 2、单词总数 <= 64、栈峰值 <= 8、终态恰好 1 格。弹栈运算时先保存右操作数，再更新左操作数，避免删除元素后的悬空引用。", '"9 4 - 1 -"', "执行 9 4 - 1 - 时，第二次减法谁是被减数？"],
    p3_rust: [p3Doc, "m17", "按 ASCII 空白（含 \\x0b）切词，限制最多 64 个词、栈深最多 8 格。先 pop 右操作数 b 再 pop 左操作数 a，最后检查 stack.len() == 1；所有警告须消除。", '"9 4 1 - -"', "遇到 '9 4 1 - -' 时，两次 pop 的先后顺序对结果有什么影响？"]
  };
  let previousError;
  const enabled = () => document.querySelector("#lab-coach") && currentTab === "lab";
  window.addEventListener("lab-attempt", ({detail}) => {
    if (detail?.reason === "unsupported") return;
    const panel = document.querySelector("#lab-coach");
    if (!enabled() || !detail || !String(detail.code || "").trim()) return;
    const task = detail.task;
    if (Object.hasOwn(week24Hints, task)) {
      const [docPath, weekAnchor, baseHint, example, question] = week24Hints[task];
      const msg = String(detail.message || "");
      const hint = detail.passed ? "再自拟三组边界输入，指出其中一组能发现哪种常见错误。"
        : detail.reason === "syntax" ? notes.syntax[1]
        : detail.reason === "compile" ? "先修编译诊断里的第一个错误或警告（本课程开启了 -Werror / -D warnings）。"
        : detail.reason === "security" ? "沙箱禁止网络、子进程和工作目录外的文件读写。请只用本题规定的输入输出和标准库。"
        : detail.reason === "missing" ? notes.missing[1]
        : detail.reason === "timeout" || detail.reason === "limit" ? notes.loop[1]
        : detail.reason === "output" ? notes.output[1]
        : /修改了传入|替换了原列表/.test(msg) ? "题目要求保留原输入。先复制列表或用新列表保存结果，不要直接修改传入的参数。"
        : /共享列表/.test(msg) ? "外层 copy() 只复制了引用。对每一行再调用 row.copy() 或 list(row)，确保 [[4]] * 2 的两行互不共享。"
        : /缺少准确行号/.test(msg) ? "异常消息必须包含准确的物理行号 line N（例如 ValueError(f\"line {number}: ...\")），空文件或坏表头为 line 1，只有表头为 line 2。"
        : baseHint;
      const kind = detail.passed ? "passed" : detail.reason === "wrong" && /共享列表/.test(msg) ? "alias"
        : detail.reason === "wrong" && /修改了传入|替换了原列表/.test(msg) ? "mutation"
        : detail.reason === "wrong" && /缺少准确行号/.test(msg) ? "line" : detail.reason;
      const repeated = !detail.passed && previousError === task + kind;
      previousError = detail.passed ? null : task + kind;
      const ask = action("给我一条提示", () => {
        if (!enabled()) return;
        const read = action("回看对应讲义", () => loadDoc(docPath, false, weekAnchor), "text-link", "right");
        const variant = node("div", "coach-try");
        const different = example === detail.input && task === "counts" ? "4"
          : example === detail.input && task === "equal_range" ? "[1, 2, 2, 2, 5], 6"
          : example === detail.input && task === "batch" ? '["A"], ["A"], 1, 0'
          : example === detail.input && task === "parse_minutes" ? "'subject\\tminutes\\nMath\\t10\\nMath\\t25\\n'"
          : example === detail.input && task === "parse_peaks" ? "'subject\\tminutes\\nMath\\t5\\nMath\\t20\\n'"
          : example === detail.input && task === "brute_routes" ? "[[]]"
          : example === detail.input && task === "shortest_routes" ? "[[1], [], []]"
          : example === detail.input && task === "summarize_activity" ? "'reader\\tday\\tdone\\r01\\t1\\t1\\n'"
          : example === detail.input && task === "m26_pandas" ? "'reader\\tday\\tdone\\n01\\t1\\t0\\n01\\t1\\t?\\n'"
          : example === detail.input && task === "p1_c" ? "'BOOK K1 2\\n'"
          : example === detail.input && task === "p3_cpp" ? '"9 4 1 - -"'
          : example === detail.input && task === "p3_rust" ? '"9 4 - 1 -"'
          : example;
        variant.append(node("code", "", different), node("span", "", question),
          action("换这个输入", () => {
            firstLab.tryInput(different);
            const previous = "上一次输入 " + detail.input +
              (detail.expected ? "，预期 " + detail.expected + "，实际 " + detail.actual : "");
            panel.replaceChildren(node("small", "", previous), node("p", "", hint), read,
              node("p", "", question + " 先预测，再点「运行」或按回车。"),
              action("返回原题", () => firstLab.tryInput(detail.input), "text-link"));
          }, "text-link", "arrow"));
        panel.replaceChildren(node("strong", "", repeated ? "再试一个小例子" : "想一想"), node("p", "", hint), read, variant,
          action("收起提示", () => panel.replaceChildren(ask, notice), "text-link"));
        if (window.lessonTutor) read.after(action("追问本机助教", () => {
          const langMap = {p1_c: "C11", p3_cpp: "C++17", p3_rust: "Rust 2021", m26_pandas: "Python（NumPy / pandas）"};
          window.lessonTutor.open(firstLab.tutorExample(task) + "\n讲义提示：" + hint +
            "\n练习输入：" + example + "\n" + question, "hint", [], {lang: langMap[task] || "Python", path: docPath});
        }, "text-link"));
        practicePath.addTraceHint(read, task);
        window.dispatchEvent(new CustomEvent("lab-hint", {detail: {kind, task}}));
      }, "coach-action");
      const notice = node("small", "", "本机 AI 辅导 · 用规则与讲义提示推荐，可能判断有误。作答留在本页。");
      panel.replaceChildren(ask, notice);
      return;
    }
    const kind = classify(detail);
    const repeated = !detail.passed && previousError === task + kind;
    previousError = detail.passed ? null : task + kind;
    const contracts = {
      empty: "\n题目约定：逗号之间留空表示缺失，必须抛出 ValueError，不能当作 0。",
      digits: "\n题目约定：只接受半角 ASCII 数字 0–9，不接受全角数字、下划线或符号。",
      length: "\n题目约定：每一项去掉首尾空白后长度须在 1 到 9 之间（含前导零）。",
      space: "\n题目约定：每项两端允许空白，但数字内部不能出现空白字符。",
      zero: "\n题目约定：0 是一次有效记录，空项才表示缺失。",
      tie: "\n题目约定：并列最高值必须返回第一次出现的 1-based 位置，不能被后面相等的值覆盖。",
      index: "\n题目约定：位置从 1 开始计数（1-based），不是从 0 开始。",
    };
    const ask = action("给我一条提示", () => {
      if (!enabled()) return;
      const [anchor,hint,example,question] = notes[kind];
      const read = action("回看对应讲义", () => loadDoc(week, false, anchor), "text-link", "right");
      const variant = node("div","coach-try");
      const different = repeated && kind === "zero" ? "0" : example === detail.input ? (kind === "index" ? "2,4,9" : example + ",0") : example;
      variant.append(node("code","",JSON.stringify(different)),node("span","",question),
        action("换这个输入", () => {
          firstLab.tryInput(different);
          const previous = "上一次输入 " + JSON.stringify(detail.input) +
            (detail.expected ? "，预期 " + detail.expected + "，实际 " + detail.actual : "");
          panel.replaceChildren(node("small","",previous), node("p","",hint), read,
            node("p","",question + " 先预测，再点「运行」或按回车。"),
            action("返回原题", () => firstLab.tryInput(detail.input), "text-link"));
        }, "text-link","arrow"));
      panel.replaceChildren(node("strong","",repeated ? "再试一个小例子" : "想一想"), node("p","",hint), read, variant,
        action("收起提示", () => panel.replaceChildren(ask, notice), "text-link"));
      // Public exercise materials only. The editor, failed input and results stay in the lab.
      if (window.lessonTutor) read.after(action("追问本机助教", () => {
        const contract = contracts[kind] || "";
        window.lessonTutor.open(firstLab.tutorExample(task) + contract + "\n讲义提示：" + hint +
          "\n练习输入：" + JSON.stringify(example) + "\n" + question, "hint", [], {lang: "Python", path: week});
      }, "text-link"));
      practicePath.addTraceHint(read, task);
      window.dispatchEvent(new CustomEvent("lab-hint",{detail:{kind,task}}));
    }, "coach-action");
    const notice = node("small","","本机 AI 辅导 · 用相似错例推荐，可能判断有误。作答留在本页。");
    panel.replaceChildren(ask, notice);
  });
  document.addEventListener("input", event => {
    if (event.target.matches("#lab-code, #lab-input")) document.querySelector("#lab-coach")?.replaceChildren();
  });
})();
