# 参考答案 · 阅读室最后一席

[返回实验](../知识体系补全/P1-state.md) · [P1 项目](../知识体系补全/P1.md)

## M05

空账本有 3 个空位，有效预约集合为空。假设处理前总量为 3，空位数在 0 到 3 之间。

- 预订成功时，扣掉的数量等于新预约的数量。空位足够且编号全新，故总量不变，空位仍非负。
- 取消成功时，从有效映射移除目标，恰好返还移除的数量。仍有效的数量之和非负，所以空位至多为 3。
- `FULL` 和 `NOT_ACTIVE` 都不改状态，直接沿用此前的性质。

按前缀长度归纳，任意合法命令序列的每一步都满足守恒。核验外部报告时，仍须逐条验证结果。

|行号|有效预约|空位|应报告|
|---|---|---:|---|
|1|K1 占 2 席|1|BOOKED|
|2|K1 占 2 席|1|FULL|
|3|空|3|CANCELLED|
|4|空|3|NOT_ACTIVE|
|5|K5 占 1 席|2|BOOKED|

首次错误在第 4 行。把这行改成 `NOT_ACTIVE`，返回值就为 `None`。即使所有空位数都正确，仍能出现结果错误。

**迁移**　依次执行 `BOOK K1 2`、`CANCEL K2 K1`、`CANCEL K3 K1`。若总按历史预订数量返还，空位会从 3 变成 1、3、5。重复返还至少需要一次预订和两次成功返还，三步已是最短。另一个反例是先订两席，再取消。若报告的空位依次为 2、3，末行正确，第一行仍有错。

[返回 M05 题目](../知识体系补全/P1-state.md#m05)

## M16

假设首笔 `BOOK K1 2` 已提交，A 要执行 `BOOK K2 1`，B 要执行 `BOOK K3 1`。当 A 持有写锁时，B 可以读到旧的空位数 1，不能据此承诺预订成功。两种交错分别从同一初始快照开始。

|A 的决定|B 首次尝试|B 重新开始后|最终空位|已提交预约|
|---|---|---|---:|---|
|提交|SQLITE_BUSY|FULL|0|K1 占 2 席，K2 占 1 席|
|回滚|SQLITE_BUSY|BOOKED|0|K1 占 2 席，K3 占 1 席|

锁忙反映当前无法取得写权限。A 的决定还未确定，不能推断库存不足。如果把锁忙当成 `FULL` 永久记录下来，第二种交错里的可用座位就被错过了。

**插入失败**　另起一轮，仍从 K1 提交后的状态开始。若尝试扣最后一席，插入预约时触发 `RAISE(ABORT, ...)`，SQLite 撤销出错语句。先前的扣减语句仍可能在事务中，应用必须回滚整个事务。此后另一个连接应读到空位 1、预约仅有 K1 占 2 席。该连接应能继续申请最后一席。

[返回 M16 题目](../知识体系补全/P1-state.md#m16)

### 两题的参考实现

把整段代码另存为仓库根目录的 `state_ref.py`。运行 `python3 knowledge-base/tools/check_p1_state.py state_ref.py`。维护者运行 `python3 knowledge-base/tools/check_p1_state.py --self-test` 可核对参考实现和错例。

```python
def first_error(log):
    active = {}
    free = 3
    for line, (command, result, reported_free) in enumerate(log, 1):
        op, key, value = command.split(" ")
        if op == "BOOK":
            qty = int(value)
            if qty <= free:
                free -= qty
                active[key] = qty
                expected = "BOOKED"
            else:
                expected = "FULL"
        elif value in active:
            free += active.pop(value)
            expected = "CANCELLED"
        else:
            expected = "NOT_ACTIVE"
        if (result, reported_free) != (expected, free):
            return line
    return None


def book(db, key, qty):
    db.execute("BEGIN IMMEDIATE")
    try:
        change = db.execute(
            "UPDATE stock SET free = free - ? WHERE id = 1 AND free >= ?",
            (qty, qty),
        )
        if change.rowcount == 0:
            db.execute("ROLLBACK")
            return "FULL"
        db.execute("INSERT INTO booking(k, qty) VALUES (?, ?)", (key, qty))
        db.execute("COMMIT")
        return "BOOKED"
    finally:
        if db.in_transaction:
            db.execute("ROLLBACK")
```

第一次写入前若 `BEGIN IMMEDIATE` 失败，本次调用还没有事务需要撤销。开始成功后，正常提交和拒绝都会显式结束事务。其他路径只要本次事务仍然打开，就在 `finally` 中回滚，异常继续向外传播。此处依赖题目的前提，即调用者传入空闲连接。完整 P1 的请求记录和持久状态查询需另行设计。
