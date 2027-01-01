# 阅读室回滚演练 · 参考测试

## M21

[返回独立作答](../知识体系补全/P1-release.md#m21) · [核心路线](../知识体系补全/30模块核心路线.md#m21) · [P1 项目](../知识体系补全/P1.md)

先保留自己的测试。可将下段另存为根目录的 `release_ref.py`，运行 `python3 knowledge-base/tools/check_p1_release.py release_ref.py` 核对检出位置。

```python
def cases():
    return [
        [
            ("BOOK A 2", "BOOKED"),
            ("BOOK B 2", "FULL"),
            ("UPGRADE", "OK"),
            ("STATUS A", "BOOKED"),
            ("BOOK A 1", "CONFLICT"),
            ("CANCEL X A", "CANCELLED"),
            ("STATUS A", "BOOKED"),
            ("BOOK B 2", "FULL"),
            ("BOOK A 2", "BOOKED"),
            ("BOOK P 3", "BOOKED"),
            ("ROLLBACK", "OK"),
            ("STATUS P", "BOOKED"),
        ],
        [
            ("BOOK Q 3", "BOOKED"),
            ("UPGRADE", "OK"),
            ("CANCEL R Q", "CANCELLED"),
            ("CANCEL R Q", "CANCELLED"),
            ("BOOK S 4", "FULL"),
            ("ROLLBACK", "OK"),
        ],
        [
            ("UPGRADE", "OK"),
            ("CANCEL D E", "NOT_ACTIVE"),
            ("BOOK E 1", "BOOKED"),
            ("ROLLBACK", "OK"),
            ("CANCEL D E", "NOT_ACTIVE"),
            ("STATUS D", "NOT_ACTIVE"),
            ("BOOK F 3", "FULL"),
        ],
    ]
```

### 逐组复核

|组|每步结束后的空座数|判断依据|
|---|---|---|
|1|1、1、1、1、1、3、3、3、3、0、0、0|A 的原始回执和 B 的拒绝原因均保留。重放 A 只读回执，所以 P 仍能订满 3 座。回滚后旧版能查 P。|
|2|0、0、3、3、3、3|两次取消使用同一个键 R，第二次不能再退 3 座。若多退，申请 4 座会意外成功。|
|3|3、3、2、2、2、2、2|D 首次取消时 E 尚不存在。后来 E 预约成功，重放 D 仍须保留 NOT_ACTIVE，不能动 E 的座位。|

删去第 2 组的 `BOOK S 4` 再跑。多退座的版本仍回复两次 CANCELLED，现有断言看不出差异。恢复申请 4 座这一步后，正确版本与错误版本分别返回 FULL 和 BOOKED。数量 4 符合请求格式，超过库存只应导致业务拒绝。

### 改题复核

如果旧版严格拒绝额外字段，直接回滚会让已确认的新版预约无法查询。在隔离副本中依次执行 `UPGRADE`、`BOOK T 2`、`ROLLBACK`、`STATUS T`。最后一步必须得到 BOOKED，解码失败就阻止上线。检查器的第八个错例用 ABSENT 模拟旧版读不到新记录，实际系统也可能抛出异常。

先发布能读两种格式、仍写旧格式的兼容版，再启用新写入。若已有新版记录，暂停新增字段写入，保留全部账本，切到兼容版或修复读取逻辑，避免恢复旧快照丢掉 T。恢复后先重放 T，再申请 1 座应成功，继续申请 1 座应 FULL。另用旧版写一条记录给新版查，核对回执和库存，再决定是否恢复发布。

[回到练习](../知识体系补全/P1-release.md#m21) · [继续 P1](../知识体系补全/P1.md)
