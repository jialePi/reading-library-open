# Extreme C：二进制编码与内存布局 / Binary encoding and memory layout

从一个固定宽度的无符号整数开始，手排它在传输时的字节顺序。用 Python 检查字节串，内存里结构体的布局另算。

## 核心知识 / Core ideas

进程内布局不是文件或网络协议。结构体可能含填充，字段大小与字节序也需要明确；直接写出结构体内存不能自动得到可移植格式。定义协议时应分别写明字段范围、字节数、顺序和非法输入策略。

English: In-memory layout is not a file or network protocol. Structures can include padding, and field sizes and byte order need explicit definitions. Dumping structure memory does not automatically produce a portable format. Specify ranges, widths, ordering and invalid-input behavior separately.

## 具体例子 / Example

用两个字节按高位在前编码0至65535的整数。解码严格要求两个字节，不静默忽略额外数据。十六进制1234对应字节12、34。代码与公式只出现一次，下面的模型穷举全部可表示值检查往返。

English: Encode integers from zero through 65535 as two bytes, most significant byte first. Decoding requires exactly two bytes. Hexadecimal 1234 becomes bytes 12 and 34. The model checks round trips for every representable value.

```python
def encode_u16(value):
    if not isinstance(value, int) or not 0 <= value <= 65535:
        raise ValueError('out of range')
    return bytes((value >> 8, value & 255))

def decode_u16(data):
    if not isinstance(data, (bytes, bytearray)) or len(data) != 2:
        raise ValueError('expected exactly two bytes')
    return (data[0] << 8) | data[1]

assert encode_u16(0x1234) == b'\x12\x34'
assert decode_u16(bytearray([0x12, 0x34])) == 0x1234
for bad in (b'\x12', b'\x12\x34\x00', [256, 0]):
    try: decode_u16(bad)
    except ValueError: pass
    else: raise AssertionError('invalid byte sequence accepted')
assert all(decode_u16(encode_u16(n)) == n for n in range(65536))
for bad in (-1, 65536):
    try: encode_u16(bad)
    except ValueError: pass
    else: raise AssertionError('range accepted')
```

## 常见误区 / Pitfalls

编码前的范围检查不能省略，否则截取低位可能悄悄改变值。往返成立也不能证明编码符合外部协议，所以还需要已知字节例子。Python任意精度整数不会自动模拟C的提升与溢出规则；移植时应使用适当无符号类型并检查范围。

English: Omitting range checks can silently truncate values. Round trips alone do not establish compatibility with an external protocol, so include known byte examples. Python integers do not emulate C promotion or overflow; a C port needs appropriate unsigned types and range checks.

## 三道自测及答案 / Three checks with answers

1. 小端主机能生成该格式吗？ *Can a little-endian host produce this format?*
2. 两端都写反字节序，往返测试会通过吗？ *Could mutually reversed implementations pass round trips?*
3. 原样写结构体为何有风险？ *Why avoid dumping a structure?*

<details>
<summary>核对三题 / Check your reasoning</summary>

1. 可以，按协议显式组装字节。 *Yes, by explicitly assembling bytes.*
2. 可能会，因此需要已知编码向量。 *Yes. Use known encoding vectors too.*
3. 填充、宽度与顺序不一定满足协议。 *Padding, widths and order may not match the protocol.*

</details>

### 两个错能相互抵消吗？ / Can two mistakes cancel?

有一份固定三字节的记录。首字节等于版本号 2，后两个字节按高位在前表示数量。甲把数量的低字节放在前面，乙解码时也把低字节当第一项。两人拿数量 257 做往返测试。

自己选一个更有区分力的数量，写出正确记录、甲的记录以及标准解码器读取甲的记录所得的数。再给一条长度出错的样本。

*Choose a count that exposes the order mismatch. Show the two records, the standard decoder’s result and a malformed length.*

<details>
<summary>核对变式 / Check the variation</summary>

257 等于十六进制 `0101`，两个字节相同。仅凭这个样本，连甲的错误编码都看不出来。

改用 258，即 `1 × 256 + 2`。正确记录为 `02 01 02`，甲写出 `02 02 01`。标准解码器解出 `2 × 256 + 1 = 513`。乙按相反顺序解，又得到 258，所以和乙配对也检不出错误。

把正确记录截为 `02 01` 应被拒绝，再多加一个 `00` 也应被拒绝。验收时分别检查编码向量、解码值和长度约定。

*Use unequal bytes. Count 258 should yield `02 01 02`, but the swapped encoding decodes to 513. Reject both short and overlong records.*

</details>

## 从字段值到格式契约（C-REPRESENTATION补充）

前置：数组、结构体；学习目标是把“内存里恰好长这样”和“格式规定必须这样”分开。原模型的decode输入契约为bytes或bytearray，长度必须为2；encode接受Python的int（含其bool子类），数值范围为0到65535。这些是教学API约定，不是对C类型系统的模拟。

设一条记录包含一个1字节标签和一个32位无符号数量。我们定义外部格式为5个八位组：标签后跟大端数量，数量0x01020304的后四组应为01、02、03、04。一个常见ABI可能在标签后插入3个填充字节，使C结构体占8字节；另一个实现也可能使用不同布局。**这是条件例子，不是实测的sizeof结论。** 即使恰好无填充，数量的主机字节序也不一定等于格式字节序。

编码是值到字节的函数：先检查字段范围，按协议提取各八位组。解码是字节到值的函数：先验证长度、版本和保留位，再以无符号移位组合值，最后检查业务范围。不要把任意字节缓冲区强转为结构体指针再解引用；对齐、有效类型和对象边界可能不满足。显式编码不要求输入地址按目标结构体对齐。

也不能发送结构体里的指针数值来传递所指内容：地址仅在原进程的地址空间与对象生命周期内有意义。格式需要长度及内容、或约定的标识符。升级格式时，应明确新版本字段、旧版本接受策略和最大长度，不能只在结构体末尾追加成员就假定双方兼容。

### 推理练习

1. 双方机器相同，直接写结构体能否成为长期稳定格式？
2. 为什么“编码后再解码等于原值”不足以证明大端格式正确？
3. 文件以二进制模式打开，是否已经解决跨平台兼容？

### 答案

<details>
<summary>核对上一组练习</summary>

1. 仍不能自动保证。编译选项、ABI、类型宽度、版本和字段含义都可能变化；且填充字节可能带出不属于逻辑值的数据。必须明确表示契约或显式编码。
2. 两个函数可能共享相同的字节序错误。原有0x1234→12、34的已知向量约束了外部含义，往返检查只约束互逆性。
3. 没有。二进制模式控制流转换，不定义布局与字节序。显式定义的二进制格式可以跨平台；不能把“原样保存对象表示不便移植”扩大成“所有二进制文件都不可移植”。

</details>

### 本次来源与验证边界

实际读取本地《Modern C (C23 public edition) — Jens Gustedt.pdf》§6.3.4 PDF102／书页90，以及§14.6 PDF252／书页240，分别支持填充、二进制流与对象表示的可移植性限制。只记书单5这些正文，Extreme C及其他未读关联书籍仍为独立讲解、非原书摘要。

注意§14.6所读版本把fread/fwrite返回值表述成字节数，不能照搬：接口返回完成的元素数，只有size为1时才与字节数一致。本篇没有使用该错误表述来构造代码。Python往返测试不证明任何C ABI、对齐或真实网络协议的实现。

返回值纠正另依据[C11委员会草案N1570](https://www.open-std.org/jtc1/sc22/wg14/www/docs/n1570.pdf) §7.21.8.1–2，PDF353–354／书页335–336。

<details>
<summary>编写依据与参考范围</summary>

对应 Kamran Amini 的 Extreme C。原书未下载；本文独立讲解固定宽度无符号整数的线上编码，不是原书摘要。使用Python作为编码模型，不声称展示C结构体的具体布局。

English: An independent note for the unavailable Extreme C. It explains a fixed-width unsigned wire encoding. Python supplies the executable model; this does not claim to show a particular C structure layout.

</details>
