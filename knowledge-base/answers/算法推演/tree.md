# 最近叶子 · 独立题参考解

[回到二叉树独立题](../../知识体系补全/算法推演/tree.md#practice)

按题目顺序，答案为 0、1、3、2。第三棵树中，唯一的叶子是 3，路径为 `1 → 2 → 3`。根 1 的左边没有孩子，不能把那里的空位置当作叶子。第四棵树可走 `3 → 9`。

```python
class Node:
    def __init__(self, value, left=None, right=None):
        self.value = value
        self.left = left
        self.right = right


def min_depth(node):
    if node is None:
        return 0
    if node.left is None:
        return 1 + min_depth(node.right)
    if node.right is None:
        return 1 + min_depth(node.left)
    return 1 + min(min_depth(node.left), min_depth(node.right))


assert min_depth(None) == 0
assert min_depth(Node(1)) == 1
assert min_depth(Node(1, None, Node(2, None, Node(3)))) == 3
root = Node(3, Node(9), Node(20, Node(15), Node(7)))
print(min_depth(root))
```

叶子的左右孩子都是空，第一条检查孩子的分支就会算出 `1 + 0`。只有一个孩子时只能朝它走。两个孩子都存在时，才可以在两条真实路径中选短的。时间 O(n)，调用栈额外空间 O(h)。

**再测一次**　把第三棵树左右镜像，重写测试。若程序只考虑缺左孩子，哪一步会出错？
