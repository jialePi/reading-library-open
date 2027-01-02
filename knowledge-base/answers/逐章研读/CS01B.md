# CS01B · 一个汉字被切成两段，还能还原吗

[返回独立练习](../../知识体系补全/逐章研读/CS01B.md#独立练习)

前三字节属于「山」，中间一个字节是 A，最后三字节属于「海」。第一批留下「山」的前两字节，第二批补齐「山」、输出 A 并留下「海」的首字节，第三批补齐「海」。三次新增文本为 `""`、`"山A"`、`"海"`，暂存数是 2、1、0。

```python
import codecs

raw = "山A海".encode()
for end in (7, 6):
    decoder = codecs.getincrementaldecoder("utf-8")()
    parts, sizes = [], []
    for block in (raw[:2], raw[2:5], raw[5:end]):
        parts.append(decoder.decode(block))
        sizes.append(len(decoder.getstate()[0]))
    assert sizes == ([2, 1, 0] if end == 7 else [2, 1, 2])
    try:
        decoder.decode(b"", final=True)
    except UnicodeDecodeError:
        assert end == 6 and parts == ["", "山A", ""]
        print("truncated")
    else:
        assert end == 7 and "".join(parts) == "山A海"
        print("complete")
```

输出依次是 `complete`、`truncated`。少一个字节时，末批仍是合法前缀，只有明确结束后才知道缺口无法补齐。若中途就收到不合法的续字节，则可以更早报错。
