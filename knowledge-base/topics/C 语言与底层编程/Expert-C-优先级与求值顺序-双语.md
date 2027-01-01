# Expert C：优先级与求值顺序 / Precedence and evaluation order

同一行 C 代码里，运算符的优先级能决定哪个函数先执行吗？以下例子使用 C11 的规则。

## 核心知识 / Core ideas

学习目标：把“如何分组”“哪些求值必须发生”“哪些先后有保证”分开判断。前置：运算符、函数调用、自增、指针。

English: Distinguish grouping, whether an operand is evaluated, and guaranteed sequencing. Prerequisites: operators, calls, increment and pointers. This existing note serves pilot books 1, 2 and 5 without adding books; its filename and earlier Expert C association are retained.

优先级决定表达式怎样分组，不一般决定子表达式先算哪个。给函数的实参加括号不能指定它们按从左到右执行。若同一标量的修改与另一访问缺乏要求的排序，可能产生未定义行为；不要通过一次运行输出来推导语言保证。把依赖步骤拆成完整语句更容易说明契约。

English: Precedence determines grouping, not generally which operand runs first. Parenthesizing arguments does not force left-to-right argument evaluation. Unsequenced conflicting accesses to a scalar can cause undefined behavior; one observed run is not a language guarantee. Separate dependent actions into full statements.

## 具体例子 / Example

希望构造十位是旧计数、个位是下一计数的两位数，明确保存两个值再调用函数。不要把两次自增塞进同一个调用的不同参数。计数限定在本例小值范围，避免引入其他整数问题。

English: To build a two-digit value from the old counter and the next counter, save the values in separate statements. Do not place both increments in separate arguments of one call. The example uses small values to avoid unrelated integer issues.

```c
#include <assert.h>
static int pair(int a, int b) { return 10 * a + b; }
int main(void) {
    int i = 2;
    int a = i++;
    int b = i++;
    assert(pair(a, b) == 23);
    assert(i == 4);
    int *p = 0;
    assert(!(p != 0 && *p == 1));
    int calls = 0;
    int selected = (p != 0) ? *p : ++calls;
    assert(selected == 1 && calls == 1);
    int j = 0;
    int last = (j = 2, j + 3);
    assert(last == 5 && j == 2);
}
```

空指针断言展示逻辑与的短路性质：左侧为假，不执行右侧解引用。这是该运算符的特定保证，不能推广给所有运算符。

English: The null-pointer assertion illustrates logical AND short-circuiting: the false left operand prevents the dereference. This is a specific operator guarantee, not a rule for all operators.

补充的条件表达式只求值选中的分支，所以不解引用p且calls增加一次。括号中的逗号是运算符，先完成赋值再求右侧值；函数实参之间的逗号只是分隔符，不提供这个保证。这里展示逗号只是为了辨认语义，日常代码仍优先写成独立语句。

English: The added conditional expression evaluates only its selected branch, avoiding dereferencing p and incrementing calls once. The parenthesized comma is an operator: assignment finishes before evaluating the right operand. Argument-separating commas do not provide that guarantee. This illustrates semantics; separate statements remain preferable in ordinary code.

## 常见误区 / Pitfalls

括号不是通用排序屏障，编译器没有警告也不表示行为有定义。位运算与和逻辑与不同，不能拿前者替代后者来保护空指针解引用。也不要执行故意未定义的例子，再将结果当测试预期。

English: Parentheses are not a general sequencing barrier, and no compiler warning does not imply defined behavior. Bitwise AND cannot replace logical AND as a null-dereference guard. Do not execute undefined examples and promote their output into a test oracle.

## 三道自测及答案 / Three checks with answers

1. 优先级高就先执行吗？ *Does higher precedence mean earlier execution?*
2. 分成语句后i是多少？ *What is i after the separate statements?*
3. 为什么空指针没有被解引用？ *Why is null not dereferenced?*

<details>
<summary>核对三题 / Check your reasoning</summary>

1. 不能这样推断。优先级决定表达式如何分组。 *Not generally. It specifies grouping.*
2. 4。 *Four.*
3. 逻辑与左边是假，右边不求值。 *The false left operand short-circuits the right operand.*

</details>

### 右边一定被调用吗？ / Is the right side evaluated?

把 `read_ok()` 想成每调用一次就写一条日志、总是返回 1 的函数。各行从空日志独立开始。

```c
int a = 1 || (0 && read_ok());
int b = (1 || 0) && read_ok();
int c = 0 || 1 && read_ok();
```

先给第三行补上不改变意义的括号。再分别写出三个变量的值和各行日志条数。只比较最后变量的值，能发现第一行和第二行的区别吗？

*Parenthesize the third expression, then report both the value and the call count for each line.*

<details>
<summary>核对变式 / Check the variation</summary>

第三行按 `0 || (1 && read_ok())` 分组。C 的 `&&` 比 `||` 结合得更紧。接着才逐项看求值规则。

- 第一行的 `||` 左侧为真，整个右侧跳过。值为 1，无日志。
- 第二行的括号产生真值。外层 `&&` 必须看右边是否也真。值为 1，有一条日志。
- 第三行的 `||` 左侧为假，必须算右侧。`&&` 左侧为真，又必须调用函数。值为 1，有一条日志。

三个结果相同，调用次数为 0、1、1。若契约还包含可观察的调用，测试也要核对日志。

*The results are identical. The call counts are 0, 1 and 1. Precedence gives the groups and short-circuit rules give the trace.*

</details>

## 推理练习与限制 / Reasoning exercise and limits

假定i初始为2，pair不修改任何外部状态。比较`pair(i++, i++)`与上面先存a、b的版本：前者能否把23或32列为合法预期？给两个实参加括号能否修复？

English: With i initially 2 and pair having no external side effects, compare `pair(i++, i++)` with the separate a and b statements above. Are 23 and 32 valid expected results for the former? Would parenthesizing both arguments fix it?

<details>
<summary>核对推理 / Check your reasoning</summary>

前者在C11中对同一标量有未排序的两次修改，是故意有错的未定义行为表达式，不运行，也不能把可能观察到的23或32当作合法答案。括号不修复排序；独立语句版本保证23，最终i为4。另一方面，仅仅没有指定先后并不自动等于未定义行为：若两个调用独立、无冲突且各自合法，先后不定也可能不影响最终结果。

English: In C11 the former has two unsequenced modifications to the same scalar and is intentionally undefined; do not execute it or treat observed 23 or 32 as valid answers. Parentheses do not fix sequencing. Separate statements guarantee 23 and final i=4. Unspecified order alone does not imply undefined behavior: independent valid calls with no conflicts may give the same result in either order.

</details>

本节不覆盖原子操作、线程间同步或C++版本差异。短路保护只排除被跳过表达式的风险，不能保证实际执行的分支不存在溢出、悬空指针等其他错误。

English: This section excludes atomic operations, inter-thread synchronization and C++ version differences. Short-circuiting avoids hazards in skipped expressions, but does not prove that executed branches are free from overflow, dangling pointers or other errors.

<details>
<summary>编写依据与参考范围</summary>

对应 Expert C Programming: Deep C Secrets。原书未下载；独立笔记，不是原书摘要。本文采用C11模型，不把C++的规则搬到C。规则参考：[WG14关于求值排序的讨论](https://www.open-std.org/jtc1/sc22/wg14/www/docs/n1252.htm)，用于区分表达式结构与执行次序，并非引用其全部提案为最终标准。

English: An independent note for the unavailable Expert C Programming. It uses a C11 model, not C++ rules. The linked WG14 discussion provides background on expression sequencing; its proposals are not treated wholesale as final standard wording.


编写时参考了取《Modern C (C23 public edition) — Jens Gustedt.pdf》4.6，PDF52–53页／书页40–41，核实短路、逗号运算符及函数实参未规定的求值先后。仅记为书单5的局部正文覆盖；书单1、2及Expert C均非原书摘要。示例与练习为自设计，仍采用C11可编译子集。

English: Modern C section 4.6, physical PDF pages 52–53 / printed 40–41, was read for short-circuiting, the comma operator and unspecified argument evaluation order. This is partial body coverage for book 5 only, not a summary of books 1, 2 or Expert C. Examples and exercises are original and use a C11-compatible subset.

</details>
