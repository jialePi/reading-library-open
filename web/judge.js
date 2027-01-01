"use strict";

// The editor never evaluates a submission or sends it to the reader server.
window.firstLab = (() => {
  const draftKey = "reading-library.lab.v1";
  const weeks = {
    W1: {
      label: "第 1 周",
      kicker: "第一周 · Python 练习",
      title: "学习时长统计器",
      file: "practice.py",
      lesson: "topics/Python 与数据科学/从输入到可验证的小程序.md",
      lessonAnchor: "第-3-次-独立验收",
      gradeAnchor: "判分与下一步",
      answer: "answers/study_minutes.md",
      answerAnchor: "独立任务与迁移题",
      rules: "用英文逗号分隔。每项去掉两端空白后，只能有 1–9 位半角数字。零和前导零有效，空项等非法输入要抛出 <code>ValueError</code>。",
      mode: "这里运行第一周的 Python 语法子集。初始代码还没写完，先点「运行」比较结果，再改代码。Ctrl 或 ⌘ 加回车也能运行。",
      tasks: ["summarize", "first_peak"],
      localCmd: t => "python3 knowledge-base/tools/check_week1_practice.py practice.py" + (t === "first_peak" ? " --peak" : ""),
      starter: [
        "def summarize(raw):",
        "    count = total = 0",
        '    for field in raw.split(","):',
        "        # 在这里补上输入检查",
        "        value = int(field.strip())",
        "        count += 1",
        "        total += value",
        "    # 试着再返回最大值",
        "    return count, total",
        "",
        "def first_peak(raw):",
        "    # 找出第一次达到最大值的位置",
        "    pass",
        ""
      ].join("\n")
    },
    W2: {
      label: "第 2 周",
      kicker: "第 2 周 · Python 练习",
      title: "引用快照与运行成本",
      file: "week2.py",
      lesson: "零基础前四周学习路线.md",
      lessonAnchor: "第-2-周理解数据引用与运行成本",
      gradeAnchor: "评分与复测",
      answer: "answers/week2.md",
      answerAnchor: "",
      rules: "<code>snapshot</code> 需复制外层和每一行，互不共享且保留原输入；<code>counts</code> 返回 <code>(单层次数, 双层次数, 扩容累计搬移数)</code>。",
      mode: "这里运行第 2 周的 Python 语法子集。初始代码故意留有浅拷贝与零搬移错误，先点「运行」比较结果，再改代码。Ctrl 或 ⌘ 加回车也能运行。",
      tasks: ["snapshot", "counts"],
      localCmd: () => "python3 knowledge-base/tools/check_practice.py 2 week2.py",
      starter: [
        "def snapshot(rows):",
        "    # 复制外层和每一行，确保互不共享",
        "    return rows.copy()",
        "",
        "def counts(n):",
        "    # 返回 (单层次数, 双层次数, 扩容累计搬移数)",
        "    return n, n * n, 0",
        ""
      ].join("\n")
    },
    W3: {
      label: "第 3 周",
      kicker: "第 3 周 · Python 练习",
      title: "最大非空连续段和",
      file: "week3.py",
      lesson: "零基础前四周学习路线.md",
      lessonAnchor: "第-3-周从暴力解走到可解释的算法",
      gradeAnchor: "评分与复测",
      answer: "answers/week3.md",
      answerAnchor: "",
      rules: "接收整数列表，返回至少含一项的连续子段最大和；空列表抛出 <code>ValueError</code>，且不得修改原列表。",
      mode: "这里运行第 3 周的 Python 语法子集。初始代码尚未完成，先点「运行」对照预期，再补上枚举与线性扫描实现。Ctrl 或 ⌘ 加回车也能运行。",
      tasks: ["brute_nonempty", "max_nonempty"],
      localCmd: () => "python3 knowledge-base/tools/check_practice.py 3 week3.py",
      starter: [
        "def brute_nonempty(values):",
        "    # 枚举所有非空连续子段，空列表抛出 ValueError",
        "    return 0",
        "",
        "def max_nonempty(values):",
        "    # 单次扫描求最大非空连续段和，空列表抛出 ValueError",
        "    pass",
        ""
      ].join("\n")
    },
    W4: {
      label: "第 4 周",
      kicker: "第 4 周 · Python 练习",
      title: "二分边界与工单队列",
      file: "week4.py",
      lesson: "零基础前四周学习路线.md",
      lessonAnchor: "第-4-周边界容器选择与测试",
      gradeAnchor: "评分与复测",
      answer: "answers/week4.md",
      answerAnchor: "",
      rules: "<code>equal_range</code> 在非降序列表上返回 <code>(首个 &gt;= x 下标, 首个 &gt; x 下标)</code>；<code>batch</code> 先服务最多 <code>quota</code> 张初始工单，再按容量接单，最后清空队列。违反容量或配额约定抛出 <code>ValueError</code>。",
      mode: "这里运行第 4 周的 Python 语法子集（支持 <code>from collections import deque</code>）。先点「运行」比较结果，再完善两个函数。Ctrl 或 ⌘ 加回车也能运行。",
      tasks: ["equal_range", "batch"],
      localCmd: () => "python3 knowledge-base/tools/check_practice.py 4 week4.py",
      starter: [
        "from collections import deque",
        "",
        "def equal_range(a, x):",
        "    # 用两次二分返回 (首个 >= x 的下标, 首个 > x 的下标)",
        "    return 0, 0",
        "",
        "def batch(initial, arrivals, capacity, quota):",
        "    # 先服务最多 quota 张，再按容量接单，最后清空队列",
        "    return initial + arrivals, []",
        ""
      ].join("\n")
    },
    G1: {
      label: "G1 表格",
      kicker: "G1 · 文件表格练习",
      title: "学习时长汇总与峰值",
      file: "g1_lab.py",
      lesson: "知识体系补全/G1.md",
      lessonAnchor: "独立任务--学习时长汇总",
      gradeAnchor: "如何过关",
      answer: "answers/G1.md",
      answerAnchor: "",
      rules: "输入为 UTF-8 TSV 文本（首行严格为 <code>subject\\tminutes</code>）。只接受 LF 或 CRLF，末行可无换行。出现单独的 CR 时报告该行。每行恰好两列，学科名去空白后非空且区分大小写；分钟数为 1–9 位半角数字（允许零和前导零）。格式错误或空表须抛出含 <code>line N</code> 的 <code>ValueError</code>。",
      mode: "先把 CRLF 换成 LF，再按 LF 分行，逐行检查剩余的 CR。下载的是两个函数 <code>g1_lab.py</code>，完整程序另存为 <code>g1.py</code>。",
      tasks: ["parse_minutes", "parse_peaks"],
      localCmd: () => "python3 knowledge-base/tools/check_g1_functions.py g1_lab.py",
      starter: [
        "def parse_minutes(text):",
        "    # 解析 subject\\tminutes，返回 (条数, 总分钟数, 按学科累加字典)",
        "    return 0, 0, {}",
        "",
        "def parse_peaks(text):",
        "    # 解析 subject\\tminutes，返回 (条数, 总分钟数, 按学科最大值字典)",
        "    return 0, 0, {}",
        ""
      ].join("\n")
    },
    G3: {
      label: "G3 图论",
      kicker: "G3 · 图与动态规划练习",
      title: "有向无环图最短路线数",
      file: "g3.py",
      lesson: "知识体系补全/G3.md",
      lessonAnchor: "第-3-次不看示例独立验收",
      gradeAnchor: "写一页能复算的说明",
      answer: "answers/G3.md",
      answerAnchor: "",
      rules: "<code>graph</code> 是至少一行的 DAG 邻接表，边严格指向更大编号。保留原图，返回整数二元组 <code>(最少步数, 最短走法数)</code>；不可达返回 <code>(-1, 0)</code>，单站返回 <code>(0, 1)</code>。",
      mode: "这里运行 G3 图论与动态规划练习。先点「运行」对照预期，再补齐暴力枚举与线性扫描实现。Ctrl 或 ⌘ 加回车也能运行。",
      tasks: ["brute_routes", "shortest_routes"],
      localCmd: () => "python3 knowledge-base/tools/check_g3.py g3.py",
      starter: [
        "def brute_routes(graph):",
        "    # 枚举所有路径，返回 (最少步数, 最短走法数)，不可达返回 (-1, 0)",
        "    return 0, 0",
        "",
        "def shortest_routes(graph):",
        "    # 按编号顺序扫描 DAG，返回 (最少步数, 最短走法数)",
        "    return 0, 0",
        ""
      ].join("\n")
    },
    M26: {
      label: "M26 数据",
      kicker: "M26 · 结业数据报告",
      title: "去重、缺失值与广播达标表",
      file: "m26_lab.py",
      lesson: "知识体系补全/M26.md",
      lessonAnchor: "2-发布一份能复算的报告",
      gradeAnchor: "4-用坏尾行检查旧报告",
      answer: "answers/M26.md",
      answerAnchor: "",
      rules: "表头严格为 <code>reader\\tday\\tdone</code>，拒绝单独的 <code>\\r</code>。按 <code>(reader, day)</code> 去重，相同重发只计一次，冲突（含 <code>?</code> 与 <code>0</code>）及格式错误均抛出 <code>ValueError</code>。达标格返回整数 <code>0</code>/<code>1</code> 或 <code>None</code>，不得用布尔值。",
      mode: "这里在浏览器用文本参数模拟 M26 核心汇总（支持浮点除法 <code>/</code>、<code>{**d}</code> 字典解包与字符串校验方法）。完整文件原子发布请用本机脚本复查。",
      tasks: ["summarize_activity"],
      localCmd: () => "python3 knowledge-base/examples/finals/m26/check.py my_m26.py",
      starter: [
        "GOALS = ((2, 10, 8), (5, 12, 6))",
        "",
        "def summarize_activity(text):",
        '    # 校验并去重 TSV，返回 {"rows": ..., "overall": ..., "passed": ...}',
        '    return {"rows": [], "overall": {}, "passed": []}',
        ""
      ].join("\n")
    },
    DATA: {
      label: "M26 pandas",
      kicker: "M26 · NumPy / pandas 复算",
      title: "用 pandas 与 NumPy 汇总与广播",
      file: "m26_pandas.py",
      engine: "sandbox",
      lesson: "知识体系补全/M26.md",
      lessonAnchor: "3-一次比较两套目标",
      gradeAnchor: "4-用坏尾行检查旧报告",
      answer: "answers/M26.md",
      answerAnchor: "",
      rules: "需连接本机隔离沙箱（<code>python3 lab_sandbox.py --serve</code>）。用 <code>pandas</code> 与 <code>NumPy</code> 复算 M26：<code>read_csv</code> 保留字符串编号与 <code>?</code>，拒绝单独 <code>\\r</code> 与同键冲突，达标表返回 Python 整数 <code>0</code>/<code>1</code> 或 <code>None</code>。",
      mode: "本题运行在可选的本机隔离沙箱（限制内存、CPU、输出，禁用网络、子进程与目录外文件访问）。未连接沙箱时不会写入错题或成绩。",
      tasks: ["m26_pandas"],
      localCmd: () => "python3 knowledge-base/examples/finals/m26/compare.py",
      starter: [
        "import io",
        "import re",
        "import numpy as np",
        "import pandas as pd",
        "",
        "GOALS = np.array([[[2, 10, 8]], [[5, 12, 6]]])",
        "",
        "def summarize_with_pandas(text):",
        '    # 用 pandas/NumPy 校验、去重并广播，返回 {"rows": ..., "overall": ..., "passed": ...}',
        '    return {"rows": [], "overall": {}, "passed": []}',
        ""
      ].join("\n")
    },
    P1C: {
      label: "P1 C11",
      kicker: "P1 · C11 隔离沙箱",
      title: "BOOK 消息解析与管道批处理",
      file: "parser.c",
      engine: "sandbox",
      lesson: "知识体系补全/P1-c.md",
      lessonAnchor: "m01",
      gradeAnchor: "m13",
      answer: "answers/P1-c.md",
      answerAnchor: "",
      rules: "需连接本机隔离沙箱。以 <code>cc -std=c11 -Wall -Wextra -Werror -pedantic</code> 严格编译，验证 110 个 M01 字节区间与 15 组 M13 管道输入。失败时保留旧输出参数，管道错误退出 2 且标准输出为空。",
      mode: "本题在可选的本机隔离沙箱内编译并运行 C11 程序（无网络、限内存与时限）。未连接沙箱时不会写入错题或成绩。",
      tasks: ["p1_c"],
      localCmd: () => "python3 knowledge-base/tools/check_p1_c.py parser.c",
      starter: [
        "#include <stdio.h>",
        "#include <string.h>",
        "",
        "int parse_book(const unsigned char *data, size_t n, char id[9], int *seats)",
        "{",
        "    (void)data; (void)n; (void)id; (void)seats;",
        "    return 0;",
        "}",
        "",
        "int main(void)",
        "{",
        "    return 2;",
        "}",
        ""
      ].join("\n")
    },
    P3CPP: {
      label: "P3 C++17",
      kicker: "P3 · C++17 隔离沙箱",
      title: "整数栈机 · 值与生存期",
      file: "stack.cpp",
      engine: "sandbox",
      lesson: "知识体系补全/P3-native.md",
      lessonAnchor: "m18",
      gradeAnchor: "m18",
      answer: "answers/P3-native.md",
      answerAnchor: "m18",
      rules: "需连接本机隔离沙箱。以 <code>c++ -std=c++17 -Wall -Wextra -Werror -pedantic</code> 编译。单参数最多 64 词（0–9、+、-），栈峰最多 8，终态恰好 1 格；非法输入退出 2 且标准输出为空。",
      mode: "本题在可选的本机隔离沙箱内编译并运行 C++17 程序（无网络、限内存与时限）。未连接沙箱时不会写入错题或成绩。",
      tasks: ["p3_cpp"],
      localCmd: () => "python3 knowledge-base/tools/check_p3_native.py stack.cpp",
      starter: [
        "#include <iostream>",
        "#include <sstream>",
        "#include <string>",
        "#include <vector>",
        "",
        "int main(int argc, char** argv)",
        "{",
        "    (void)argc; (void)argv;",
        "    return 2;",
        "}",
        ""
      ].join("\n")
    },
    P3RS: {
      label: "P3 Rust",
      kicker: "P3 · Rust 2021 隔离沙箱",
      title: "整数栈机 · 借用与 Result",
      file: "stack.rs",
      engine: "sandbox",
      lesson: "知识体系补全/P3-native.md",
      lessonAnchor: "m17",
      gradeAnchor: "m17",
      answer: "answers/P3-native.md",
      answerAnchor: "m17",
      rules: "需连接本机隔离沙箱。以 <code>rustc --edition=2021 -D warnings</code> 编译。用 ASCII 空白（含 <code>\\x0b</code>）切分最多 64 词，栈峰最多 8，终态恰好 1 格；非法输入退出 2 且标准输出为空。",
      mode: "本题在可选的本机隔离沙箱内编译并运行 Rust 2021 程序（无网络、限内存与时限）。未连接沙箱时不会写入错题或成绩。",
      tasks: ["p3_rust"],
      localCmd: () => "python3 knowledge-base/tools/check_p3_native.py stack.rs",
      starter: [
        "use std::env;",
        "",
        "fn main() {",
        "    let _args: Vec<String> = env::args().collect();",
        "    std::process::exit(2);",
        "}",
        ""
      ].join("\n")
    }
  };
  const practice = {
    summarize: {
      week: "W1", title: "统计时长", sig: "summarize(raw)",
      goal: "返回 (条数, 总分钟数, 最大值)。",
      sample: "10, 0, 25", value: "(3, 35, 25)", total: 24, nextTask: "first_peak",
      presets: [["含零","10, 0, 25"],["空项","10,,25"],["并列","8,3,8"],["空行",""]]
    },
    first_peak: {
      week: "W1", title: "首次最大值", sig: "first_peak(raw)",
      goal: "返回最大值第一次出现的位置，从 1 开始。",
      sample: "2, 9, 9", value: "2", total: 24,
      presets: [["含零","10, 0, 25"],["空项","10,,25"],["并列","8,3,8"],["空行",""]]
    },
    snapshot: {
      week: "W2", title: "逐行快照", sig: "snapshot(rows)",
      goal: "返回内容相同且互不共享行引用的新列表。",
      sample: "[[1], [2, 3]]", value: "[[1], [2, 3]]", total: 6, nextTask: "counts",
      presets: [["常规","[[1], [2, 3]]"],["共用行","[[4]] * 2"],["空行","[[]] * 3"],["空表","[]"]]
    },
    counts: {
      week: "W2", title: "执行与搬移次数", sig: "counts(n)",
      goal: "返回 (单层次数, 双层次数, 扩容累计搬移数)。",
      sample: "5", value: "(5, 25, 7)", total: 13,
      presets: [["n = 0","0"],["n = 4","4"],["n = 5","5"],["n = 17","17"]]
    },
    brute_nonempty: {
      week: "W3", title: "暴力枚举", sig: "brute_nonempty(values)",
      goal: "枚举所有非空连续段，返回最大和；空列表抛出 ValueError。",
      sample: "[2, -5, 4, 3]", value: "7", total: 366, nextTask: "max_nonempty",
      presets: [["正负混合","[2, -5, 4, 3]"],["全负数","[-3, -1, -2]"],["单元素","[-5]"],["空列表","[]"]]
    },
    max_nonempty: {
      week: "W3", title: "线性扫描", sig: "max_nonempty(values)",
      goal: "单次扫描求最大非空连续段和；空列表抛出 ValueError。",
      sample: "[-3, -1, -2]", value: "-1", total: 366,
      presets: [["正负混合","[2, -5, 4, 3]"],["全负数","[-3, -1, -2]"],["单元素","[-5]"],["空列表","[]"]]
    },
    equal_range: {
      week: "W4", title: "二分边界", sig: "equal_range(a, x)",
      goal: "返回 (第一个 >= x 的下标, 第一个 > x 的下标)。",
      sample: "[1, 2, 2, 2, 5], 2", value: "(1, 4)", total: 336, nextTask: "batch",
      presets: [["重复命中","[1, 2, 2, 2, 5], 2"],["未命中","[1, 2, 2, 2, 5], 3"],["超出末尾","[1, 2, 2, 2, 5], 6"],["空表","[], 7"]]
    },
    batch: {
      week: "W4", title: "工单队列", sig: "batch(initial, arrivals, capacity, quota)",
      goal: "先服务最多 quota 张初始工单，再按容量接收并清空，返回 (服务列表, 拒绝列表)。",
      sample: '["A", "B"], ["C", "D"], 2, 1', value: "(['A', 'B', 'C'], ['D'])", total: 183,
      presets: [["常规接单",'["A", "B"], ["C", "D"], 2, 1'],["配额为零",'["A"], ["A"], 1, 0'],["初始超容",'["A", "B"], ["C"], 1, 1'],["无效容量","[], [], 0, 1"]]
    },
    parse_minutes: {
      week: "G1", title: "按学科累加", sig: "parse_minutes(text)",
      goal: "校验 TSV 并返回 (记录数, 总分钟数, 学科总时长字典)；错误须含 line N。",
      sample: "'subject\\tminutes\\nMath\\t20\\n'", value: "(1, 20, {'Math': 20})", total: 23, nextTask: "parse_peaks",
      presets: [
        ["单条记录", "'subject\\tminutes\\nMath\\t20\\n'"],
        ["同名累加", "'subject\\tminutes\\nMath\\t10\\nMath\\t25\\nReading\\t0\\n'"],
        ["空末列", "'subject\\tminutes\\nMath\\t\\n'"],
        ["坏表头", "'topic\\tminutes\\nMath\\t5\\n'"]
      ]
    },
    parse_peaks: {
      week: "G1", title: "按学科取峰值", sig: "parse_peaks(text)",
      goal: "校验 TSV 并返回 (记录数, 总分钟数, 学科单次最大值字典)；错误须含 line N。",
      sample: "'subject\\tminutes\\nMath\\t20\\nMath\\t5\\n'", value: "(2, 25, {'Math': 20})", total: 25,
      presets: [
        ["取最大值", "'subject\\tminutes\\nMath\\t20\\nMath\\t5\\n'"],
        ["前小后大", "'subject\\tminutes\\nMath\\t5\\nMath\\t20\\n'"],
        ["零值记录", "'subject\\tminutes\\nReading\\t0\\n'"],
        ["只有表头", "'subject\\tminutes\\n'"]
      ]
    },
    brute_routes: {
      week: "G3", title: "暴力枚举路线", sig: "brute_routes(graph)",
      goal: "枚举所有路径，返回 (最少步数, 最短走法数)；不可达返回 (-1, 0)。",
      sample: "[[1, 2], [3], [3], []]", value: "(2, 2)", total: 1100, nextTask: "shortest_routes",
      presets: [
        ["四站菱形", "[[1, 2], [3], [3], []]"],
        ["单站起点", "[[]]"],
        ["不可达", "[[], []]"],
        ["含直达边", "[[1, 2, 3], [3], [3], []]"]
      ]
    },
    shortest_routes: {
      week: "G3", title: "线性 DP 路线", sig: "shortest_routes(graph)",
      goal: "用 O(n + m) 统计返回 (最少步数, 最短走法数)；保留原图。",
      sample: "[[2, 1], [4], [3, 4], [4], []]", value: "(2, 2)", total: 1100,
      presets: [
        ["乱序邻居", "[[2, 1], [4], [3, 4], [4], []]"],
        ["四站菱形", "[[1, 2], [3], [3], []]"],
        ["单站起点", "[[]]"],
        ["不可达", "[[1], [], []]"]
      ]
    },
    summarize_activity: {
      week: "M26", title: "去重与广播报告", sig: "summarize_activity(text)",
      goal: "校验并按 (reader, day) 去重，返回含 rows、overall、passed 的字典。",
      sample: "'reader\\tday\\tdone\\n01\\t1\\t0\\n'",
      value: "{'rows': [{'reader': '01', 'seen': 1, 'known': 1, 'total': 0, 'mean': 0.0}], 'overall': {'seen': 1, 'known': 1, 'total': 0, 'mean': 0.0}, 'passed': [[[0, None, None]], [[0, None, None]]]}",
      total: 18,
      presets: [
        ["单条零值", "'reader\\tday\\tdone\\n01\\t1\\t0\\n'"],
        ["重发去重", "'reader\\tday\\tdone\\n01\\t1\\t4\\n01\\t1\\t4\\n01\\t2\\t?\\n'"],
        ["同键冲突", "'reader\\tday\\tdone\\n01\\t1\\t0\\n01\\t1\\t?\\n'"],
        ["独立回车", "'reader\\tday\\tdone\\r01\\t1\\t1\\n'"]
      ]
    },
    m26_pandas: {
      week: "DATA", title: "pandas / NumPy 复算", sig: "summarize_with_pandas(text)",
      goal: "用 pandas 校验去重并配合 NumPy 广播生成达标表。",
      sample: "'reader\\tday\\tdone\\n01\\t1\\t0\\n'",
      value: "{'rows': [{'reader': '01', 'seen': 1, 'known': 1, 'total': 0, 'mean': 0.0}], 'overall': {'seen': 1, 'known': 1, 'total': 0, 'mean': 0.0}, 'passed': [[[0, None, None]], [[0, None, None]]]}",
      total: 18,
      presets: [
        ["单条零值", "'reader\\tday\\tdone\\n01\\t1\\t0\\n'"],
        ["区分01与1", "'reader\\tday\\tdone\\n01\\t1\\t0\\n1\\t1\\t4\\n'"],
        ["同键冲突", "'reader\\tday\\tdone\\n01\\t1\\t0\\n01\\t1\\t?\\n'"],
        ["独立回车", "'reader\\tday\\tdone\\r01\\t1\\t1\\n'"]
      ]
    },
    p1_c: {
      week: "P1C", title: "BOOK 解析与批处理", sig: "parse_book(...) + main()",
      goal: "验证 110 个字节区间与 15 组管道输入；运行输入框按 stdin 传给 ./book。",
      sample: "'BOOK K1 2\\nBOOK A 1\\n'", value: "exit 0, stdout b'OK 2 3\\n'", total: 125,
      presets: [
        ["合法两条", "'BOOK K1 2\\nBOOK A 1\\n'"],
        ["截断尾行", "'BOOK K1 2\\nBOOK A 1'"],
        ["CRLF 拒绝", "'BOOK A 1\\r\\n'"],
        ["空输入", "''"]
      ]
    },
    p3_cpp: {
      week: "P3CPP", title: "C++17 整数栈机", sig: "main(argc, argv)",
      goal: "接收一个命令行参数，用 0-9/+/- 模拟栈机求值（80 组用例）。",
      sample: '"9 4 - 1 -"', value: "exit 0, stdout b'4\\n'", total: 80,
      presets: [
        ["顺序减法", '"9 4 - 1 -"'],
        ["垂直制表", '"9\\v4\\r1 - -"'],
        ["栈下溢", '"3 +"'],
        ["多余参数", '["1", "2"]']
      ]
    },
    p3_rust: {
      week: "P3RS", title: "Rust 2021 整数栈机", sig: "fn main()",
      goal: "接收一个命令行参数，用借用切片与 Result 求值（80 组用例）。",
      sample: '"9 4 1 - -"', value: "exit 0, stdout b'6\\n'", total: 80,
      presets: [
        ["右结合减", '"9 4 1 - -"'],
        ["含换行", '"\\t0\\n1 -"'],
        ["非法词", '"1 1 + ?"'],
        ["多余参数", '["1", "2"]']
      ]
    }
  };
  const labels = {
    wrong:"对照返回值", missing:"找不到函数", syntax:"检查语法", runtime:"运行出错",
    compile:"编译失败", security:"沙箱已拦截",
    unsupported:"超出本课语法范围", unavailable:"练习器暂时不可用",
    timeout:"运行超时", limit:"达到资源上限", output:"输出过多"
  };
  function defaultDraft(w) {
    return {code: weeks[w].starter, input: practice[weeks[w].tasks[0]].sample};
  }
  const drafts = Object.fromEntries(Object.keys(weeks).map(id => [id, defaultDraft(id)]));
  const taskInputs = {};
  const touched = new Set();
  const sandbox = {port: 8766, token: "", caps: null, preferPython: false};
  let week = "W1", task = "summarize";
  let current = null, observed = null, edited = false, storage = "memory";
  const notes = {
    memory: "刷新前请下载",
    saved: "已保留代码和输入",
    changed: "本机草稿已更新。本页暂停保存，代码和输入仍在本页。请先下载需要保留的代码。",
    invalid: "无法读取本机草稿，原副本未改动。本页代码请先下载。",
    read: "无法访问本机草稿。刷新前请下载代码。",
    write: "保存失败，请下载代码。",
    remove: "已停止保存，但未能删除本机草稿。请检查浏览器设置后重试。"
  };

  function readDrafts(raw) {
    let data;
    try { data = JSON.parse(raw); } catch { return null; }
    if (data?.version !== 1 || !data.items || typeof data.items !== "object" || Array.isArray(data.items))
      return null;
    const entries = Object.entries(data.items);
    if (!entries.length) return null;
    const clean = {};
    for (const [id, saved] of entries) {
      if (!/^(?:W[1-4]|G[13]|M26|DATA|P1C|P3CPP|P3RS)$/.test(id) || typeof saved?.code !== "string" || saved.code.length > 12000 ||
          typeof saved.input !== "string" || saved.input.length > 512) return null;
      clean[id] = {code: saved.code, input: saved.input};
    }
    return clean;
  }
  // A storage event can arrive while a different exercise is open. Preserve
  // this tab's work even after a successful save, until the user chooses a copy.
  function receive(raw) {
    observed = raw;
    const saved = readDrafts(raw);
    if (raw === null) {
      storage = "memory";
      touched.clear();
    } else if (!saved) storage = "invalid";
    else if (edited) storage = "changed";
    else {
      storage = "saved";
      touched.clear();
      for (const [id, copy] of Object.entries(saved)) {
        drafts[id] = copy;
        touched.add(id);
      }
      current?.restore();
      return;
    }
    current?.storageNote();
  }
  function refresh() {
    try {
      const raw = localStorage.getItem(draftKey);
      if (raw !== observed) receive(raw);
    } catch {
      observed = undefined;
      storage = "read";
      current?.storageNote();
    }
  }
  refresh();
  window.addEventListener("storage", event => {
    if (event.key === draftKey || event.key === null) refresh();
  });

  // Both the lesson and the self-test use a fresh worker. Editing
  // while a job is in progress cancels it and discards any queued reply.
  function startAttempt(submission, callback) {
    let worker, timer, active = true;
    function cancel() {
      active = false;
      clearTimeout(timer);
      worker?.terminate();
    }
    function finish(data) {
      if (!active) return;
      cancel();
      callback(data);
    }
    function failed(reason, actual, message) {
      finish({passed:false, reason, actual, expected:"", line:0, stdout:"", message});
    }
    const unavailable = () => failed("unavailable","WorkerError","未收到练习线程的结果。请先保留代码，再重试或改用本机 Python。");
    try {
      worker = new Worker("/judge-worker.js");
      worker.onerror = worker.onmessageerror = unavailable;
      worker.onmessage = event => finish(event.data);
      timer = setTimeout(() => failed("timeout","Timeout","运行超过 3 秒，已停止。请检查循环或递归。"),3000);
      worker.postMessage(submission);
    } catch { queueMicrotask(unavailable); }
    return cancel;
  }
  function runPrint(code, callback) {
    return startAttempt({task:"print",mode:"run",code,input:""}, callback);
  }
  function sandboxUrl(path) {
    return "http://127.0.0.1:" + sandbox.port + path;
  }
  function startSandboxAttempt(submission, callback) {
    if (!sandbox.caps || !sandbox.token) {
      queueMicrotask(() => callback({
        passed: false, reason: "unavailable", actual: "SandboxDisconnected", expected: "",
        line: 0, stdout: "", diagnostics: "",
        message: "未连接本机沙箱。请展开下方「连接本机沙箱」面板并启动 lab_sandbox.py --serve，或下载后用本机脚本复查。"
      }));
      return () => {};
    }
    const controller = new AbortController();
    let active = true;
    const timer = setTimeout(() => {
      controller.abort();
      if (!active) return;
      active = false;
      callback({passed:false, reason:"timeout", actual:"Timeout", expected:"", line:0, stdout:"", diagnostics:"", message:"沙箱运行超过 25 秒，已取消。"});
    }, 25000);
    fetch(sandboxUrl("/api/grade"), {
      method: "POST",
      headers: {"Content-Type": "application/json", "X-Lab-Token": sandbox.token},
      credentials: "omit", referrerPolicy: "no-referrer", cache: "no-store", redirect: "error",
      signal: controller.signal,
      body: JSON.stringify(submission)
    }).then(async resp => {
      const data = await resp.json().catch(() => null);
      if (!active) return;
      active = false;
      clearTimeout(timer);
      if (!resp.ok || !data || typeof data.passed !== "boolean") {
        callback({passed:false, reason:"unavailable", actual:"SandboxError", expected:"", line:0, stdout:"", diagnostics:"",
          message: (data?.error || ("沙箱返回 HTTP " + resp.status)) + "。请检查连接或改用本机命令复查。"});
        return;
      }
      callback(data);
    }).catch(() => {
      if (!active) return;
      active = false;
      clearTimeout(timer);
      callback({passed:false, reason:"unavailable", actual:"SandboxOffline", expected:"", line:0, stdout:"", diagnostics:"",
        message:"无法联系本机沙箱。请确认 python3 lab_sandbox.py --serve 仍在运行。"});
    });
    return () => { active = false; clearTimeout(timer); controller.abort(); };
  }

  let printDraft = "";
  function mountPrint(prose) {
    const answer = [...prose.querySelectorAll("details > summary")].find(
      el => el.textContent.trim() === "对照程序与顺序")?.parentElement;
    if (!answer || prose.querySelector("#print-code")) return;
    const box = node("section","print-lab");
    const label = node("label","","写下你的三行程序");
    label.htmlFor = "print-code";
    const code = node("textarea"), output = node("pre"), status = node("div");
    const run = action("运行", execute, "primary");
    const swap = action("交换后两行", exchange, "text-link");
    const bar = node("div","print-buttons");
    bar.append(run, swap);
    Object.assign(code, {id:"print-code", rows:3, maxLength:12000, spellcheck:false,
      autocapitalize:"off", autocomplete:"off", value:printDraft});
    run.id = "print-run";
    swap.id = "print-swap";
    status.id = "print-feedback";
    status.setAttribute("role","status");
    output.id = "print-output";
    output.setAttribute("aria-label","程序输出");
    output.tabIndex = 0;
    box.append(label,code,bar,output,status);
    answer.before(box);

    let stop;
    const rows = () => code.value.trimEnd().split("\n");
    function edit() {
      stop?.();
      run.disabled = false;
      output.hidden = true;
      output.textContent = "";
      status.textContent = "这里运行本课的 Python 语法，刷新后会清空。";
      delete status.dataset.ok;
      printDraft = code.value;
      swap.disabled = rows().length !== 3 || rows().some(s => !s.trim());
    }
    function exchange() {
      const [a,b,c] = rows();
      code.value = [a,c,b].join("\n");
      edit();
      status.textContent = "已交换。先预测显示顺序，再点「运行」。";
    }
    function execute() {
      if (!code.value.trim()) {
        status.textContent = "先试着写一行 print，再运行看看。";
        code.focus();
        return;
      }
      status.textContent = "正在本机运行…";
      run.disabled = true;
      stop = runPrint(code.value, data => {
        if (!box.isConnected) return;
        run.disabled = false;
        output.textContent = data.stdout;
        output.hidden = !data.stdout;
        if (data.reason === "unavailable") delete status.dataset.ok;
        else status.dataset.ok = "false";
        if (!data.passed) {
          const where = data.line ? "第 " + data.line + " 行 · " : "";
          status.textContent = where + labels[data.reason] + "。" + data.message;
          return;
        }
        const shown = data.stdout.replace(/\n$/, "").split("\n").map(s => s.trim().replace(/\s+/g, " "));
        const matches = (i,pattern) => pattern.test(shown[i] || "");
        const first = matches(0,/^早上 ?10 ?分钟$/);
        const noon = i => matches(i,/^中午 ?0 ?分钟$/);
        const night = i => matches(i,/^晚上 ?25 ?分钟$/);
        if (!data.stdout) status.textContent = "没有显示文字。检查是否写了 print 和成对的括号。";
        else if (!first) status.textContent = "第 1 行输出和早上的记录不同。对照上面的例子检查时间和分钟数。";
        else if (shown.length !== 3 || rows().length !== 3)
          status.textContent = "现在显示了 " + shown.length + " 行。请分三行写，每行用一次 print。";
        else if (noon(1) && night(2)) {
          status.dataset.ok = "true";
          status.textContent = "三条记录都对，顺序是早上、中午、晚上。试着交换后两行再运行。";
        } else if (night(1) && noon(2)) {
          status.dataset.ok = "true";
          status.textContent = "现在按早上、晚上、中午的顺序显示。第二行先执行，第三行后执行。";
        } else status.textContent = "核对第 " + (noon(1) ? 3 : 2) + " 行输出。检查这条记录的时间和分钟数。";
      });
    }
    code.oninput = edit;
    code.onkeydown = e => {
      if (e.key === "Enter" && (e.ctrlKey || e.metaKey) && !e.isComposing) {
        e.preventDefault();
        run.click();
      }
    };
    edit();
  }

  function applySelection(request) {
    if (typeof request !== "string") return;
    if (Object.hasOwn(practice, request)) {
      task = request;
      week = practice[request].week;
    } else if (Object.hasOwn(weeks, request)) {
      week = request;
      if (!weeks[week].tasks.includes(task)) task = weeks[week].tasks[0];
    }
  }

  function open(request) {
    current?.stop();
    applySelection(request);
    const root = document.getElementById("content");
    root.className = "dashboard lab-page";
    root.innerHTML = `
      <div class="lab-intro">
        <div><div class="lab-kicker" id="lab-kicker"></div><h1 id="lab-title"></h1></div>
        <button class="text-link" id="lab-lesson">回看本周讲义</button>
      </div>
      <div class="lab-weeks" role="group" aria-label="选择周次或关卡">
        ${Object.entries(weeks).map(([id, w]) => `<button data-week="${id}">${w.label}</button>`).join("")}
      </div>
      <div class="lab-tabs" role="group" aria-label="选择自测函数"></div>
      <p id="lab-goal"></p>
      <p class="lab-rules" id="lab-rules"></p>
      <div class="lab-desk">
        <section class="lab-editor">
          <div class="lab-bar">
            <label for="lab-code" id="lab-file">practice.py</label>
            <button id="lab-indent" title="在光标处插入四个空格">缩进</button>
            <button id="lab-download">下载代码</button>
            <button id="lab-g1-help" hidden>复查函数与完整程序</button>
          </div>
          <div class="lab-source">
            <div id="lab-lines" aria-hidden="true"></div>
            <textarea id="lab-code" rows="14" wrap="off" maxlength="12000" spellcheck="false"
              autocapitalize="off" autocorrect="off" autocomplete="off" aria-describedby="lab-mode"></textarea>
          </div>
          <div class="lab-save">
            <label><input type="checkbox" id="lab-keep"> 在此浏览器保留草稿</label>
            <span id="lab-memory" role="status"></span>
            <div id="lab-conflict" hidden>
              <button id="lab-load" class="text-link">载入本机草稿</button>
              <button id="lab-replace" class="text-link">用本页替换本机草稿</button>
              <button id="lab-remove" class="text-link">重试删除</button>
            </div>
          </div>
        </section>
        <section class="lab-check surface">
          <label for="lab-input">测试输入</label>
          <input type="text" id="lab-input" placeholder="空行" maxlength="512" autocomplete="off" autocapitalize="off" spellcheck="false">
          <div class="lab-presets" aria-label="试一组输入"></div>
          <div class="lab-controls">
            <button id="lab-run" class="primary">运行</button>
            <button id="lab-test">自测 24 组</button>
          </div>
          <div id="lab-result" role="status" aria-live="polite"></div>
          <div id="lab-coach"></div>
        </section>
      </div>
      <p id="lab-mode"></p>
      <details class="lab-sandbox" id="lab-sandbox">
        <summary>可选：连接本机隔离沙箱（完整 Python / NumPy / pandas / C11 / C++17 / Rust）</summary>
        <p>默认只用浏览器离线子集。需要完整 Python、NumPy/pandas、C11、C++17 或 Rust 时，在本机终端运行下面命令，再把一次性口令填入此处（口令仅留内存，不会写入浏览器存储）：</p>
        <pre tabindex="0">python3 lab_sandbox.py --serve</pre>
        <div class="lab-sandbox-grid">
          <label>端口（127.0.0.1）<input type="number" id="lab-sandbox-port" min="1024" max="65535" step="1" value="${sandbox.port}"></label>
          <label>会话口令<input type="password" id="lab-sandbox-token" autocomplete="off" placeholder="粘贴终端打印的口令"></label>
          <button type="button" id="lab-sandbox-connect">连接本机沙箱</button>
          <button type="button" id="lab-sandbox-disconnect" hidden>断开连接</button>
        </div>
        <label class="lab-sandbox-opt"><input type="checkbox" id="lab-sandbox-prefer-py"> Python 题优先用本机完整解释器</label>
        <p id="lab-sandbox-status" role="status">未连接本机沙箱。离线练习仍可正常使用。</p>
      </details>
      <details class="lab-more">
        <summary>支持哪些写法？怎样用本机 Python 复查？</summary>
        <p>支持整数、字符串、列表、元组、函数、条件、循环、基本推导式、简单异常和常用操作，如 <code>strip</code>、<code>split</code>、<code>isascii</code>、<code>isdecimal</code>、<code>int</code>、<code>repr</code>、<code>enumerate</code>、<code>sum</code>、<code>max</code> 与 <code>print</code>。第 1 周把一行文本放进输入框；第 2–4 周输入 Python 参数字面量（如 <code>[[4]] * 2</code> 或 <code>[1, 2, 2, 5], 2</code>）。</p>
        <p>用 <code>best is None</code> 判断还没记录最大值，用 <code>best is not None</code> 判断已经记录过。试试先写 <code>best = 0</code>，再运行 <code>print(best is None, not best)</code>，看看为什么不能把零当成缺失值。比较整数、文本或元组的值请用 <code>==</code> 或 <code>!=</code>。</p>
        <p>关键字参数（keyword argument）可以写明参数的用途。试试 <code>for (i, n) in enumerate([8, 5], start=1): print(i, n)</code>。每一对值会拆给序号 <code>i</code> 和数字 <code>n</code>，第一行应为 <code>1 8</code>。把 <code>start=1</code> 去掉再试一次。位置参数要写在关键字参数前面，同一个参数只赋值一次。</p>
        <p>自测要求无效输入抛出 <code>ValueError</code>。可以写 <code>raise ValueError("分钟格式错误")</code>。如果自己写的函数 <code>invalid()</code> 返回这个异常对象，要写 <code>raise invalid()</code>。漏掉括号会把函数本身交给 <code>raise</code>，引发 <code>TypeError</code>。</p>
        <p>查找时，<code>for</code> 和 <code>while</code> 正常结束会执行循环后的 <code>else</code>，遇到 <code>break</code> 就跳过它。<code>try</code> 正常执行完才进入它的 <code>else</code>。可以写多个 <code>except</code> 分支、用 <code>except (TypeError, ValueError)</code> 捕获两类异常，或在处理时单写 <code>raise</code> 重新抛出原异常。含 <code>finally</code> 或 <code>except … as</code> 的写法请用本机 Python 复查。</p>
        <p>查看中间结果时，可以写 <code>print(f"合计 {sum(values)} 分钟")</code>。用 <code>{{</code> 和 <code>}}</code> 打印花括号。练习器支持简单表达式、<code>!s</code> 和 <code>!r</code>，复杂格式请用本机 Python 复查。</p>
        <p>切片 <code>values[::2]</code> 从第一项开始每隔一项取一次，<code>values[::-1]</code> 按倒序取值。试试 <code>[10, 0, 25][::-1]</code>，原列表的顺序会保留。</p>
        <p>下标赋值（item assignment）会改动原列表。写下 <code>a = [3, 7]</code>，下一行写 <code>a[0], a[1] = a[1], a[0]</code>，再用 <code>print(a)</code> 检查是否得到 <code>[7, 3]</code>。试着用 <code>a[-1] += 1</code> 修改末项。切片赋值请用本机 Python 复查。</p>
        <p><code>range(3)</code> 可以重复遍历，也能取长度，但不能追加元素。<code>map</code>、<code>enumerate</code> 和生成器表达式 <code>(int(x) for x in fields)</code> 只能遍历一次，不能直接取长度。要先求和再求最大值，可以用 <code>[int(x) for x in fields]</code> 保存列表。</p>
        <p>先写 <code>it = iter([0, 3])</code> 创建迭代器（iterator），再运行 <code>print(next(it), list(it), next(it, None))</code>。每次读取都会向前走，结果应为 <code>0 [3] None</code>。读完后若直接调用 <code>next(it)</code>，会抛出 <code>StopIteration</code>。</p>
        <p>推导式（comprehension）的循环和筛选从左到右执行。试试 <code>print([n for row in [[0, 2], [3]] for n in row if n if 6 // n == 3])</code>。第一道筛选跳过了零，所以不会除以零。先预测结果，再把两道筛选交换顺序试试。</p>
        <p>用 <code>bool</code> 检查真假。<code>bool("0")</code> 为真，因为文本非空。<code>bool(0)</code> 为假，因为它是数字零。</p>
        <p>要并排读两组数据，试试 <code>print(list(zip([1, 2], [5, 8])))</code>。默认读到较短的一组结束。去掉数字 8，再给 <code>zip</code> 加上 <code>strict=True</code>，观察长度不同时会发生什么。<code>list(map(max, [1, 9], [2, 7]))</code> 则逐对取较大值，得到 <code>[2, 9]</code>。</p>
        <p>列表支持 <code>copy</code>、<code>clear</code>、<code>reverse</code>、<code>extend</code>、<code>pop</code>、<code>insert</code> 和 <code>sort</code>；内置函数新增 <code>sorted</code>、<code>reversed</code> 和 <code>filter</code>。<code>copy()</code> 会返回新列表，<code>sort()</code> 原地排序而 <code>sorted()</code> 返回新列表。试试 <code>print(sorted([(2, "b"), (1, "a")], reverse=True))</code>，再用 <code>list(reversed([10, 0, 25]))</code> 和 <code>list(filter(None, [0, 1, "", "0"]))</code> 核对结果。<code>for x in 1, 2:</code> 这类元组遍历也已支持。</p>
        <p>现在支持嵌套函数（nested function）、默认参数（default parameter）以及 <code>//=</code>、<code>%=</code>。默认参数在执行 <code>def</code> 时计算一次，因此可变默认值会在多次调用间共享；辅助函数可以读取外层函数的参数和变量。</p>
        <p>安全导入子集支持 <code>from collections import deque</code> 与 <code>from itertools import product</code>（可选 <code>as</code> 别名）。<code>deque</code> 支持 <code>append</code>、<code>appendleft</code>、<code>pop</code>、<code>popleft</code>、<code>extend</code>、<code>extendleft</code>、<code>rotate</code>，适合第 4 周队列练习；<code>product</code> 可用于小规模暴力对照。其他模块导入仍需在本机 Python 中运行。</p>
        <p>支持字典（<code>dict</code>）和集合（<code>set</code>）的字面量、推导式与常用操作，如 <code>get</code>、<code>items</code>、<code>setdefault</code>、<code>update</code>、<code>add</code>、<code>discard</code> 以及 <code>|</code>、<code>&amp;</code>、<code>-</code>。试试 <code>totals = {}; totals["Math"] = totals.get("Math", 0) + 15; print(totals)</code>，以及 <code>{"a", "b"} - {"b"}</code>。列表、字典、集合和 <code>deque</code> 不能作为字典键或集合元素。</p>
        <p>支持浮点数（<code>float</code>）、真除法 <code>/</code> 与 <code>/=</code>、幂运算 <code>**</code> 与 <code>**=</code>、<code>round()</code>（遵循银行家舍入）以及字典解包 <code>{**d}</code>。字符串新增 <code>lstrip</code>、<code>rstrip</code>、<code>removesuffix</code>、<code>removeprefix</code>、<code>startswith</code>、<code>endswith</code>、<code>splitlines</code>、<code>replace</code> 和 <code>lower</code>（<code>str.upper</code> 暂不支持）。G1、G3、M26 在浏览器里以文本或邻接表参数练习核心逻辑，完整文件读写与原子发布请用下列本机命令复查。</p>
        <p>每次点击都在新的后台线程里解释执行。没有文件、网络或浏览器对象接口。限制为 12000 字符代码、512 字符输入、4096 字符打印，另有执行步数、数据量和 3 秒上限。整数绝对值不超过 2⁵³−1。没有启用草稿时，刷新或关闭页面会清空代码。</p>
        <p>本课练习器不包含完整 Python 语法或全部 Unicode 行为。下载对应周次或关卡的脚本到仓库根目录，使用 Python 3.11 或更高版本复查。只运行自己信任的代码。</p>
        <pre tabindex="0">python3 knowledge-base/tools/check_week1_practice.py practice.py
python3 knowledge-base/tools/check_week1_practice.py practice.py --peak
python3 knowledge-base/tools/check_practice.py 2 week2.py
python3 knowledge-base/tools/check_practice.py 3 week3.py
python3 knowledge-base/tools/check_practice.py 4 week4.py
# G1 下载原稿，先复查两个函数
python3 knowledge-base/tools/check_g1_functions.py g1_lab.py
# G1 补齐文件入口后，另验完整程序
python3 knowledge-base/tools/check_g1.py g1.py
python3 knowledge-base/tools/check_g1.py g1.py --challenge
python3 knowledge-base/tools/check_g3.py g3.py
python3 knowledge-base/examples/finals/m26/check.py my_m26.py
python3 knowledge-base/examples/finals/m26/compare.py
python3 knowledge-base/tools/check_p1_c.py parser.c
python3 knowledge-base/tools/check_p3_native.py stack.cpp
python3 knowledge-base/tools/check_p3_native.py stack.rs</pre>
      </details>
      <div class="lab-links">
        <button class="text-link" id="lab-grade">判分与下一步</button>
        <button class="text-link" id="lab-answer">核对独立参考答案</button>
      </div>`;
    const get = id => root.querySelector("#lab-" + id);
    const code = get("code"), input = get("input"), lines = get("lines"), keep = get("keep");
    const result = get("result"), coach = get("coach"), run = get("run"), test = get("test");
    const weekButtons = [...root.querySelectorAll(".lab-weeks [data-week]")];
    const tabBar = root.querySelector(".lab-tabs");
    const presetBar = root.querySelector(".lab-presets");
    let cancel;

    get("lesson").onclick = () => {
      const w = weeks[week];
      loadDoc(w.lesson, false, w.lessonAnchor);
    };
    get("grade").onclick = () => {
      const w = weeks[week];
      loadDoc(w.lesson, false, w.gradeAnchor);
    };
    get("answer").onclick = () => {
      const w = weeks[week];
      loadDoc(w.answer, false, w.answerAnchor || undefined);
    };
    get("g1-help").onclick = () => loadDoc(weeks.G1.lesson, false, "从浏览器下载到本机复查");
    get("download").onclick = () => {
      const url = URL.createObjectURL(new Blob([code.value],{type:"text/plain;charset=utf-8"}));
      const link = document.createElement("a");
      link.href = url;
      link.download = weeks[week].file;
      link.click();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
    };

    function stop() {
      cancel?.();
      cancel = null;
      run.disabled = test.disabled = false;
    }
    function clearResult() {
      stop();
      coach.replaceChildren();
      result.removeAttribute("data-ok");
      result.textContent = week === "W1"
        ? "「运行」检查上面这一行。「自测」依次检查 7 组合法、17 组非法输入，遇错即停。"
        : "「运行」检查上面这组参数。「自测」依次检查 " + practice[task].total + " 组固定用例，遇错即停。";
    }
    function countLines() {
      lines.textContent = code.value.split("\n").map((_,i) => i+1).join("\n");
      lines.style.height = code.offsetHeight + "px";
      lines.scrollTop = code.scrollTop;
    }
    function storageNote() {
      if (!code.isConnected) return;
      keep.checked = storage === "saved";
      keep.disabled = storage === "changed" || storage === "invalid";
      get("memory").textContent = notes[storage];
      get("conflict").hidden = !keep.disabled && storage !== "remove";
      get("load").hidden = storage !== "changed";
      get("replace").hidden = storage === "remove";
      get("remove").hidden = storage !== "remove";
    }
    function edit() {
      clearResult();
      countLines();
      drafts[week] = {code:code.value, input:input.value};
      if (week !== "W1") taskInputs[task] = input.value;
      touched.add(week);
      edited = true;
      if (storage === "saved") persist("save");
    }
    function persist(mode) {
      try {
        // Check again after a confirmation dialog or a delayed storage event.
        const raw = localStorage.getItem(draftKey);
        // After an initial read failure, one explicit opt-in is enough if
        // storage is now empty. Never auto-save over a recovered copy.
        const emptyRetry = mode === "save" && storage === "read" && raw === null;
        if (raw !== observed && !emptyRetry) return receive(raw);
        if (mode === "load") {
          edited = false;
          return receive(raw);
        }
        edited = true;
        if (mode === "remove") {
          localStorage.removeItem(draftKey);
          window.dispatchEvent(new CustomEvent("progress-local-change", {detail: {key: draftKey}}));
          observed = null;
          storage = "memory";
        } else {
          touched.add(week);
          const items = {};
          for (const id of touched) items[id] = drafts[id];
          const value = JSON.stringify({version:1, items});
          localStorage.setItem(draftKey, value);
          window.dispatchEvent(new CustomEvent("progress-local-change", {detail: {key: draftKey}}));
          observed = value;
          storage = "saved";
        }
      } catch {
        if (mode === "load") observed = undefined;
        storage = mode === "remove" ? "remove" : mode === "load" ? "read" : "write";
      }
      storageNote();
    }
    function renderWeekChrome() {
      const w = weeks[week];
      get("kicker").textContent = w.kicker;
      get("title").textContent = w.title;
      get("file").textContent = w.file;
      get("rules").innerHTML = w.rules;
      get("mode").innerHTML = w.mode;
      get("g1-help").hidden = week !== "G1";
      input.placeholder = week === "W1" ? "空行" : practice[task].sample;
      for (const btn of weekButtons) btn.setAttribute("aria-pressed", String(btn.dataset.week === week));
      tabBar.replaceChildren(...w.tasks.map((name, i) => {
        const btn = action((i + 1) + "　" + practice[name].title, () => selectTask(name));
        btn.dataset.method = name;
        return btn;
      }));
    }
    function renderTaskChrome() {
      const spec = practice[task];
      for (const tab of tabBar.querySelectorAll("[data-method]")) {
        tab.setAttribute("aria-pressed", String(tab.dataset.method === task));
      }
      get("goal").replaceChildren(node("code","",spec.sig), "　"+spec.goal+"例如 ",
        node("code","",spec.sample), " 应返回 ",node("code","",spec.value),"。");
      test.textContent = "自测 " + spec.total + " 组";
      presetBar.replaceChildren(...spec.presets.map(([name,raw]) => action(name, () => tryInput(raw))));
    }
    function restore() {
      if (!code.isConnected) return;
      renderWeekChrome();
      code.value = drafts[week].code;
      input.value = drafts[week].input;
      renderTaskChrome();
      countLines();
      storageNote();
      clearResult();
    }
    keep.onchange = () => {
      edited = true;
      persist(keep.checked ? "save" : "remove");
    };
    get("load").onclick = () => {
      if (window.confirm("载入本机草稿会替换本页的代码和输入。继续吗？")) persist("load");
    };
    get("replace").onclick = () => {
      if (window.confirm("用本页的代码和输入覆盖本机草稿，并继续在此浏览器保存吗？")) persist("save");
    };
    get("remove").onclick = () => persist("remove");
    code.oninput = input.oninput = edit;
    code.onscroll = () => { lines.scrollTop = code.scrollTop; };
    const resize = new ResizeObserver(countLines);
    resize.observe(code);
    function insert(s) {
      if (code.value.length - (code.selectionEnd-code.selectionStart) + s.length > code.maxLength) return;
      code.setRangeText(s, code.selectionStart, code.selectionEnd, "end");
      code.focus();
      code.dispatchEvent(new Event("input",{bubbles:true}));
    }
    get("indent").onclick = () => insert("    ");
    code.onkeydown = e => {
      if (e.key !== "Enter" || e.isComposing) return;
      if (e.ctrlKey || e.metaKey) { e.preventDefault(); run.click(); return; }
      const row = code.value.slice(0, code.selectionStart).split("\n").at(-1);
      const spaces = row.match(/^ */)[0] + (row.trimEnd().endsWith(":") ? "    " : "");
      if (spaces) { e.preventDefault(); insert("\n"+spaces); }
    };
    input.onkeydown = e => { if (e.key === "Enter" && !e.isComposing) run.click(); };
    function tryInput(s) {
      if (typeof s !== "string" || s.length > 512) return;
      input.value = s;
      input.dispatchEvent(new Event("input",{bubbles:true}));
      input.focus();
    }
    function selectWeek(nextWeek, nextTask) {
      if (!Object.hasOwn(weeks, nextWeek)) return;
      const targetTask = nextTask && weeks[nextWeek].tasks.includes(nextTask) ? nextTask : weeks[nextWeek].tasks[0];
      if (nextWeek === week) { selectTask(targetTask); return; }
      week = nextWeek;
      task = targetTask;
      renderWeekChrome();
      code.value = drafts[week].code;
      input.value = week === "W1" ? drafts[week].input : (taskInputs[task] ?? drafts[week].input);
      renderTaskChrome();
      countLines();
      clearResult();
    }
    function selectTask(name) {
      if (!Object.hasOwn(practice,name)) return;
      const spec = practice[name];
      if (spec.week !== week) { selectWeek(spec.week, name); return; }
      const prev = task;
      if (week !== "W1" && prev !== name) taskInputs[prev] = input.value;
      task = name;
      if (week === "W1") {
        if (prev !== task && input.value === practice[prev].sample) {
          input.value = spec.sample;
          edit();
        }
      } else if (prev !== task) {
        input.value = taskInputs[task] ?? spec.sample;
        drafts[week] = {code: code.value, input: input.value};
      }
      renderTaskChrome();
      clearResult();
    }
    for (const btn of weekButtons) btn.onclick = () => selectWeek(btn.dataset.week);

    function display(data, mode) {
      const spec = practice[task];
      result.replaceChildren();
      if (data.reason === "unavailable") delete result.dataset.ok;
      else result.dataset.ok = String(data.passed);
      const title = data.passed ? (mode === "test" ? spec.total + " 组全部通过" : "这一组通过了") :
        (mode === "test" && data.running ? "第 " + (data.passedCount+1) + " 组未通过" : labels[data.reason]);
      result.append(node("strong","",title));
      if (data.running && (!data.passed || mode === "run")) {
        const dl = node("dl");
        const shownInput = week === "W1" ? JSON.stringify(data.input) : data.input;
        for (const [name,value] of [["输入",shownInput],["预期",data.expected],["实际",data.actual]]) {
          dl.append(node("dt","",name),node("dd","",value));
        }
        result.append(dl);
      }
      if (data.message) result.append(node("p","",data.message));
      if (data.passed && mode === "test") {
        result.append(node("p","", week === "W1"
          ? "再自拟六组输入，说明其中一个能发现什么错误。"
          : "再自拟三组输入并先写预期，说明其中一组能发现什么错误。"));
        if (spec.nextTask) {
          result.append(action("继续练" + practice[spec.nextTask].title, () => selectTask(spec.nextTask), "text-link", "arrow"));
        }
      }
      const location = data.reason === "wrong" ? "最后执行到第 " : "查看第 ";
      if (data.line) result.append(action(location + data.line + " 行", () => {
        const rows = code.value.split("\n"), i = data.line - 1;
        const start = rows.slice(0,i).join("\n").length + (i ? 1 : 0);
        code.focus();
        code.setSelectionRange(start,start+(rows[i]?.length || 0));
        code.scrollTop = Math.max(0,(i-3)*parseFloat(getComputedStyle(code).lineHeight));
      },"text-link"));
      if (mode === "test" && data.running && !data.passed)
        result.append(action("用这组输入重试",() => tryInput(data.input),"text-link"));
      if (!data.passed && data.running && data.reason === "wrong") practicePath.compare(result,task,data.input);
      if (data.stdout) {
        const logs = node("details");
        logs.append(node("summary","","查看打印输出"),node("pre","",data.stdout));
        result.append(logs);
      }
      if (data.diagnostics) {
        const diag = node("details");
        diag.open = data.reason === "compile";
        diag.append(node("summary","","查看编译诊断"),node("pre","",data.diagnostics));
        result.append(diag);
      }
    }
    const sandboxPanel = get("sandbox");
    const sPort = get("sandbox-port"), sToken = get("sandbox-token");
    const sConnect = get("sandbox-connect"), sDisconnect = get("sandbox-disconnect");
    const sPreferPy = get("sandbox-prefer-py"), sStatus = get("sandbox-status");
    function renderSandboxStatus(note = "") {
      const connected = Boolean(sandbox.caps && sandbox.token);
      sDisconnect.hidden = !connected;
      sPreferPy.checked = sandbox.preferPython;
      if (note) { sStatus.textContent = note; return; }
      if (!connected) {
        sStatus.textContent = "未连接本机沙箱。离线练习仍可正常使用。";
        return;
      }
      const tags = [
        sandbox.caps.python ? "Python" : "",
        sandbox.caps.numpy_pandas ? "NumPy/pandas" : "",
        sandbox.caps.c11 ? "C11" : "",
        sandbox.caps.cpp17 ? "C++17" : "",
        sandbox.caps.rust2021 ? "Rust" : ""
      ].filter(Boolean);
      sStatus.textContent = "已连接 · 127.0.0.1:" + sandbox.port + "（" + tags.join(" / ") + "）";
    }
    sPreferPy.onchange = () => { sandbox.preferPython = sPreferPy.checked; };
    sDisconnect.onclick = () => {
      stop();
      sandbox.token = "";
      sandbox.caps = null;
      sandbox.preferPython = false;
      sToken.value = "";
      renderSandboxStatus("已断开本机沙箱连接。");
    };
    sConnect.onclick = async () => {
      const port = Number(sPort.value);
      const token = sToken.value.trim();
      if (!Number.isInteger(port) || port < 1024 || port > 65535) {
        renderSandboxStatus("请输入 1024–65535 之间的本机端口。");
        return;
      }
      if (!token) {
        renderSandboxStatus("请先粘贴终端打印的会话口令。");
        return;
      }
      sConnect.disabled = true;
      renderSandboxStatus("正在连接本机沙箱…");
      try {
        const resp = await fetch("http://127.0.0.1:" + port + "/api/capabilities", {
          headers: {"X-Lab-Token": token},
          credentials: "omit", referrerPolicy: "no-referrer", cache: "no-store", redirect: "error"
        });
        const data = await resp.json().catch(() => null);
        if (!resp.ok || !data?.python) {
          sandbox.caps = null;
          sandbox.token = "";
          renderSandboxStatus("连接被拒绝（HTTP " + resp.status + "）。请核对端口、口令与允许的 Origin。");
          return;
        }
        sandbox.port = port;
        sandbox.token = token;
        sandbox.caps = data;
        sToken.value = "";
        renderSandboxStatus();
      } catch {
        sandbox.caps = null;
        sandbox.token = "";
        renderSandboxStatus("无法连接 127.0.0.1:" + port + "。请确认 python3 lab_sandbox.py --serve 正在运行。");
      } finally {
        sConnect.disabled = false;
      }
    };
    renderSandboxStatus();

    function openSandboxPanel() {
      sandboxPanel.open = true;
      sandboxPanel.scrollIntoView({block: "nearest"});
      sToken.focus();
    }
    function check(mode) {
      clearResult();
      const submission = {code:code.value,input:input.value,task,mode};
      if (!submission.code.trim()) {
        result.textContent = "先在编辑器写出 " + practice[task].sig + "，再运行。";
        code.focus();
        return;
      }
      const isSandboxOnly = weeks[week].engine === "sandbox";
      const useSandbox = isSandboxOnly || (Boolean(sandbox.caps && sandbox.token) && sandbox.preferPython);
      result.textContent = useSandbox ? "正在本机隔离沙箱运行…" : "正在本机运行…";
      run.disabled = test.disabled = true;
      function finish(data) {
        stop();
        if (!result.isConnected) return;
        display(data,mode);
        if (!useSandbox && (!data.passed || mode === "run")) {
          window.lessonLab?.replay(result, code, data);
        }
        const {trace, traceTruncated, ...outcome} = data;
        // A thread or sandbox connectivity failure says nothing about the code.
        // Do not record a failed first attempt, schedule a review or suggest a coding mistake.
        if (data.reason !== "unavailable")
          window.dispatchEvent(new CustomEvent("lab-attempt",{detail:{...submission,...outcome}}));
        if (data.reason === "unsupported" || data.reason === "unavailable") {
          const reason = data.reason === "unavailable" ? "本次没有判题结果" : "当前练习器无法判断这段写法";
          const guide = isSandboxOnly ? "，不计入错题或成绩。连接本机隔离沙箱或下载后用本机命令复查。"
            : "，不计入错题或成绩。下载后用本机 Python 3.11+ 复查，或连接本机隔离沙箱。";
          coach.append(node("p", "", reason + guide),
            node("code", "", weeks[week].localCmd(task)),
            action("打开沙箱设置", openSandboxPanel),
            action("下载原稿", () => get("download").click()));
          return;
        }
      }
      cancel = useSandbox ? startSandboxAttempt(submission, finish) : startAttempt({...submission, trace:true}, finish);
    }
    run.onclick = () => check("run");
    test.onclick = () => check("test");
    current = {stop() { stop(); resize.disconnect(); },restore,storageNote,selectWeek,selectTask,tryInput};
    restore();
  }

  // The course example and contract are fixed. Never read the active editor or expected output.
  function tutorExample(name) {
    const spec = practice[name];
    return spec.title + "。" + spec.goal + "\n讲义示例输入：" + spec.sample;
  }
  return {
    open, mountPrint, runPrint, tutorExample,
    lessonAttempt: startAttempt,
    close() { current?.stop(); current = null; },
    lessonSpec(name) {
      const task = practice[name];
      const blocks = weeks[task.week].starter.split("\n\n");
      const fn = blocks.find(block => block.startsWith("def " + name + "("));
      const starter = (name === "batch" ? blocks[0] + "\n\n" : "") + fn.trimEnd() + "\n";
      return {...task, starter};
    },
    taskTitle: name => practice[name].title,
    selectWeek: (w, t) => current?.selectWeek(w, t),
    selectTask: name => current?.selectTask(name),
    tryInput: s => current?.tryInput(s)
  };
})();
