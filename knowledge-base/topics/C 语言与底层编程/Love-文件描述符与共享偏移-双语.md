# Linux System Programming：文件描述符与共享偏移 / File descriptors and shared offsets

打开同一份普通文件两次，和把一个文件描述符复制一份，连续两次读取会拿到相同的字节吗？

## 核心知识 / Core ideas

文件描述符是进程使用的整数句柄，不是文件内容本身。dup产生另一个描述符，但指向同一个打开文件描述，因此共享文件偏移。对同一路径再open通常创建另一个打开文件描述，偏移独立。关闭一个副本不会自动关闭另一个仍有效的描述符。

English: A file descriptor is an integer handle, not file contents. Dup creates another descriptor referencing the same open file description, sharing its offset. Opening the same path again normally creates a separate open file description with an independent offset. Closing one duplicate does not automatically close the other.

## 具体例子 / Example

临时文件内容为ABCD。复制描述符后，从原句柄读A，再从副本读B；另行打开同一路径则仍从A开始。下面通过Python的os接口演示，临时目录结束后清理。它是POSIX接口实验，不是Linux内核内部实现测试。

English: A temporary file contains ABCD. After duplication, the original reads A and the duplicate reads B; a separate open starts at A. The Python os example cleans up its temporary directory. It tests POSIX-facing behavior, not Linux kernel internals.

```python
import os
import tempfile
from pathlib import Path
with tempfile.TemporaryDirectory() as directory:
    path = Path(directory) / 'offset-test'
    path.write_bytes(b'ABCD')
    handles = []
    try:
        first = os.open(path, os.O_RDONLY); handles.append(first)
        duplicate = os.dup(first); handles.append(duplicate)
        separate = os.open(path, os.O_RDONLY); handles.append(separate)
        assert os.read(first, 1) == b'A'
        assert os.read(duplicate, 1) == b'B'
        assert os.read(separate, 1) == b'A'
    finally:
        for handle in reversed(handles): os.close(handle)
```

## 常见误区 / Pitfalls

两个整数不同，不代表偏移独立；同一路径也不代表所有句柄共享偏移。句柄关闭后整数可能被复用，所以不能把旧整数当成永久身份。高级缓冲流另有用户态缓冲，混用时不能只凭底层偏移推测下一次高级读取的结果。

English: Different integers need not mean independent offsets, and the same path need not mean shared offsets. Closed descriptor numbers can be reused, so old integers are not permanent identities. Buffered streams introduce user-space buffering; underlying offsets alone do not predict every high-level read.

## 三道自测及答案 / Three checks with answers

1. 示例中副本读到哪个字节？ *Which byte does the duplicate read?*
2. 另行open后读到哪个字节？ *What does the separate open read?*
3. dup复制整个文件吗？ *Does dup copy the file?*

<details>
<summary>核对三题 / Check your reasoning</summary>

1. B，因为共享偏移。 *B, because the offset is shared.*
2. A，偏移独立。 *A, with an independent offset.*
3. 不复制，只创建另一个引用。 *No. It creates another reference.*

</details>

### 关闭一个句柄会重置进度吗？ / Does closing a handle rewind the file?

普通文件内容为 `ABCDE`。用无缓冲的字节读取。打开得到 f，复制 f 得到 g，再独立打开同一路径得到 h。按照下表执行，假定每次读取都拿到请求的字节数，除非已到文件末尾。

|步骤|操作|
|---|---|
|1|f 读 2 字节|
|2|g 读 1 字节|
|3|关闭 f|
|4|h 读 2 字节|
|5|g 读 3 字节|

写出四次返回值。若第二步后只交换 g、h 两个变量，后两次返回什么？

*Trace the four reads. What changes if the two variables g and h are swapped just after step 2?*

<details>
<summary>核对变式 / Check the variation</summary>

给两次独立打开分别画一条进度线 X、Y。f 和 g 连向 X，h 连向 Y。初始两条线都在 0。

- f 读到 `AB`，X 变 2。g 读到 `C`，X 变 3。
- 关闭 f，g 仍连接 X。h 读到 `AB`，Y 变 2。g 从 3 开始只剩 `DE`，读 3 字节的请求只拿到 2 字节。
- 若交换变量，h 连向 X，所以先得到 `DE`。g 连向仍在 0 的 Y，所以读到 `ABC`。

*The reads yield AB, C, AB, DE. Swapping the names changes the last pair to DE, ABC. The offsets belong to the open file descriptions.*

</details>

<details>
<summary>编写依据与参考范围</summary>

对应 Robert Love 的 Linux System Programming 第2版。原书未下载；本文是独立主题笔记，不是原书摘要。规则来源为[Linux dup手册](https://man7.org/linux/man-pages/man2/dup.2.html)与[open手册](https://man7.org/linux/man-pages/man2/open.2.html)，2026-09-08核对。只讨论普通文件的描述符与偏移，不推广到所有设备。

English: An independent note for the unavailable Linux System Programming, second edition. The linked Linux manuals support the rules, checked on 2026-09-08. The scope is ordinary files, descriptors and offsets, not every device type.

</details>
