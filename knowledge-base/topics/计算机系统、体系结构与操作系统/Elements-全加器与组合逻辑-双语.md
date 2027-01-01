# Elements of Computing Systems：全加器 / Full adders

**先试一列**　竖式最右边是 `1 + 1`。这一列写下 0，多出的 1 交给左边。左边如果也在算 `1 + 1`，这次应该写下几？还需要向左进位吗？

Start with the rightmost column of `11₂ + 11₂`. What changes when the next column receives a carry?

从两个输入位和一个进位推导一位全加器。用 Python 枚举八行真值表，只验证逻辑功能。

## 核心知识 / Core ideas

一位**全加器**（full adder）只处理竖式的一列。输入是本列的 `a`、`b` 和低一位传来的 `carry`。输出是本列留下的和位 `s`，以及交给高一位的进位 `out`。三个输入各取 0 或 1，总和只可能是 0、1、2、3。

|本列三个输入中 1 的个数|本列写下 `s`|交给左边 `out`|按位权复算 `s + 2 × out`|
|---:|---:|---:|---:|
|0|0|0|0|
|1|1|0|1|
|2|0|1|2|
|3|1|1|3|

`s` 表示奇偶性。`out` 表示至少有两个输入为 1。各列之间用进位相连，每一列的输出只依赖这一刻的三个输入。这叫**组合逻辑**（combinational logic）。

English: A full adder receives two bits and an incoming carry, producing a sum bit and outgoing carry. The sum is the parity of the three inputs; carry is one when at least two inputs are one. This is combinational logic with no register state.

公式里的 `⊕` 是异或，`∧` 是与，`∨` 是或。先看 `a`、`b` 两位。如果它们都是 1，就已经需要进位。如果只有一个为 1，则还需要来自右边的进位才能凑够 2。两种情形合在一起，得到下式。

$$s=a\oplus b\oplus c_{in},\qquad c_{out}=(a\land b)\lor(c_{in}\land(a\oplus b)).$$

## 具体例子 / Example

从右向左算 `11₂ + 11₂`。右边一列的 `out` 正好是左边一列的 `carry`。

|列|a|b|carry|s|out|
|---|---:|---:|---:|---:|---:|
|个位|1|1|0|0|1|
|左列（权重 2）|1|1|1|1|1|

读结果时方向相反。最左写下最后的进位 1，接着写两列的和位 1、0，得到 `110₂ = 6`。可用十进制的 `3 + 3` 核对。

The rightmost column emits a carry. The next column adds three ones. Read the final carry followed by the two sum bits to obtain `110₂`.

用 Python 3 运行下段代码。三个位置各有两种选择，`product` 会生成 8 组输入。用普通整数加法核对位运算，预期打印 `8 cases passed`。运行时请保留断言，不加 `-O`。

```python
from itertools import product

def full_adder(a, b, carry):
    assert all(type(v) is int and v in (0, 1) for v in (a, b, carry))
    s = a ^ b ^ carry
    out = (a & b) | (carry & (a ^ b))
    return s, out

for a, b, carry in product((0, 1), repeat=3):
    s, out = full_adder(a, b, carry)
    assert s in (0, 1) and out in (0, 1)
    assert s + 2*out == a + b + carry
assert full_adder(1, 1, 1) == (1, 1)
assert full_adder(1, 0, 0) == (1, 0)
print("8 cases passed")
```

## 常见误区 / Pitfalls

逻辑或不是异或：两个输入同为1时，它们输出不同。进位也不总等同于有符号溢出，后者依赖多位有符号表示。真值表全部通过证明这个有限逻辑模型的功能关系，不证明实际电路延迟、电气性质或多位连线正确。

English: OR is not XOR: they differ when both inputs are one. Carry is not generally signed overflow, which depends on multi-bit signed representation. Exhaustive truth-table testing establishes this finite model's functional relation, not physical delay, electrical properties or multi-bit wiring correctness.

## 三道自测及答案 / Three checks with answers

1. 输入 `1, 1, 0` 时，程序返回哪一对数？若误把计算和位的两个 `^` 换成 `|`，这一组会通过吗？/ Which pair should `1, 1, 0` produce? Would OR pass this case?
2. 用两个全加器算 `10₂ + 11₂`，每一列的进位是多少？为什么重建本列数值时进位乘 2？/ Trace the carries in `10₂ + 11₂`. Why does each outgoing carry have weight two relative to its column?
3. 全加器记得上一次输入吗？竖式的进位从哪里来？/ Does a full adder remember previous inputs? Where does its carry come from?

**通过标准**　画出两列各自的输入和输出，再用整数加法核对结果。能指出进位接线与保存历史输入的区别。

<details>
<summary>核对和位、进位与连线 / Check sum, carry and wiring</summary>

1. `(0, 1)`，返回顺序是和位、进位。误用或运算会得到 `(1, 1)`，还原出 3，与输入和 2 不符。/ The order is sum, carry. OR would give `(1, 1)`, reconstructing 3 instead of 2.
2. 右列 `0 + 1 + 0` 得 `(1, 0)`。左列 `1 + 1 + 0` 得 `(0, 1)`。最后进位和两位和组成 `101₂ = 5`。左邻位的权重是本位的两倍。/ The two pairs, right to left, are `(1, 0)` and `(0, 1)`. Each next higher position doubles the weight.
3. 全加器本身不存历史。进位是相邻低位的输出信号，最低位的初始进位在本题中固定为 0。/ No previous input is stored. The adjacent lower column supplies the carry, with the first carry fixed at zero.

</details>

<details>
<summary>编写依据与参考范围</summary>

The Elements of Computing Systems 第2版未下载；独立学习笔记，不是原书摘要。只从布尔逻辑推导一位全加器，使用Python验证真值表，不冒充原书HDL实现或硬件时序仿真。

English: The second edition is unavailable. This independent note derives a one-bit full adder using Boolean logic. Python verifies its truth table; it is neither the book's HDL implementation nor a hardware timing simulation.

</details>

<!-- reading-path -->

---

[M13 · 第 1/9 讲](../../知识体系补全/30模块核心路线.md#m13)　·　[下一讲 · 指令接口与函数调用栈](指令接口与函数调用栈.md)

<!-- /reading-path -->
