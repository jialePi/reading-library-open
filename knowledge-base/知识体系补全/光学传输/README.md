# 从一帧画面到光学传输

[全部项目课](../项目源码课.md)　·　[开始第 01 章](01.md)

沿一帧的字节预算、屏幕显示和处理队列追踪数据。分清展示更多像素、传输更多有效字节和处理更快这三件事。

**研读版本**　[jialePi/decimen-optical-transfer · 29cba8fa](https://github.com/jialePi/decimen-optical-transfer/tree/29cba8fa25dd160c8b6aa18fe3b48fbc5bde2e36)　·　上游 [bashalarmistalt/decimen-optical-transfer](https://github.com/bashalarmistalt/decimen-optical-transfer)

## 章节

- [第 01 章 · 一帧标着 500 字节，为什么装不下 500 字节正文](01.md)
- [第 02 章 · 把画面放大一倍，传输时间会减半吗](02.md)
- [第 03 章 · 画面到了，为什么有效结果却没增加](03.md)

## 完成这门课

**一份容量、帧数和处理队列的估算单**

把 961 字节改成 960 字节，保持每帧 500 字节，分别核算帧头、正文和源块数。再假设处理速度减半，标出估算显示时间与接收完成时间的差距。用[消息分段](../程序设计实验/04.md)的例子说明收到两次数据为何不能直接推断已完成两条消息。

[接着读 · 用小程序读懂算法与网络](../程序设计实验/README.md)　·　[回到全部项目课](../项目源码课.md)
