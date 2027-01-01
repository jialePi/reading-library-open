"""带重复次数、子树大小的 AVL。只处理整数键，节点不能跨树共享。"""

from dataclasses import dataclass


@dataclass
class Node:
    key: int
    count: int = 1
    left: "Node | None" = None
    right: "Node | None" = None
    h: int = 1
    size: int = 1


def height(t):
    return 0 if t is None else t.h


def size(t):
    return 0 if t is None else t.size


def pull(t):
    t.h = 1 + max(height(t.left), height(t.right))
    t.size = t.count + size(t.left) + size(t.right)
    return t


def balance(t):
    return height(t.left) - height(t.right)


def rotate_left(t):
    child = t.right
    t.right = child.left
    child.left = pull(t)
    return pull(child)


def rotate_right(t):
    child = t.left
    t.left = child.right
    child.right = pull(t)
    return pull(child)


def fix(t):
    """子树已平衡。单次插入、删除至多使两侧高度差变成 2。"""
    pull(t)
    if balance(t) > 1:
        if balance(t.left) < 0:
            t.left = rotate_left(t.left)
        return rotate_right(t)
    if balance(t) < -1:
        if balance(t.right) > 0:
            t.right = rotate_right(t.right)
        return rotate_left(t)
    return t


def insert(t, key):
    if t is None:
        return Node(key)
    if key < t.key:
        t.left = insert(t.left, key)
    elif key > t.key:
        t.right = insert(t.right, key)
    else:
        t.count += 1
    return fix(t)


def pop_min(t):
    """整组摘下最小键，返回剩余树、该键和它原有的全部份数。"""
    if t.left is None:
        return t.right, t.key, t.count
    t.left, key, count = pop_min(t.left)
    return fix(t), key, count


def discard(t, key):
    """删去一份。不存在时保持内容不变。"""
    if t is None:
        return None
    if key < t.key:
        t.left = discard(t.left, key)
    elif key > t.key:
        t.right = discard(t.right, key)
    elif t.count > 1:
        t.count -= 1
    elif t.left is None:
        return t.right
    elif t.right is None:
        return t.left
    else:
        t.right, t.key, t.count = pop_min(t.right)
    return fix(t)


def copies(t, key):
    while t is not None:
        if key == t.key:
            return t.count
        t = t.left if key < t.key else t.right
    return 0


def before(t, key):
    """严格小于 key 的份数。"""
    result = 0
    while t is not None:
        if key <= t.key:
            t = t.left
        else:
            result += size(t.left) + t.count
            t = t.right
    return result


def kth(t, k):
    """从第 1 份开始编号。"""
    if not 1 <= k <= size(t):
        raise IndexError(k)
    while t is not None:
        skip = size(t.left)
        if k <= skip:
            t = t.left
        elif k <= skip + t.count:
            return t.key
        else:
            k -= skip + t.count
            t = t.right
    raise AssertionError("子树大小不一致")


def between(t, low, high):
    if low > high:
        return 0
    return before(t, high) + copies(t, high) - before(t, low)


def build(values):
    t = None
    for key in values:
        t = insert(t, key)
    return t


def audit(root):
    """独立重算。严格区间能抓出后继残留，seen 能抓出意外共享的节点。"""
    seen = set()

    def visit(t, low, high):
        if t is None:
            return 0, 0
        assert id(t) not in seen and t.count > 0
        seen.add(id(t))
        assert low is None or low < t.key
        assert high is None or t.key < high
        lh, ls = visit(t.left, low, t.key)
        rh, rs = visit(t.right, t.key, high)
        assert abs(lh - rh) <= 1
        h, n = max(lh, rh) + 1, ls + rs + t.count
        assert (t.h, t.size) == (h, n)
        return h, n

    return visit(root, None, None)


def compare(t, values):
    """测试用的慢速核对，不计入查询的路径成本。"""
    expected = sorted(values)
    assert audit(t)[1] == len(expected)
    assert [kth(t, k) for k in range(1, len(values) + 1)] == expected
    for x in range(-1, 5):
        assert copies(t, x) == values.count(x)
        assert before(t, x) == sum(y < x for y in values)
    for k in (0, len(values) + 1):
        try:
            kth(t, k)
        except IndexError:
            continue
        raise AssertionError(f"没有拒绝越界位置 {k}")


def test_operations():
    from itertools import permutations, product
    from random import Random

    # 四类插入旋转和小规模删除顺序。每次都把树与一份列表比较。
    tests = 0
    for keys in permutations(range(4)):
        for order in permutations(range(4)):
            t = None
            values = []
            for key in keys:
                t = insert(t, key)
                values.append(key)
                compare(t, values)
            for key in order:
                t = discard(t, key)
                values.remove(key)
                compare(t, values)
            tests += 1

    # 短序列允许重复、空树删除、删除不存在的键与负数键。
    actions = list(product((insert, discard), range(-1, 2)))
    for ops in product(actions, repeat=5):
        t = None
        values = []
        for action, key in ops:
            t = action(t, key)
            if action is insert:
                values.append(key)
            elif key in values:
                values.remove(key)
        compare(t, values)
        tests += 1

    # 较长的固定随机序列，隔一段全查一次。
    rng = Random(42)
    t, values = None, []
    for i in range(3000):
        x, a, b = (rng.randint(-80, 80) for _ in range(3))
        if rng.randrange(2):
            t = insert(t, x)
            values.append(x)
        else:
            t = discard(t, x)
            if x in values:
                values.remove(x)
        assert between(t, a, b) == sum(a <= y <= b for y in values)
        if i % 50 == 0:
            compare(t, values)
    compare(t, values)
    print("短序列", tests, "组，另核对连续 3000 次修改和区间查询")


def main():
    minimum = [0, 1]
    while minimum[-1] <= 54:
        minimum.append(1 + sum(minimum[-2:]))
    assert minimum[-2:] == [54, 88] and len(minimum) - 2 == 8
    print("第 1 组  从高度 0 开始的最少节点数", minimum)

    tree = build([50, 20, 70, 10, 40, 60, 80, 5, 30, 45, 35, 30, 30])
    audit(tree)
    assert (tree.key, tree.left.size, tree.right.size) == (40, 7, 5)
    assert tree.left.right.right.key == 35 and tree.right.left.key == 45
    print("第 2 组  根、左份数、右份数", tree.key, tree.left.size, tree.right.size)

    tree = discard(build([40, 20, 70, 10, 30, 70]), 40)
    audit(tree)
    assert (tree.key, tree.right.key, tree.size) == (20, 70, 5)
    print("第 3 组  根、右孩子、总份数", tree.key, tree.right.key, tree.size)
    tree = build([20, 10, 30, 5, 15, 25, 40, 27])
    assert size(discard(tree, 26)) == 8
    tree = discard(tree, 20)
    assert audit(tree) == (3, 7) and tree.key == 25 and tree.right.left.key == 27

    values = [12, 4, 20, 2, 9, 16, 22, 2, 9, 9, 12, 16, 16, 16]
    tree = discard(build(values), 9)
    values.remove(9)
    compare(tree, values)
    assert (kth(tree, 11), before(tree, 20)) == (16, 11)
    print("第 4 组  第 11 份、严格小于 20 的份数", kth(tree, 11), before(tree, 20))
    sample = build([2, 2, 4, 6, 6, 6])
    assert [between(sample, a, b) for a, b in [(6, 6), (3, 5), (6, 2)]] == [3, 1, 0]

    values = [3, 10, 2, 5, 11, 4, 7, 6, 9, 1, 12, 8, 4, 4, 8]
    tree = build(values)
    assert (tree.key, tree.left.key, tree.right.key) == (5, 3, 10)
    assert audit(tree) == (5, 15)
    tree = discard(tree, 3)
    values.remove(3)
    compare(tree, values)
    assert (tree.key, tree.left.size, tree.right.size) == (7, 7, 6)
    assert (tree.h, kth(tree, 8), before(tree, 9)) == (4, 7, 10)
    print("第 30 天  高度、第 8 份、严格小于 9 的份数", tree.h, kth(tree, 8), before(tree, 9))
    test_operations()


if __name__ == "__main__":
    main()
