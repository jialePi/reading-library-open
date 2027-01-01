# Moffat：抽象接口与表示不变量 / Abstraction and representation invariants

固定容量的栈可以换一种方式记录栈顶吗？先列出调用者需要的操作，再决定数组和计数器应满足哪些条件。

## 核心知识 / Core ideas

栈的抽象行为是后进先出。数组只是实现方式；调用者应依赖 push、pop 的契约，不依赖内部下标。表示不变量要求元素数量不超过容量，只有数量范围内的槽位属于逻辑内容。空栈弹出和满栈压入必须有明确定义的失败结果，失败不应意外改变状态。

English: A stack specifies last-in-first-out behavior; an array is merely its representation. Clients depend on operation contracts. The count must remain within capacity, and only occupied slots belong to the logical contents. Empty pops and full pushes need defined failure behavior that preserves the stack.

## 具体例子 / Worked example

容量取2。先压入4、7，第三次压入9失败；随后弹出7和4。下面把结构公开只是为了演示，真正模块可隐藏表示。前置：结构体、数组、指针、函数契约。输入栈必须满足0≤count≤2，s必须有效；输出指针必须有效且不得指向栈内成员。成功时改变栈，失败时栈及输出不变。预期无输出、退出0。

English: With capacity two, pushing 4 and 7 succeeds, pushing 9 fails, and popping returns 7 then 4. The representation is exposed for teaching; a module could hide it. The input stack must satisfy 0 <= count <= 2. Both pointers must be valid, and the output must not alias any stack member. Failure leaves both stack and output unchanged; successful execution is silent with exit code zero.

```c
#include <assert.h>
#include <stdbool.h>
#include <stddef.h>
typedef struct { int values[2]; size_t count; } Stack;
static bool push(Stack *s, int value) {
    if (s->count == 2) return false;
    s->values[s->count++] = value;
    return true;
}
static bool pop(Stack *s, int *out) {
    if (s->count == 0) return false;
    *out = s->values[--s->count];
    return true;
}
int main(void) {
    Stack s = {{0, 0}, 0}; int out = 99;
    assert(!pop(&s, &out) && out == 99);
    assert(push(&s, 4) && push(&s, 7));
    Stack copy = s;
    assert(!push(&s, 9) && s.count == 2);
    assert(pop(&s, &out) && out == 7);
    assert(pop(&s, &out) && out == 4);
    assert(!pop(&s, &out) && s.count == 0);
    assert(copy.count == 2 && copy.values[0] == 4 && copy.values[1] == 7);
}
```

## 常见误区 / Pitfalls

把字段公开不等于调用者可以随意修改计数；修改会破坏不变量。另一误区是用特殊整数表示失败，因为所有整数都可能是合法栈元素。本例用布尔状态和输出参数分开表达。接口抽象也不自动保证线程安全。

English: Exposed fields must not be mutated arbitrarily. A sentinel integer cannot represent failure safely when every integer is valid data, so status and output are separate. Abstraction alone does not provide thread safety.

## 三道自测及答案 / Three checks with answers

1. 满栈压入失败后数量是多少？ *What is the count after a failed full-stack push?*
2. 为什么先检查空栈再递减？ *Why check emptiness before decrementing?*
3. 改成链表后调用者必须改吗？ *Must clients change for a linked implementation?*

<details>
<summary>核对三题 / Check your reasoning</summary>

1. 仍为2。 *Still two.*
2. 避免计数下溢和无效访问。 *To avoid count underflow and invalid access.*
3. 若契约不变且表示隐藏，通常不需要。容量语义改变仍需说明。 *Usually not with a preserved contract and hidden representation, but changed capacity semantics must be documented.*

</details>

### 换一种栈顶表示 / A different representation

容量仍为 2。旧实现保存元素个数 n，新实现用有符号整数 t 记录栈顶下标，空栈为 −1。照顺序执行 `push(0), push(8), push(9), pop(), push(3), pop(), pop(), pop()`。

逐步列出 n、t 和弹出值。最后一次失败时，约定保留调用者上一次成功取得的值。若仅比较 n 和 t 的变化，会漏掉什么错误？

*Trace the count, top index and outputs. A failed pop must preserve the previous output. What bug could the two counters miss?*

<details>
<summary>核对变式 / Check the variation</summary>

先写对应关系 `n = t + 1`，包括空栈。满栈时 n 为 2，t 为 1。

|完成操作|n|t|结果|
|---|---:|---:|---|
|压 0|1|0|成功|
|压 8|2|1|成功|
|压 9|2|1|失败|
|弹出|1|0|8|
|压 3|2|1|成功|
|弹出|1|0|3|
|弹出|0|−1|0，成功|
|弹出|0|−1|失败，输出仍为 0|

若第三步错误地覆盖了 8 却保持两个计数不变，第四步会返回 9。计数关系成立仍不足以证明栈的行为正确。最后两步的输出都为 0，还得比较状态。

*Both counters can look right after an illegal overwrite. Check the popped values 8, 3, 0 and distinguish the final failure from a successful zero.*

</details>

## 结构体值与不变量证明（C-STRUCT补充）

学习问题：怎样把字段组合成一个具有语义约束的对象，并说明操作为何保持约束？编译器只知道count的类型，不知道它最大应为2。设操作前长度为k，压入要求k<2，所以下标k有效；保存新元素后，长度成为k+1≤2。弹出要求k>0，读取k−1有效，留下的前k−1项不变。失败分支在任何写入之前返回。

此处结构体含内嵌数组，`Stack copy = s` 复制成员值；测试确认原栈弹空不影响副本。若数组改成指针，赋值只复制地址而不复制所指数据，所有权规则必须重设。结构体可能有填充字节，不能用memcmp替代字段的语义相等。布局与文件格式留给C-REPRESENTATION，不在此重写。

公开字段使调用者能够破坏不变量，不能把类型正确当作状态正确。本实现不接受count>2；不要运行这种输入观察是否越界。大型接口可隐藏表示，但本例没有为封装引入动态分配。

### 新练习

1. `out`指向`s.values[0]`时，弹出满栈会破坏什么承诺？
2. 栈弹空后旧值仍在数组里，是否违反栈语义？若值是秘密信息呢？
3. 怎样解释测试里的copy没有跟随s变空？改成持有动态数组的指针后仍能直接类推吗？

### 答案

<details>
<summary>核对上一组练习</summary>

1. 会把栈顶值写入仍属于栈的第一项，破坏剩余前缀不变的承诺。因此输入契约不仅要求有效指针，还要求输出不与内部成员别名。
2. 不违反。本模型仅把前count项视为内容；它不保证秘密擦除，后者需单独规定安全存储和生命周期。
3. 内嵌数组作为结构体成员被复制，两个数组对象独立；指针成员仅复制指针值，所指对象仍可能共享，不能类推为深拷贝。

</details>

### 新增来源与覆盖边界

实际读取本地《Modern C (C23 public edition) — Jens Gustedt.pdf》§6.3，PDF100、102／书页88、90，支持结构体赋值、异构/嵌套成员与填充。仅这些部分记为书单5正文覆盖。原有栈例保留，新增证明、复制检查与别名反例为独立推导。Moffat原书仍未下载；书单1及其他未读关联书目仍为独立主题讲解，非原书摘要。保留双语正文，新增部分中文为主。

<details>
<summary>编写依据与参考范围</summary>

对应 Programming, Problem Solving, and Abstraction with C。原书未下载；本文根据题名独立编写，不是原书摘要。只讨论固定容量栈如何把问题接口与内部表示分开，不推测原书章节。

English: This independently authored note accompanies the listed Moffat title, whose text is unavailable. It covers a fixed-capacity stack and does not claim to summarize the book or its chapters.

</details>
