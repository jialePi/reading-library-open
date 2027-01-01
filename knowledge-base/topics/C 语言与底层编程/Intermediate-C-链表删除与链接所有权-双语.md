# Intermediate C：链表删除与链接更新 / Linked-list deletion and link updates

从无环单链表中删除第一个匹配节点。目标是让前一个链接指向正确的后继，并分清谁负责释放节点。

## 核心知识 / Core ideas

删除节点需要更新“指向它的链接”。这个链接可能是头指针，也可能是前驱的next字段。用指向链接的指针统一处理两种情况。先保存并接回后继，再释放被删除节点；释放后不能读取其next。

English: Deletion updates the link that points to the node: either the head pointer or a predecessor's next field. A pointer to that link handles both cases. Reconnect the successor before freeing the removed node; never read its next field after release.

## 具体例子 / Example

契约要求节点独立动态分配且由链表拥有，外部观察者不能在删除后使用被删除节点。下面构造两节点链表，检查头部、未命中与清空路径。

English: Nodes must be separately allocated and owned by the list. External observers must not use a deleted node afterward. The example checks head deletion, a missing key and deletion of the final node.

```c
#include <assert.h>
#include <stdbool.h>
#include <stdlib.h>
typedef struct Node { int value; struct Node *next; } Node;
static bool erase_first(Node **head, int key) {
    Node **link = head;
    while (*link && (*link)->value != key) link = &(*link)->next;
    if (!*link) return false;
    Node *victim = *link;
    *link = victim->next;
    free(victim);
    return true;
}
int main(void) {
    Node *a = malloc(sizeof *a), *b = malloc(sizeof *b);
    if (!a || !b) { free(a); free(b); return 1; }
    *a = (Node){4, b}; *b = (Node){7, NULL};
    bool removed = erase_first(&a, 4);
    assert(removed);
    assert(a == b && a->value == 7);
    removed = erase_first(&a, 99);
    assert(!removed);
    removed = erase_first(&a, 7);
    assert(removed && a == NULL);
    removed = erase_first(&a, 7);
    assert(!removed);
    return removed ? 1 : 0;
}
```

## 常见误区 / Pitfalls

定义 `NDEBUG` 时 `assert` 不会计算括号里的表达式。因此删除动作单独执行，断言只检查结果。练习时保留断言。

只改局部head副本不能改变调用者头指针；双重指针使函数能够更新它。删除首个匹配不等于删除全部匹配。这个接口假定无环且没有共享节点，否则遍历与释放责任需要重新设计。

English: Updating a local copy of head cannot update the caller's head; a pointer-to-pointer permits that update. Removing the first match is not removing all matches. Cycles and shared nodes violate the assumed ownership and traversal model.

## 三道自测及答案 / Three checks with answers

1. 删除头节点时更新哪个链接？ *Which link changes for head deletion?*
2. 为什么不能先free再取next？ *Why not free before reading next?*
3. 找不到目标时改变链表吗？ *Does a missing target change the list?*

<details>
<summary>核对三题 / Check your reasoning</summary>

1. 调用者的头指针。 *The caller's head pointer.*
2. 释放后访问节点是无效访问。 *Access after release is invalid.*
3. 不改变，返回false。 *No. It returns false.*

</details>

### 连续命中时谁还持有下一条链接？ / Which link comes next?

四个节点名为 A、B、C、D，按这个顺序串成链，值依次为 `2, 4, 4, 5`。现在把契约改为删除所有值为 4 的节点。每删一个，就在纸上更新一个箭头。

从 B 刚被移除的时刻开始画。若每次移除后都沿链多走一步，再开始比较，会留下哪个本应移除的节点？如何让开头两个节点同样命中时也成立？

*Draw the links after removing B. Explain the skipped match and cover two consecutive matches at the head.*

<details>
<summary>核对变式 / Check the variation</summary>

移除 B 后，`A.next` 已指向 C，链为 `A → C → D`。此时待检查的仍是 `A.next` 指向的对象。若直接向后走到 `C.next`，就会从 D 开始比较，漏掉 C。

记住“下一次要检查的链接位置”。命中时让这个位置指向后继，保持位置不动。未命中时才移动到当前节点的下一条链接。每一步都减少一个尚未决定去留的节点。

测试 `4, 4, 5` 时，前两次都更新调用者的头链接，最后只剩值 5。再试空链和全命中链。要同时核对留下节点的身份、先后次序和移除次数。

*After B leaves, inspect A’s link again. Advance only after keeping a node. At the head, update the same head link twice.*

</details>

<details>
<summary>编写依据与参考范围</summary>

对应 Yung-Hsiang Lu 的 Intermediate C Programming。未下载原书；本文独立编写，不是章节摘要。仅处理无环单链表删除首个匹配节点，不扩展到并发链表。

English: An independent note for the unavailable Intermediate C Programming. It covers deleting the first matching node from an acyclic singly linked list, not concurrent lists or a chapter summary.

</details>

**返回 COMP9024**　[2026 T2 第 03 周](../../COMP9024.md#2026-t2-第-03-周) · [2025 T2 第 03 周](../../COMP9024.md#2025-t2-第-03-周)
