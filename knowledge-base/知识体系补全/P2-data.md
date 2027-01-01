# P2 数据练习 · 保留更正前的阅读报告

[返回 P2 项目](P2.md) · [验收与复测](验收与复测.md)

以下是独立设计的小型合成数据实验。它连接两项能力，先判断一行能否入库，再保证一批更正失败后仍能复算旧报告。两节都做完也只计补练，保留各模块的结业要求。使用 Python 3.11 或更新版本，所有命令从仓库根目录运行。

## M26

**计划页数是输入，实际分钟是标签。** 尚未提交的标签用 `NA` 表示，实际用了零分钟则写 `0`。若把两者合并，已知标签的均值会变。先预测下面程序的分母和结果。把代码存为 `demo.py`，运行 `python3 demo.py`。

```python
minutes = [9, 0, None]
known = [m for m in minutes if m is not None]
print(len(known), sum(known) / len(known) if known else None)
```

**独立练习**　在根目录的 `data.py` 中写 `clean(text)`。参数是已解码的 UTF-8 文本。下面代码给出测试字符串，`\t` 是制表符，`\n` 是换行。

```python
raw = ("session_id\treader_id\tsplit\tpages\tminutes\n"
       "S01\tR01\ttrain\t3\t9\n"
       "S02\tR01\ttrain\t2\t0\n"
       "S03\tR02\tvalid\t1\tNA\n"
       "S04\tR03\ttest\t4\t12\n")
print(raw)
```

- 采用简单 TSV，每条记录一行，首行列名和顺序如上。接受 LF 或 CRLF，末行可无换行。至少一行数据。空行、列数不符和额外空格均拒绝。无引号转义。
- 此练习的会话、读者编号分别为大写 S、R 后接两位 ASCII 数字。会话编号唯一。读者可以有多次会话，但只能属于 `train`、`valid`、`test` 中同一个分组，以免同一读者跨组。
- 页数 1–1000，分钟 0–1440。两者使用 ASCII 十进制整数，除单个 0 外无前导零。只有分钟允许 `NA`。
- 成功时按原顺序返回五元组组成的列表。前三列是字符串，后两列是整数，`NA` 转为 `None`。任意违规抛出 `ValueError`，不返回部分记录。

**改题与判分**　单独算出每组的总行数、标签已知数和平均分钟。全缺失时保留组名、均值记为 `None`。用一行坏尾记录验证整批拒绝，另测跨组读者、零分钟和上界。若零分钟消失，先比较 `if m` 与 `if m is not None`。若跨组未被发现，画出会话唯一键和读者分组表。

[核对 M26](../answers/P2-data.md#m26) · [回到 M26](30模块核心路线.md#m26)

## M16

**更正一批数据时，把复制和改动放进同一事务。** 每代（generation）保存完整快照，已经发布的代次只读。用 `(gen, session_id)` 确定一条记录，另存行序。更正中的旧值是一项前提，若实际值已经变化，应拒绝这批过时的更正。

先把下面例子存为 `demo.py`。第一个更新成功，但第二步失败。预测离开 `with` 后还剩多少分钟，再运行检查。注意异常必须离开事务块才能触发自动回滚。

```python
import sqlite3

db = sqlite3.connect(":memory:")
db.execute("CREATE TABLE demo(minutes INTEGER)")
with db:
    db.execute("INSERT INTO demo VALUES (9)")
try:
    with db:
        db.execute("UPDATE demo SET minutes=10")
        raise ValueError("bad next row")
except ValueError:
    print(db.execute("SELECT minutes FROM demo").fetchone()[0])
db.close()
```

**独立练习**　继续在 `data.py` 中实现以下接口。调用者传入默认设置的 `sqlite3.connect(...)` 连接，入口处没有未提交事务。主键和数据必须持久化，函数不要关闭连接。

|接口|要求|
|---|---|
|`init(db, rows)`|在空库中用 `clean` 的结果建第 1 代并提交。|
|`snapshot(db, gen)`|按原行序返回指定代的五元组列表。该正整数代号不存在时抛出 `ValueError`。|
|`revise(db, text)`|在最新代上应用整批更正，成功提交后返回新代号，每次加 1。|

更正 TSV 沿用前述文件规则，表头依次为 `session_id`、`old_minutes`、`new_minutes`。每个会话在一批中最多出现一次。新旧分钟只接受上述范围内不同的整数，不能用 `NA`。未知会话、原标签缺失、旧值不匹配或格式错误均抛出 `ValueError`。失败后无未提交事务，不发布半份报告，不消耗代号。连接关闭后重开仍能重现全部已提交版本。

**改题与判分**　从上面四行数据开始，先尝试同时把 S01 从 9 改到 6、S04 从 11 改到 15，记录失败前后的状态。然后把 11 修正为 12 再试，重新计算两代的训练均值和测试标签。再提交一次相同更正，解释为什么不应产生新代。要通过，须能重开数据库复算，并说明训练标签更正与封存测试标签更正对模型评估的不同影响。若旧报告改变，先查更新条件有没有指定代号。若坏尾行留下数据，检查提交位置和异常传播。

**两节一起自测**　只在本机运行自己信任的作答。固定用例检查接口和数据行为，分组报告、推理与变式由自己复核。按[四项评分](验收与复测.md#四项评分)分别记录证据。出现跨组、错误分母或部分发布，先修正再换一组数据独立复测。

```sh
python3 knowledge-base/tools/check_p2_data.py data.py
```

[核对 M16](../answers/P2-data.md#m16) · [回到 M16](30模块核心路线.md#m16) · [继续 P2 项目](P2.md)
