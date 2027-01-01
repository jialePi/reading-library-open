# 阅读室预约 · 分帧与重试参考答案

先保留自己写的 `wire.py`。下方代码块包含两个函数，另存为根目录的 `wire_ref.py`，用 `python3 knowledge-base/tools/check_p1_wire.py wire_ref.py` 检查。题目只依赖模拟回执契约。回到 [P1 项目](../知识体系补全/P1.md)时，仍需验证服务端能原子地记录请求及结果。

## M15

引导例三轮依次产生 0、1、1 帧。每次暂存内容分别为 `b"BO"`、`b"STATUS K"`、`b""`。无论 TCP 怎样分块，逐个读取的字节顺序一致，因此切点不改变帧序列。

```python
import re

KEY = rb"[A-Z][A-Z0-9]{0,7}"
FRAME = re.compile(
    rb"(?:BOOK " + KEY + rb" [1-9]|CANCEL " + KEY + rb" " + KEY
    + rb"|STATUS " + KEY + rb")\n"
)


def frames(chunks):
    pending = bytearray()
    for chunk in chunks:
        for byte in chunk:
            pending.append(byte)
            if byte == 10:
                frame = bytes(pending)
                if FRAME.fullmatch(frame) is None:
                    raise ValueError("invalid frame")
                pending.clear()
                yield frame
            elif len(pending) >= 32:
                raise ValueError("frame too long")
    if pending:
        raise ValueError("incomplete frame")


def deliver(send, request, budget):
    if budget < 0 or FRAME.fullmatch(request) is None or request.startswith(b"STATUS "):
        raise ValueError("invalid write or budget")
    for _ in range(budget):
        try:
            return send(request)
        except TimeoutError:
            continue
    return "UNKNOWN"
```

**为什么先检查换行？** 第 32 个字节若是 LF，长度条件仍然成立，接下来还要检查语法。若该字节不是 LF，则再加上 LF 一定超限。当前最长合法指令是两个 8 字节编号的 CANCEL，共 25 字节。语法合法的单条请求自然满足长度限制，长度检查还限制了恶意或错误输入在等待换行时占用的缓冲。

**改题核对。** 两条请求各 10 字节，共 19 个内部切点。对每个 `i` 从 1 到 19，把 `[data[:i], data[i:]]` 交给生成器，都应顺次得到原始的两帧。去掉末尾 LF 后，第一次 `next` 返回 `b"BOOK K1 2\n"`，第二次在 EOF 抛出 `ValueError`。`list` 构造失败时调用者得不到已经累积的列表，因此只断言最终报错会漏掉把全部帧延迟到 EOF 的错误。

[回 M15 任务](../知识体系补全/P1-wire.md#m15) · [核心路线](../知识体系补全/30模块核心路线.md#m15)

## M20

示例两轮剩余座位均为 3，第二轮从表中取回原回执。若改为 K2，服务端会执行第二次独立预约，剩余 1。例子假定座位足够且参数固定，仅用来展示重复扣减的风险。

|顺序|客户端观测|服务端事实|
|---|---|---|
|1|K1 等待超时，预算耗尽，记 UNKNOWN|K1 尚未处理，余量 5|
|2|另一连接 STATUS K1 返回 ABSENT|查询当时仍无回执|
|3|尚无写回执|迟到的 K1 提交，余量 3|
|4a|原样重放 K1 得 BOOKED|返回旧回执，余量仍为 3|
|4b|若改发 K9，得到 BOOKED|新请求也占用 2 个座位，余量 1|

4a 与 4b 是从第 3 步出发的两种选择。若发 `BOOK K1 1`，得到 `CONFLICT`，原回执没有改变。此后查询到的 `BOOKED` 只说明 K1 原先的操作成功。查询没有返回原参数，无法用它证明这次 1 个座位的请求成功。

另一个同样会导致超时的时序是 K1 已经提交、回复在途中丢失。两种情况下客户端都应保留 K1 和原参数。若要在后续继续尝试，还需确认服务端仍保留该请求的去重记录。预算耗尽只限制客户端继续发送，不能撤销已经发出的请求。

维护者运行 `python3 knowledge-base/tools/check_p1_wire.py --self-test` 可在临时目录验证本页及指定错例。

[回 M20 任务](../知识体系补全/P1-wire.md#m20) · [核心路线](../知识体系补全/30模块核心路线.md#m20) · [回到 P1 项目](../知识体系补全/P1.md)
