# 局部反转 · 独立题参考解

[回到单链表独立题](../../知识体系补全/算法推演/list.md#practice)

原来是 `A → B → C`。反转前两个节点后，`prev` 指向 `B → A`，`curr` 指向 C。原来的头 A 已经成为反转段的尾。让它指向 C 就能接回后缀。新链为 `B → A → C`。A 和 B 都存 7，所以值的序列看不出这次交换。

```python
class Node:
    def __init__(self, value, following=None):
        self.value = value
        self.next = following


def reverse_prefix(head, k):
    if head is None or k == 0:
        return head
    prev, curr = None, head
    while curr is not None and k > 0:
        saved = curr.next
        curr.next = prev
        prev = curr
        curr = saved
        k -= 1
    head.next = curr
    return prev


c = Node(9)
b = Node(7, c)
a = Node(7, b)
assert reverse_prefix(None, 2) is None
assert reverse_prefix(a, 0) is a and a.next is b
result = reverse_prefix(a, 2)
assert result is b and b.next is a and a.next is c and c.next is None
assert reverse_prefix(result, 8) is c
assert c.next is a and a.next is b and b.next is None
print("PASS")
```

k 为 0 时要提前返回。否则循环一次也没执行，直接写 `head.next = curr` 会把头节点接到自己。最多处理 k 和链长 n 中较小的那个数目的节点，额外空间 O(1)。

**再测一次**　用四张不同的卡，只反转第一张。哪个赋值暂时断开了链，哪个赋值又把链恢复原样？
