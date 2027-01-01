# Reese：动态内存与所有权契约 / Dynamic memory and ownership contracts

函数申请了一块数组，把同一个地址保存在两个指针中。离开函数时，应该释放零次、一次还是两次？先找出数组的所有者，再判断哪一步转交了责任。

**前置要求**：理解指针、数组长度与函数返回值。

---

## 1. 生存期与所有权：指针变量 ≠ 它指向的内存

在 C 语言中，动态内存由显式释放（如 `free`）结束生存期；指针变量本身离开作用域时，**并不会自动释放它指向的堆内存**。

因此，任何返回动态内存的接口都必须明确三件事：
1. **谁负责释放**（所有权归调用者还是被调用者）；
2. **失败如何表示**（返回 `NULL` 还是额外返回状态码）；
3. **长度由谁保存**（动态数组本身不记录元素个数）。

> **常见误区**：把指针赋值给另一个变量（`int *alias = p;`）只是**复制了访问地址**，创建出一个“别名（alias）”，既没有复制数组内容，也没有增加一次释放义务。

---

## 2. 具体例子：全零整数数组的所有权转移

下面的 `make_zeros` 函数负责分配一个长度为 `n` 的全零 `int` 数组：
- **输入与失败契约**：约定 `n == 0` 时返回 `NULL`；`n > 0` 时若乘法溢出或 `malloc` 失败也返回 `NULL`；
- **所有权转移**：只要返回非空指针，释放责任就正式移交给调用者；
- **显式初始化**：`malloc` 返回的内存内容是未初始化的，不能假设里面是 0，必须显式清零。

```c
#include <assert.h>
#include <stddef.h>
#include <stdint.h>
#include <stdlib.h>
static int *make_zeros(size_t n) {
    if (n == 0 || n > SIZE_MAX / sizeof(int)) return NULL;
    int *p = malloc(n * sizeof *p);
    if (p == NULL) return NULL;
    for (size_t i = 0; i < n; ++i) p[i] = 0;
    return p;
}
int main(void) {
    assert(make_zeros(0) == NULL);
    int *p = make_zeros(3);
    if (p == NULL) return 1;
    assert(p[0] == 0 && p[1] == 0 && p[2] == 0);
    int *alias = p;
    alias[1] = 7;
    assert(p[1] == 7);
    free(p);
    p = NULL;
    /* alias is now dangling; do not access or free through it. */
}
```

保存为 `zeros.c`。用 `cc -std=c11 -Wall -Wextra -Werror -pedantic zeros.c -o zeros && ./zeros && echo PASS` 检查成功路径。预期打印 `PASS`。指针 `alias` 只借用数组，调用者 `main` 负责一次释放。

### 常见误区
- **置空一个指针不会更新其他别名**：`free(p); p = NULL;` 之后，`alias` 成为**悬空指针（dangling pointer）**，其值不再确定。不要读取、比较、解引用这个旧指针值或用它再次 `free`。
- **不能返回局部自动数组的地址**：局部数组在函数返回后生存期即结束，把它的地址返回给调用者不会把它变成动态存储。
- **`NULL` 语义合并的代价**：本例用 `NULL` 同时表示“长度为 0”和“分配失败”，接口简单但丢失了失败原因；如果调用者需要区分两者，应改为通过参数或返回值传递明确的状态码。

---

## 3. 多步分配的失败路径与清理模型

现在要求先申请资源 A，再申请 B。约定两项都成功才转交给调用者。先列出每条路径上实际到手的资源，再决定谁来释放。

|分支|返回前到手的资源|函数负责|调用者负责|
|---|---|---|---|
|A 失败|无|返回失败|无|
|A 成功，B 失败|A|释放 A，返回失败|无|
|都成功|A 和 B|移交 A 和 B|本例按 B、A 的顺序释放|

`free(NULL)` 安全且什么也不做。重复释放同一块内存却是未定义行为。只数源代码里 `malloc` 和 `free` 各写几次，看不出某条早退路径有没有遗漏。

下面用一段不调用真实分配器的 Python 故障注入模型来验证这套责任账本（`fail_at=0` 表示全成功，`1` 或 `2` 表示对应步骤失败）：

```python
def check_cleanup(fail_at):
    assert fail_at in (0, 1, 2)
    live = set()
    def acquire(i):
        if i == fail_at:
            return None
        live.add(i)
        return i
    def release(i):
        if i is not None:
            assert i in live
            live.remove(i)
    a = acquire(1)
    if a is None:
        assert not live
        return False
    b = acquire(2)
    if b is None:
        release(a)
        assert not live
        return False
    # Ownership transfers to the caller, which releases both resources.
    release(b)
    release(a)
    assert not live
    return True

assert [check_cleanup(i) for i in (0, 1, 2)] == [True, False, False]
```

> **适用边界**：本节只讨论单线程下的唯一释放责任与临时借用别名，不涵盖共享引用计数或 `realloc`。此外，C 示例虽然写了 `malloc` 失败分支，但一次正常运行的测试不会触发它，不能把“正常跑通”当成“失败路径已测”。若释放后仍需使用数据，必须在释放前把数据复制到另一个有效对象中。

---

## 4. 自测与练习

**先思考答案，再展开核对：**
1. 为什么通过 `alias[1] = 7` 修改数据后，`p[1]` 的值也会跟着变成 `7`？
2. 既然 `p` 和 `alias` 都指向同一块内存，释放时应该对它们各调用一次 `free` 吗？
3. `malloc` 成功返回非空指针，是否意味着数组元素已经全都是 `0`？
4. **进阶推理**：如果 `A` 成功、`B` 失败后直接 `return` 会发生什么？如果一个接口选择“把 `A` 交给调用者同时报告失败”，这总是错的吗？

**再加一步**　加入资源 C，仍要求全部成功才转交。画一行“C 申请失败”的记录，写出申请结果、释放顺序和调用者责任。给 Python 模型加上 `fail_at=3`，检查 `live` 最后为空。

<details>
<summary>点击查看自测答案</summary>

1. 因为 `p` 和 `alias` 保存的是同一个地址，访问的是同一块动态数组。
2. **不应该**。同一块动态分配的内存只能释放一次；重复释放属于未定义行为。
3. **不是**。`malloc` 不保证清零，因此示例通过循环显式初始化每个元素。
4. **进阶推理**：若 `A` 既未释放又未转交就直接返回，就会造成内存泄漏。允许返回部分结果的接口可以转交 `A`，但必须在契约中明确“调用者在失败时也负责释放 `A`”；这与本节“全部成功才转交”的契约不同，不能悄悄混用。

C 申请失败时，函数手上有 A、B，依次调用 `release(b)`、`release(a)` 再返回 `False`。调用者无须释放。成功时调用者按 C、B、A 释放。把开头的合法值扩至 `(0, 1, 2, 3)`，四次调用结果应为 `[True, False, False, False]`。

</details>

---

<details>
<summary>英文对照与来源说明 / English Summary & Provenance</summary>

- **来源与范围**：
  - 对应 *Understanding and Using C Pointers*。原书未下载；本文独立编写，不是作者内容的摘要，聚焦动态数组的创建、释放与别名，不涉及复杂指针声明或指针算术全规则。
  - 复用此主笔记关联试点 1、2、5，保留文件名与旧来源，不新增书目。
  - 实际读取本地《Modern C (C23 public edition) — Jens Gustedt.pdf》13.1，PDF 第 208、212、216 页（书页 196、200、204）：分配后的初始化、空指针失败、释放匹配及非法释放的限制。这仅构成书单 5 的局部正文覆盖；书单 1、2 及原关联 Reese 仍为独立讲解，不是原书摘要。文中测试与清理推导为自设计内容。
- **English Summary**：
  - *Scope*: This independent note accompanies the unavailable *Understanding and Using C Pointers*. It focuses on dynamic array creation, release and aliases, not a summary of the author or a complete treatment of pointer arithmetic. Modern C section 13.1 was read from the local PDF at physical pages 208, 212 and 216 (printed 196, 200 and 204): initialization, null failure results, matched release and invalid releases (partial body coverage for book 5 only).
  - *Core ideas*: Dynamically allocated storage remains alive until released; a pointer variable going out of scope does not free its pointee. An interface must specify the owner, failure behavior and length tracking. Copying a pointer creates an alias, not an array copy or another independent obligation to free it.
  - *Worked example*: `make_zeros` returns null for zero length or failure, and transfers release responsibility on nonnull return after checking multiplication overflow and initializing elements to zero.
  - *Pitfalls*: Nulling one pointer after freeing leaves aliases dangling. Returning the address of a local automatic array does not turn it into dynamic storage. Using null for both zero length and failure loses information; use a status code if callers must distinguish them.
  - *Failure paths & limits*: Track acquired-but-untransferred resources along every execution path; `free(NULL)` is a no-op but does not legitimize double release. Scope excludes multithreading, reference counting, and `realloc`.

</details>

<!-- reading-path -->

---

[M01 · 第 5/7 讲](../../知识体系补全/30模块核心路线.md#m01)　·　[上一讲 · 作用域与对象生存期](作用域与对象生存期.md)　·　[下一讲 · 模块声明定义与接口契约（双语）](模块声明定义与接口契约-双语.md)

<!-- /reading-path -->
