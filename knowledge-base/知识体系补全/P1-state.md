# 阅读室最后一席 · 从账本守恒到事务回滚

[P1 项目](P1.md) · [M05 逻辑与证明](30模块核心路线.md#m05) · [M16 数据库](30模块核心路线.md#m16) · [验收与复测](验收与复测.md)

阅读室只有 3 个座位。先检查一份按顺序记录的账本，再让两个 SQLite 连接争取最后一席。两题使用独立构造的合成数据，均在根目录的 `state.py` 作答。示例可分别存为 `demo.py`，运行 `python3 demo.py`。

这两道补练只处理已经验证格式、请求编号互不重复的写命令。编号匹配 `[A-Z][A-Z0-9]{0,7}`，数量是单个数字 `1` 到 `9`，字段间恰好一个英文空格。相同目标可以被不同取消命令引用。完整 P1 还要处理同键重试、参数冲突、重启与 `STATUS K1` 查询。

## M05

### 每一次操作后都要成立

用 $F$ 表示剩余座位数，用映射 $A$ 保存仍然有效的预约编号和各自数量。对任意长度的命令前缀，包括空前缀，要求

$$0≤F≤3,\qquad F+\sum_{k∈A} A[k]=3.$$

这条**不变量（invariant）**把两个独立来源的数字联系起来。证明时，先确认空账本有 3 个空位。假设前一行满足不变量，逐类分析下一行会怎样改变两项。

|命令|条件|结果与变化|
|---|---|---|
|`BOOK K1 2`|至少还有 2 席|`BOOKED`，空位减少 2，记入 K1 占 2 席|
|预订|剩余不足|`FULL`，整笔拒绝，状态不变|
|`CANCEL K2 K1`|目标 K1 有效|`CANCELLED`，移除 K1，按其原数量返还|
|取消|目标不存在、曾被拒绝或已取消|`NOT_ACTIVE`，状态不变|

**引导例**　先预订 2 席，接着另一人也要 2 席。第二笔即使只差一个座位也不能部分成交。下面三个状态依次对应空前缀和两次操作后的快照。先猜输出，再试着把最后一个空位数改成 0。

```python
snapshots = [(3, {}), (1, {"K1": 2}), (1, {"K1": 2})]
for i, (free, active) in enumerate(snapshots):
    print(i, 0 <= free <= 3 and free + sum(active.values()) == 3)
```

**反例**　只看总量会漏掉身份错误。甲和乙各订 1 席，取消甲时却移除了乙。空位和有效预约总数依然相加为 3，下一次取消乙就可能暴露错误。还必须核对每次命令对应的合法转移与结果。

### 独立任务

写纯函数 `first_error(log)`。输入是 `(命令文本, 报告结果, 报告的操作后空位数)` 组成的列表，结果是字符串，空位数是整数。从 3 席开始按命令重建状态。**第一处**结果或空位数不符就返回从 1 开始的行号。全部一致或空列表返回 `None`。不要修改输入、读写文件或依赖上一次调用的状态。

手算下面每个前缀的有效预约，再用函数找第一处错误。修正后再检查一次。

```text
BOOK K1 2       BOOKED       1
BOOK K2 2       FULL         1
CANCEL K3 K1    CANCELLED    3
CANCEL K4 K1    CANCELLED    3
BOOK K5 1       BOOKED       2
```

**迁移**　若去掉“目标仍有效”这一条件，按原预订数量再次返还，写出从空账本开始、最短能让空位数超过 3 的命令序列。说明为何更短不行。再设计一份最终空位数正确、途中某行空位错误的报告。

**验收与纠错**　交四类转移的归纳步骤、首错定位、最短反例和至少三组自拟测试。出现重复返还时，分开画出“历史上订过”和“现在仍有效”两张表。首错被后续行掩盖时，回到[前缀不变式](../topics/离散数学、证明与逻辑/循环不变式与归纳证明.md)。

[核对 M05](../answers/P1-state.md#m05) · [返回 M05 核心路线](30模块核心路线.md#m05)

## M16

### 两个连接看到最后一席

一次成功预订包括扣减空位和写入预约两步。把两步放在同一个事务（transaction）里，一起提交或一起回滚。条件更新把“仍有足够座位”的判断和扣减放进一条 SQL 语句。用返回游标的 `rowcount` 判断改动了几行。

**引导例**　两个连接必须打开同一个临时文件，两个普通 `:memory:` 连接各有自己的数据库。下面用 `timeout=0` 让冲突立即返回，按固定顺序交错执行，观察另一连接何时看到变化。

```python
from contextlib import closing
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory

with TemporaryDirectory() as folder:
    path = Path(folder) / "demo.db"
    with (
        closing(sqlite3.connect(path, isolation_level=None)) as a,
        closing(sqlite3.connect(path, isolation_level=None, timeout=0)) as b,
    ):
        a.execute("CREATE TABLE stock(free INTEGER)")
        a.execute("INSERT INTO stock VALUES (1)")
        a.execute("BEGIN IMMEDIATE")
        a.execute("UPDATE stock SET free = free - 1 WHERE free >= 1")
        print(b.execute("SELECT free FROM stock").fetchone()[0])
        try:
            b.execute("BEGIN IMMEDIATE")
        except sqlite3.OperationalError as error:
            print(error.sqlite_errorname)
        a.execute("ROLLBACK")
        print(b.execute("SELECT free FROM stock").fetchone()[0])
```

默认隔离设置下，B 先读到已提交的 1，尝试开始写事务时得到 `SQLITE_BUSY`，A 回滚后 B 仍读到 1。将最后的 `ROLLBACK` 换成 `COMMIT`，再预测最后一行。示例只有库存表，独立任务要保证两张表同时正确。

### 独立任务

写 `book(db, key, qty)`。检查器会在临时目录建好下列两表，传入没有活动事务的连接，连接参数为 `isolation_level=None, timeout=0`。库存表始终只有编号 1 的一行。数量参数为 1 到 9 的整数。每次调用使用尚未提交过的预订编号。

```sql
CREATE TABLE stock(id INTEGER PRIMARY KEY, free INTEGER NOT NULL CHECK(free BETWEEN 0 AND 3));
CREATE TABLE booking(k TEXT PRIMARY KEY NOT NULL, qty INTEGER NOT NULL CHECK(qty BETWEEN 1 AND 9));
```

1. 用 `BEGIN IMMEDIATE` 开始写事务。用绑定参数的条件更新尝试扣减编号 1 的库存。更新零行时结束事务，返回 `"FULL"`，两表不变。
2. 扣减成功后插入预约，提交成功才返回 `"BOOKED"`。若获取写锁失败或写入中途抛出 SQLite 异常，回滚本次尚未结束的事务并原样抛出异常。不得关闭传入的连接。
3. 在根目录运行 `python3 knowledge-base/tools/check_p1_state.py state.py`。命令会执行本机代码，只检查可信文件。检查器先核对 M05，再测试 M16，包含临时触发器在插入后报错的情况。

**迁移**　从 3 席开始，先提交 2 席预约。A 占用最后一席但尚未提交，B 此时想订 1 席。分别让 A 提交与回滚，B 在 A 结束后从头再试。画出两种情况下 B 的首次结果、重试结果、最终空位与预约明细。为何不能把锁忙记作 `FULL`？

**验收与纠错**　提交两种交错顺序、一次写入失败后的两表快照和至少三组自拟测试。若库存少了一席却找不到预约，核对两条 SQL 是否在同一事务。若第二次运行一直锁忙，检查所有返回与异常路径是否结束了事务。可回看[条件更新与事务回滚](../topics/数据库与数据工程/从建表到事务回滚的预约流程.md)。本机确定性交错不能证明任意并发调度或进程崩溃下的恢复性质。

[核对 M16](../answers/P1-state.md#m16) · [返回 M16 核心路线](30模块核心路线.md#m16) · [继续 P1 项目](P1.md)

### 判分

每节分别按[统一验收与复测](验收与复测.md)评契约、实现、验证、迁移，各 0–2 分。独立完成并解释记 2 分，借助提示记 1 分，缺失或错误记 0 分。至少 7 分且实现、验证满分，无关键契约错误才算补练暂通过。看过答案后要换题再评。两节不能替代模块结业和 P1 综合验收。
