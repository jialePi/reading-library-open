# P2 数据练习 · 参考实现

[独立题](../知识体系补全/P2-data.md) · [P2 项目](../知识体系补全/P2.md)

## M26

示例的已知标签为 9 和 0，分母是 2，均值为 4.5。若按真假值过滤，分母会错误地缩成 1。若把未知标签当零填充，分母又会膨胀成 3。

|分组|行数|标签已知数|平均分钟|
|---|---:|---:|---:|
|train|2|2|4.5|
|valid|1|0|None|
|test|1|1|12|

同一个读者可贡献多次会话，这里每行权重相同。若研究问题改成“每位读者的平均水平”，就要先按读者汇总。会话编号查重和读者跨组检查使用两份不同的记录。

[重做 M26](../知识体系补全/P2-data.md#m26)

## M16

第一批的 S04 实际为 12，与预期的 11 不同。异常离开事务块，复制的行和 S01 的改动一起回滚，仍只有第 1 代。修正后才生成第 2 代。此时训练均值为 `(6 + 0) / 2 = 3`，测试标签为 15。第 1 代仍为 4.5 和 12。重放相同补丁时 S01 不再为 9，更新行数是 0，整批拒绝。

训练标签变化后重新拟合依赖它们的模型，重算受影响的验证结果，记录选择规则和版本。封存测试标签单独更正时，可以用冻结的原预测复算指标。不能拿更正后的测试分数反向选模型。此例的验证组没有有效标签，不能据它比较候选模型。

**完整代码**　另存为 `reference_data.py`，运行 `python3 knowledge-base/tools/check_p2_data.py reference_data.py`。参考实现只处理小型合成报告。每次复制全部记录，空间随版本数线性增长。

```python
import re

HEADER = "session_id\treader_id\tsplit\tpages\tminutes"
PATCH = "session_id\told_minutes\tnew_minutes"


def records(text, header):
    text = text.replace("\r\n", "\n")
    lines = text.removesuffix("\n").split("\n")
    if len(lines) < 2 or lines[0] != header:
        raise ValueError("header or empty data")
    seen = set()
    for line in lines[1:]:
        fields = line.split("\t")
        sid = fields[0]
        if len(fields) != len(header.split("\t")) or not re.fullmatch("S[0-9]{2}", sid):
            raise ValueError("fields or session")
        if sid in seen:
            raise ValueError("duplicate session")
        seen.add(sid)
        yield fields


def number(token, low, high):
    if not re.fullmatch(r"0|[1-9][0-9]{0,3}", token):
        raise ValueError("bad integer")
    value = int(token)
    if not low <= value <= high:
        raise ValueError("out of range")
    return value


def clean(text):
    groups = {}
    rows = []
    for sid, rid, split, pages, minutes in records(text, HEADER):
        if not re.fullmatch("R[0-9]{2}", rid) or split not in {"train", "valid", "test"}:
            raise ValueError("reader or split")
        if groups.setdefault(rid, split) != split:
            raise ValueError("reader in multiple groups")
        value = None if minutes == "NA" else number(minutes, 0, 1440)
        rows.append((sid, rid, split, number(pages, 1, 1000), value))
    return rows


def init(db, rows):
    with db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("""CREATE TABLE sessions(
            gen INTEGER, pos INTEGER, sid TEXT, rid TEXT, split TEXT,
            pages INTEGER, minutes INTEGER, PRIMARY KEY(gen, sid))""")
        db.executemany("INSERT INTO sessions VALUES(1,?,?,?,?,?,?)",
                       ((i, *row) for i, row in enumerate(rows)))


def snapshot(db, gen):
    rows = db.execute("""SELECT sid, rid, split, pages, minutes
                         FROM sessions WHERE gen=? ORDER BY pos""", (gen,)).fetchall()
    if not rows:
        raise ValueError("unknown generation")
    return rows


def revise(db, text):
    with db:
        db.execute("BEGIN IMMEDIATE")
        prev = db.execute("SELECT max(gen) FROM sessions").fetchone()[0]
        gen = prev + 1
        db.execute("""INSERT INTO sessions
                      SELECT ?, pos, sid, rid, split, pages, minutes
                      FROM sessions WHERE gen=?""", (gen, prev))
        for sid, old, new in records(text, PATCH):
            a = number(old, 0, 1440)
            b = number(new, 0, 1440)
            if a == b:
                raise ValueError("unchanged label")
            changed = db.execute("""UPDATE sessions SET minutes=?
                                    WHERE gen=? AND sid=? AND minutes=?""",
                                 (b, gen, sid, a))
            if changed.rowcount != 1:
                raise ValueError("unknown session or stale value")
    return gen
```

`BEGIN IMMEDIATE` 先取得写事务再读当前最大代号。旧分钟等于指定整数时才更新，SQL 的 `NULL` 与任何整数比较均不满足条件。写事务中任一异常都让上下文管理器回滚。跨引擎锁行为、进程断电、真实数据许可和多机发布需要另外验证。

[重做 M16](../知识体系补全/P2-data.md#m16)
