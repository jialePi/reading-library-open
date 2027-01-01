# TCP字节流与消息边界 / TCP streams and message framing

**先猜边界**　发送者打算依次发送 `Hi` 和 `!`。如果应用层只交出了 `Hi!` 三个字节，接收者能否排除另一种分法 `H`、`i!`？试着只依据这三个字节给出理由。

**前置要求**　理解字节（`bytes`）、缓冲区与函数返回值。下文用内存中的字节串模拟分批到达，不打开套接字。

---

## 1. 字节顺序不是消息边界

TCP 向应用提供的是连续、有序的字节流：
- 发送端分两次写入的数据，接收端可能一次 `recv` 就全读到；
- 发送端一次写入的大块数据，接收端也可能分多次 `recv` 才读完。

所谓“粘包、拆包”，本质上都是误把“应用消息边界”当成了“TCP 读取批次”。正确的解决方向是在应用层定义**可解析的消息格式（分帧，Framing）**，而不是在两次发送之间插入几毫秒的延时。

---

## 2. 一种长度前缀分帧设计

本节定义一个简单的长度前缀协议：**前 4 字节为无符号大端整数 `n`，紧接着 `n` 字节载荷**。接收方按如下流程处理：
1. 先积累至少 4 字节头部，读取 `n`；
2. 立刻检查 `n` 是否超过允许上限 `limit`，超限直接拒绝（不要等读完载荷，更不要先按不受信任的长度分配大内存）；
3. 若当前缓冲区已包含完整的 `4 + n` 字节，则切出载荷并继续解析后续剩余字节；
4. 若剩余字节不足一帧，则保留到下一次读取拼接后再解析。

> **细节提醒**：这里的长度指的是**字节数**，而不是字符数。中文或其他 Unicode 字符在 UTF-8 等编码下可能占多个字节，必须在编码成字节后再计算长度。

```python
def parse_frames(buffer, limit=1024):
    frames = []
    offset = 0
    while len(buffer) - offset >= 4:
        size = int.from_bytes(buffer[offset:offset + 4], 'big')
        if size > limit:
            raise ValueError('frame exceeds limit')
        end = offset + 4 + size
        if end > len(buffer):
            break
        frames.append(buffer[offset + 4:end])
        offset = end
    return frames, buffer[offset:]
```

### 一批字节可以结束上一个消息，也可以开始下一个

长度为 2 的 `Hi` 编码成十六进制是 `00 00 00 02 48 69`。最后两个字节才是载荷。第二帧 `!` 的编码是 `00 00 00 01 21`。让同一条字节流分三次抵达。

|读取批次|新增字节（十六进制）|本次交付|还要留下什么|
|---|---|---|---|
|1|`00 00`|无|头部只有 2 字节，全部留下|
|2|`00 02 48 69 00 00 00 01`|`Hi`|第二帧的 4 字节头部|
|3|`21`|`!`|空|

把下段接在 `parse_frames` 定义后，用 Python 3 运行。`pending` 保存上一次没能组成完整帧的字节。每个批次都先把它接回去。

```python
chunks = ["00 00", "00 02 48 69 00 00 00 01", "21"]
pending = b""
messages = []
for chunk in chunks:
    ready, pending = parse_frames(pending + bytes.fromhex(chunk))
    messages.extend(ready)
    print(ready, len(pending))

assert messages == [b"Hi", b"!"] and pending == b""
stream = bytes.fromhex(" ".join(chunks))
for cut in range(len(stream) + 1):
    first, tail = parse_frames(stream[:cut])
    second, tail = parse_frames(tail + stream[cut:])
    assert first + second == messages and tail == b""
```

预期打印 `[] 2`、`[b'Hi'] 4`、`[b'!'] 0`。最后一段改变切分位置，把同一条流在任意一个位置分成两批，交付的消息序列都应相同。若第 2 次读取后直接遇到 EOF，剩下 4 字节虽是完整头部，声明的 1 字节载荷却尚未到达。

> **边界提示**：这是一个纯字节解析示例，不管理 socket、超时、认证或整个连接的总缓冲量。在生产实现中，除了单帧上限 `limit`，还必须限制连接积压量和等待时间。

---

## 3. 关闭、截断与不同分帧方式的取舍

- **流结束（EOF）时的半帧属于截断**：如果字节流关闭时缓冲区里还留着半个头部或不完整载荷，按本协议应报告“截断错误”，而不能把它当成完整消息。
- **发送成功不等于业务已处理**：底层发送接口返回成功，只说明字节交给了本地协议栈，不代表远端业务已经完成处理；若需要业务确认，必须显式定义应用层响应。
- **其他分帧方式**：
  - **分隔符格式**（如换行符）：载荷中若可能出现分隔符，就要约定转义规则，或改用不含该分隔符的编码。只规定最大长度，仍无法判断某个换行是内容还是边界；
  - **固定长度格式**：实现简单，但不适合变长消息。
  具体选哪一种取决于协议需求，不存在放之四海而皆准的最佳分帧方式。

**知识关联**：与 [超时重试与幂等](../分布式系统与云计算/超时重试与幂等.md) 关联——TCP 成功传递字节不能单独保证业务副作用恰好执行一次，分帧与幂等属于不同层级，需要分别设计与测试。

---

## 4. 自测与练习

**通过标准**　能手算每批输入交付的消息及保留的字节。再把长度 1 改成 2，解释流结束时缺少什么。
1. 两个完整帧连在一起，假设每次只收到 1 个字节并喂给解析器，最终应输出几条消息？与一次性把全部字节交给解析器相比，结果有何区别？
2. 头部声明载荷长度为 `5000` 字节，而上限 `limit = 1024`，应该等收完全部载荷再拒绝吗？
3. 零长度载荷（4 字节全零头部）与 EOF 是一回事吗？

<details>
<summary>点击查看自测答案</summary>

长度改成 2 后，第二帧仍需再等 1 字节。此时遇到 EOF 只能报告截断，第一帧已经正常交付。

1. 仍应输出 **2 条消息**，内容与顺序完全不变，与一次性收到全部数据得到的结果完全一致。
2. **不应等待**。读到完整 4 字节头部时就可以立刻拒绝，切勿先按不受信任的长度分配任意大的内存。
3. **不是**。4 字节全零头部编码了一个**完整的空消息**（载荷长度为 0）；而 EOF 是流状态，表示后面再也没有更多字节了。

</details>

---

<details>
<summary>英文对照与来源说明 / English Summary & Provenance</summary>

- **类型与来源**：网络编程主题笔记；帧格式与测试独立设计，不是完整生产协议。本地来源：*Beej's Guide to Network Programming*，第 7.4 节讨论部分发送，第 7.6 节讨论数据封装；7.6 起于 PDF 物理第 73 页、书内第 70 页（教材PDF（存档记录 [#152](../../books/计算机网络/Beej%20Jorgensen%20—%20Beej’s%20Guide%20to%20Network%20Programming（书单152）.md#来源与边界)））。亦可作为未下载网络教材（book145）的主题学习材料，不声称对应其原文章节。

**查阅新版**　[作者站 v3.3.3](https://beej.us/guide/bgnet/pdf/bgnet_usl_c_1.pdf) 的 §7.4 从 PDF 第 64 页（书页 61）开始，§7.6 从 PDF 第 79 页（书页 76）开始。上文的第 73 页是存档位置，版本不明时请按小节名查找。
- **English Summary**：
  - *Goals & prerequisites*: Assume bytes, buffers and function results. Recover complete messages independently of read boundaries, retain leftover bytes and recognize excessive lengths or truncation. Input is `bytes` and `limit` is a nonnegative integer; socket lifecycle is outside scope.
  - *Byte order is not framing*: TCP supplies an ordered byte stream, not one received message per send. Multiple writes may arrive together or separately. Define a parseable message format instead of inserting timing delays between sends.
  - *Length-prefix design*: A four-byte unsigned big-endian header specifies payload byte length. Reject excessive lengths as soon as a complete header exists. Parse all complete frames and retain an incomplete suffix. Text must be encoded before its byte length is measured. This parser does not manage sockets, timeouts, authentication or total connection buffering.
  - *Closure & failure*: At end-of-stream, an incomplete header or payload is truncation under this protocol. Successful sending is not an application-level acknowledgment. Delimiter-based formats need escaping or restricted payloads; fixed-size formats have different tradeoffs.
  - *Exercises*: (1) Byte-by-byte delivery yields the same two messages as bulk delivery. (2) Reject `5000 > 1024` immediately after reading the header. (3) Zero-length payload is a complete empty message; EOF is end-of-stream.
  - *Connection*: Byte delivery alone does not guarantee exactly-once business effects; framing and idempotency belong to different layers.

</details>

<!-- reading-path -->

---

[M15 · 第 5/12 讲](../../知识体系补全/30模块核心路线.md#m15)　·　[上一讲 · 地址解析学习交换与无线竞争](地址解析学习交换与无线竞争.md)　·　[下一讲 · 序号确认与滑动窗口](序号确认与滑动窗口.md)

<!-- /reading-path -->
