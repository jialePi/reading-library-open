# 编辑器与 Shell 的可重复文本修改

**先预测**　脚本第一次把 `timeout=30` 改成 `timeout=45`。第二次运行没有差异，可能是已经改对了，也可能是整份文件都没有这个键。怎样区分？

本页对应 TOOL-EDIT。先看[引用与参数边界](../Shell与开发工具/引用展开与参数边界.md)和[文本记录与文件名边界](../Shell与开发工具/文本记录与文件名边界.md)。以下只处理虚构配置，不接触真实服务。

## 先定变更契约，再选工具

先写一份能判定成败的规则。这里只处理 ASCII 与 LF 换行的教学样本，注释以 `#` 起头，每个有效设置独占一行。目标键必须恰好出现一次，不能把注释当设置，也不自动改写空格、大小写或别的配置格式。

- 定位上下文、探索少量修改时，nano 的保存提示或 vi/vim 的普通与插入模式都可以帮助编辑。请先确认当前模式和目标文件。
- 要在多份同格式输入上重复操作，先构造候选文本，审查差异后再考虑落盘。正式配置格式需要对应的解析工具。

例如，`sed 's/^timeout=30$/timeout=45/' config` 默认向标准输出写预览。正则的首尾锚点能限制整行，却不能保证只有一行命中。若两行同为 `timeout=30`，它会改两次。`sed -i` 则会就地修改文件，且不同平台的选项语法有差异。先做纯文本比较更容易发现规则遗漏。

## Worked example：把唯一超时值从30改成45

先看一次预期差异。省略文件名和行号，只保留上下文。前导 `-` 表示旧行，`+` 表示新行。

```diff
 # retry policy
-timeout=30
+timeout=45
 retries=2
```

如果只搜索 `timeout=45` 这串字节，`# timeout=45` 也会被认成已达标。换成“先找出所有目标键，再检查唯一一行的值”，就能分清以下情况。

|输入中出现的行|应做的事|原因|
|---|---|---|
|`timeout=30`|生成候选，改成 45|恰好一行，符合预期旧值|
|`timeout=45`|返回原文|恰好一行，已经达标|
|仅有 `# timeout=45`|拒绝|注释不设置超时|
|`timeout=30` 和 `timeout=31`|拒绝|同名键出现两次|
|`timeout=30` 和 `timeout=45`|拒绝|新旧值并存，语义不明确|
|`timeout=31`|拒绝|原值发生了意外变化|

### 先在内存里试改

下面的 Python 片段只处理更小的语法子集。除空行与行首注释外，只接受 `timeout`、`retries` 两类由 ASCII 数字赋值的行。它不读写文件。先预测两次运行的状态，再把上表中的拒绝样本逐个传给 `plan`。

```python
import re

def plan(raw):
    if not raw.isascii() or b"\r" in raw or not raw.endswith(b"\n"):
        raise ValueError("expected ASCII lines ending in LF")
    lines = raw.split(b"\n")
    positions = []
    for i, line in enumerate(lines):
        if not line or line.startswith(b"#"):
            continue
        if not re.fullmatch(rb"(timeout|retries)=[0-9]+", line):
            raise ValueError("unexpected syntax")
        if line.startswith(b"timeout="):
            positions.append(i)
    if len(positions) != 1:
        raise ValueError("expected one timeout setting")
    i = positions[0]
    if lines[i] == b"timeout=45":
        return "unchanged", raw
    if lines[i] != b"timeout=30":
        raise ValueError("unexpected old value")
    lines[i] = b"timeout=45"
    return "changed", b"\n".join(lines)

original = b"# retry policy\ntimeout=30\nretries=2\n"
status, revised = plan(original)
print(status, plan(revised)[0])
assert revised == b"# retry policy\ntimeout=45\nretries=2\n"
assert plan(revised) == ("unchanged", revised)
```

预期打印 `changed unchanged`。再把 `b"# timeout=45\n"` 单独交给 `plan`，应得到 `ValueError`。同一个“没有改动”的结果，只有第一种才表示成功。

### 再核对发布范围

从 `knowledge-base` 目录运行 `python3 tools/check_repeatable_edit.py`。它在临时目录检查文件修改、拒绝和重复执行，拒绝符号链接。上面的纯函数可以用来单独推理行级规则。

真实改动还应审阅 `diff -u` 或 `git diff`，核对 `git diff --check` 和行为测试。源文件在预览后可能被别人改动，重新读取也无法代替并发协调。`os.replace` 只负责同一文件系统内的名称替换。硬链接、权限与其他元数据、断电持久性、服务是否重新加载以及回退副本，都需另设检查。

## 误区与练习

1. `sed`预览显示一处变化，足以保证 `sed -i`安全吗？
2. 为什么第二次执行不应再改变文件？
3. 有两行 `timeout=30`，应该默认都替换吗？
4. `diff`无输出就证明配置有效吗？

**通过标准**　能给出 changed、unchanged、拒绝三类输入，证明第二次执行不再改变字节，并在失败时保留原文。

<details>
<summary>核对重复运行与拒绝条件</summary>

1. 还要核对实际输入未变化、平台语法、匹配计数、备份与后续验证；并发改动时预览会过期。
2. 所需状态已达成；幂等脚本能安全地重复运行并识别“已满足”，但仍须区分其它异常状态。
3. 不能，契约要求唯一，重复可能是不同作用域或损坏，应拒绝并调查。
4. 不能。先查退出状态，成功且无差异才说明比较的文本相同。配置语法与服务行为还要另验。

</details>

来源实际范围：artifact38 《The Linux Command Line》PDF167–171（nano 与环境配置编辑）、175–180（vi 启动和模式）、337–340（`diff`与补丁）、340–351（`sed`等文本变换）。本页的守卫式 Python 编辑与原子替换是独立设计，不归称教材已有该脚本；其余映射书目未核实正文。`sed -i`跨平台差异未在本机 GNU/BSD 双环境实验，故示例只用标准输出预览。

2026-09-25运行[隔离编辑检查](../../tools/check_repeatable_edit.py)：预览候选、首次修改、再次不变、重复键拒绝和符号链接拒绝均通过。脚本只处理临时 ASCII LF 教学文件，不用于真实服务配置；没有验证并发写入、所有文件元数据、断电恢复或服务重新加载。

<!-- reading-path -->

---

[M27 · 第 3/4 讲](../../知识体系补全/30模块核心路线.md#m27)　·　[上一讲 · Linux 故障定位的进程文件服务日志链](Linux故障定位的进程文件服务日志链.md)　·　[下一讲 · 镜像容器卷与网络边界](镜像容器卷与网络边界.md)

<!-- /reading-path -->
