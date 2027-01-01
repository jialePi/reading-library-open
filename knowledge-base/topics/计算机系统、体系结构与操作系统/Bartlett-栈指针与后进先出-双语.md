# Bartlett：栈指针与后进先出 / Stack pointers and LIFO

在一个 32 位栈的纸面模型中追踪 `pushl` 与 `popl`。先记栈指针的变化，再判断哪一个值会先返回。

## 核心知识 / Core ideas

在这个模型中，栈向低地址增长；压入一个四字节值，栈指针减4，再在新栈顶存值。弹出先读取栈顶，再将指针加4。所谓“栈顶”是最近压入的位置，不是地址最大的地方。此处不把书中简化的内存图泛化为现代系统完整布局。

English: In this model the stack grows toward lower addresses. Pushing a four-byte value decrements the pointer by four and stores at the new top; popping reads the top and increments the pointer. The top means the most recently pushed value, not the highest address. The simplified memory picture is not a complete modern system layout.

## 具体例子 / Example

从地址4096开始，依次压入11和22，指针到4088，弹出顺序为22、11。字典删除只是模型管理，不代表真实pop会清零旧内存；模型也没有页保护或栈容量限制。

English: Starting at address 4096, pushes of 11 and 22 move the pointer to 4088; pops return 22 then 11. Dictionary deletion is model bookkeeping, not a claim that physical pop clears memory. Page protection and capacity limits are omitted.

```python
sp = 4096
memory = {}
for value in (11, 22):
    sp -= 4
    memory[sp] = value
assert sp == 4088
result = []
for _ in range(2):
    result.append(memory.pop(sp))
    sp += 4
assert result == [22, 11]
assert sp == 4096
```

## 常见误区 / Pitfalls

不要把四字节步长用于所有体系结构和调用约定。压入顺序与取回顺序相反，不能把栈当队列。真实调用还涉及返回地址、保存寄存器和对齐要求，本例没有证明一个函数遵守ABI。

English: Four-byte steps do not apply to every architecture or calling convention. A stack reverses insertion order, unlike a queue. Real calls also involve return addresses, saved registers and alignment; this example does not validate ABI compliance.

## 三道自测及答案 / Three checks with answers

1. 第一次压入后指针是多少？ *Pointer after the first push?*
2. 第一次弹出什么？ *First popped value?*
3. pop是否必须擦除旧内存？ *Must pop erase old memory?*

<details>
<summary>核对三题 / Check your reasoning</summary>

1. 4092。 *4092.*
2. 22，最后压入的值。 *22, the last value pushed.*
3. 不，模型删除不代表机器清零。 *No. Model deletion does not mean physical zeroing.*

</details>

### 同一个地址再次成为栈顶 / A reused top address

纸面栈仍从地址 4096 开始，向低地址增长，每个值四字节。依次压入 7、8，弹一次，压入 9，再弹两次。写出每步结束后的栈指针和三次取出的值。地址 4088 第二次成为栈顶时，其值一定还是 8 吗？

*Track the pointer and the three returned values. Is the second use of address 4088 a return to the old value?*

<details>
<summary>核对变式 / Check the variation</summary>

|操作|指针|当前有效栈顶或弹出值|
|---|---:|---|
|压 7|4092|顶为 7|
|压 8|4088|顶为 8|
|弹|4092|取出 8|
|压 9|4088|顶为 9|
|弹|4092|取出 9|
|弹|4096|取出 7，栈空|

第四步在同一格写入了新值。指针相同只说明当前深度相同。即使第三步不清除旧内容，第四步写入后也应取得 9。回到 4096 时先查空栈，不能再取一项。

*The pops return 8, 9 and 7. Equal pointer values give the same depth here, but the newer push has replaced the old value.*

</details>

<details>
<summary>编写依据与参考范围</summary>

已读取 Programming from the Ground Up 第4章，PDF第59页、书页53，Assembly-Language Functions using the C Calling Convention。原正文（存档记录 [#144](../../books/计算机系统、体系结构与操作系统/Jonathan%20Bartlett%20—%20Programming%20from%20the%20Ground%20Up（书单144）.md#来源与边界)）。只讨论书中32位x86的pushl/popl所涉及的栈指针变化，文中是独立模型，不是实际汇编执行或全书摘要。

English: Read chapter four, physical PDF page 59 / printed page 53, on assembly functions and the C calling convention. Coverage is the book's 32-bit x86 stack-pointer model for pushl and popl. The example is an original model, not executed assembly or a full-book summary.

</details>
