# APUE：管道关闭与EOF / Pipe closure and EOF

管道里暂时没有数据，和此后再也没有人写入，读端如何区分？先在纸上记录每个进程还持有哪些端点。

## 核心知识 / Core ideas

管道有读端和写端。读完现有数据不等于通信结束；如果仍有写端开放，空管道的阻塞读取可能等待更多数据。全部写端引用关闭且缓冲数据耗尽后，读取返回EOF。遗漏复制或继承的写端，会让读者一直等不到EOF。

English: A pipe has read and write ends. Consuming available data does not end communication: a blocking read on an empty pipe can wait while a writer remains open. EOF follows exhaustion of buffered data and closure of every write-end reference. Forgotten duplicated or inherited writers can prevent EOF.

## 具体例子 / Example

复制写端，写入一个字节后关闭原写端。读出数据，再关闭副本，下一次读得到空字节串。示例刻意不在副本仍开放且无数据时阻塞读取。

English: Duplicate the writer, write one byte and close the original writer. Read the byte, close the duplicate, then observe an empty read. The example deliberately avoids a blocking read while an empty pipe still has an open writer.

```python
import os
r, w = os.pipe()
handles = {r, w}
try:
    duplicate = os.dup(w); handles.add(duplicate)
    assert os.write(w, b'X') == 1
    os.close(w); handles.remove(w)
    assert os.read(r, 1) == b'X'
    os.close(duplicate); handles.remove(duplicate)
    assert os.read(r, 1) == b''
finally:
    for fd in handles: os.close(fd)
```

## 常见误区 / Pitfalls

EOF不是必须写入的特殊字符，而是读取接口报告的状态。关闭一个句柄不一定关闭所有写引用。管道是字节流，不应根据一次write推断恰好一次read；本例的一字节读取不证明任意长度的消息边界。

English: EOF is a read result, not a special character that must be written. Closing one descriptor may leave other writers open. A pipe is a byte stream; one write does not imply exactly one read. The one-byte example establishes no general message framing rule.

## 三道自测及答案 / Three checks with answers

1. 原写端关闭后为何不能立即断定EOF？ *Why not infer EOF after closing the original?*
2. 全部写端关闭后缓冲数据会先读出吗？ *Is buffered data read first?*
3. EOF在这里如何表示？ *How is EOF represented here?*

<details>
<summary>核对三题 / Check your reasoning</summary>

1. 副本还开放。 *Its duplicate is still open.*
2. 会，数据耗尽后才是EOF。 *Yes. EOF follows its exhaustion.*
3. `os.read` 返回空字节串。 *An empty byte string from os.read.*

</details>

### 最后一个写端关了，下一次读取一定为空吗？ / Last writer closed

一个读端，两个写端引用 X、Y。按顺序写入 `ABC`，关闭 X，读 2 字节，关闭 Y，再读 2 字节，最后读 1 字节。所有操作依序完成，假定每次读取都会取走不超过请求数的全部现有数据。

若把关闭 Y 移到最后一次读取之后，会停在哪一步？只画时序，避免运行会一直等待的程序。

*Predict all three reads. Explain what would block if Y were closed only after the final read.*

<details>
<summary>核对变式 / Check the variation</summary>

用两列跟踪“还剩哪些数据”和“还有几个写端”。第一次读取前为 `ABC`、1，读出 `AB` 后为 `C`、1。关闭 Y 后变为 `C`、0，第二次仍能读到 `C`。只有第三次读取才返回空字节串。

改顺序后，第二次读完是空缓冲、1 个写端。第三次请求非零字节，阻塞等待更多数据或所有写端关闭。若同一线程必须等这次读取返回才能关闭 Y，就没有后续步骤能让它继续。

*The reads return AB, C and then an empty byte string. Delaying the last close leaves the third read waiting on an empty pipe that still has a writer.*

</details>

<details>
<summary>编写依据与参考范围</summary>

Advanced Programming in the UNIX Environment 第3版未下载；本文独立编写，不是原书摘要。依据[pipe手册](https://www.man7.org/linux/man-pages/man7/pipe.7.html)核对EOF条件（2026-09-08）。只讲本地进程通信的管道生命周期；保留原目录，但不把它当成TCP知识。

English: The third edition is unavailable; this is an independent note. The linked pipe manual supports the EOF rule, checked on 2026-09-08. The subject is local IPC lifecycle, not TCP, despite retaining the original catalog directory.

</details>
