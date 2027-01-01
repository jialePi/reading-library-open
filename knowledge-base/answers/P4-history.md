# P4 扩展参考解

[返回练习](../知识体系补全/P4-history.md)

## M24

打印 `b'AC'` 和 `b'AB'`。第一个结果读取当前对象，第二个是修改前的快照。若有校验字段，先确认剩余空间至少能放校验字节，再比较负载长度与剩余量减一。每次成功前进 1 加负载长度，遇到错误整批拒绝。

```python
def unpack(raw):
    if len(raw) > 64:
        raise ValueError("budget")
    pos, result = 0, []
    while pos < len(raw):
        length = raw[pos]
        pos += 1
        if not 1 <= length <= 8 or length > len(raw)-pos:
            raise ValueError("record")
        result.append(bytes(raw[pos:pos+length]))
        pos += length
    return result


def settle(snapshots, depth):
    if type(depth) is not int or depth <= 0:
        raise ValueError("depth")
    done, log = set(), []
    for chain in snapshots:
        seen = [x for x in chain if x is not None]
        if len(seen) != len(set(seen)):
            raise ValueError("duplicate")
        eligible = chain[:max(0, len(chain)-depth+1)]
        fresh = [x for x in eligible if x is not None and x not in done]
        done.update(fresh)
        log.append((fresh, sorted(done-set(seen))))
    return log
```

## M28

深度 2 时，新履约依次为 ∅、B、∅、A、∅。第四步 B 缺席，第五步 A 缺席；第五步 B 再次出现也不重做。深度 3 时没有履约。等待更深能减少部分浅重组的影响，但不能保证无法撤回。每步扫描链和已履约集合，另加缺席项排序成本。长期运行要持久去重并核对确认丢失。

账户制要检查余额、顺序号和扣款；未花费输出模型检查所引用的旧输出、可花费条件、新输出和费用。业务认领号需跨重发保持一致，交易本身变化可能导致哈希变化。应把原始观察与履约决定分表保存，记录异常，不能凭消失的观察自动抹掉已发生的送书。
