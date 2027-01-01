"""M19 的三个教学模型。各例独立复算，只检查这里列出的输入。"""
from itertools import product
from operator import add, mul


def arithmetic():
    # 树用整数或 (运算符, 左树, 右树)。证据用 (声称的值, 两份子证据...)。
    operations = {"+": add, "*": mul}

    def value(tree):
        if isinstance(tree, int):
            return tree
        op, left, right = tree
        return operations[op](value(left), value(right))

    def accepts(tree, proof):
        if isinstance(tree, int):
            return proof == (tree,)
        op, left, right = tree
        result, p, q = proof
        return (result == operations[op](p[0], q[0])
                and accepts(left, p) and accepts(right, q))

    tree = ("+", 2, ("*", 3, 4))
    valid = (14, (2,), (12, (3,), (4,)))
    forged = (15, (2,), (13, (3,), (4,)))
    assert value(tree) == valid[0] and accepts(tree, valid)
    assert not accepts(tree, forged)
    print(f"推导核对  2 + 3 × 4 = {value(tree)}，拒绝把乘积改成 13、根改成 15 的证据")

    def step(node):
        op, left, right = node
        if not isinstance(left, int):
            return op, step(left), right
        if not isinstance(right, int):
            return op, left, step(right)
        return operations[op](left, right)

    middle = step(tree)
    assert middle == ("+", 2, 12) and step(middle) == 14
    print(f"从左到右归约  {tree} → {middle} → {step(middle)}")

    def optimize(node, children_first):
        if isinstance(node, int):
            return node
        op, a, b = node
        if not children_first and op == "+" and a == 0:
            return optimize(b, children_first)
        left = optimize(a, children_first)
        right = optimize(b, children_first)
        if children_first and op == "+" and left == 0:
            return right
        return op, left, right

    example = ("+", ("+", 0, 0), ("*", 2, 3))
    early, late = optimize(example, False), optimize(example, True)
    assert early == ("+", 0, ("*", 2, 3)) and late == ("*", 2, 3)
    assert value(early) == value(late) == 6
    print(f"消去左零  先看原根 {early}，先优化子树 {late}，两者都得 6")

    # 常量高度为零。每轮由上一轮的树组合出所有更高一层的可能。
    leaves = [0, 2]
    trees = leaves
    for _ in range(2):
        trees = leaves + list(product(operations, trees, trees))
    assert len(trees) == len(set(trees)) == 202
    for expr in trees:
        assert value(optimize(expr, True)) == value(expr), expr
    print(f"优化前后值相同  常量为 0 或 2，高度至多 2，共 {len(trees)} 棵树")


def liveness():
    # 同一轮只用上一轮的 IN，直到相邻两轮一致。
    def solve(graph, uses, defs):
        incoming = {block: set() for block in graph}
        while True:
            outgoing = {b: set().union(*(incoming[c] for c in graph[b])) for b in graph}
            updated = {b: uses[b] | (outgoing[b] - defs[b]) for b in graph}
            if incoming == updated:
                return incoming, outgoing
            incoming = updated

    graph = {"E": ["L", "R"], "L": ["J"], "R": ["J"], "J": []}
    uses = {"E": {"p"}, "L": {"a"}, "R": {"a"}, "J": {"x"}}
    defs = {"E": {"a"}, "L": {"x"}, "R": {"x"}, "J": {"y"}}
    before, after = solve(graph, uses, defs)
    assert before == {"E": {"p"}, "L": {"a"}, "R": {"a"}, "J": {"x"}}
    assert after == {"E": {"a"}, "L": {"x"}, "R": {"x"}, "J": set()}
    for block in graph:
        print("活跃分析 ", block, "入口", sorted(before[block]), "出口", sorted(after[block]))

    uses["L"].add("x")  # L 在重新定义 x 前，还要读一次旧的 x。
    before, after = solve(graph, uses, defs)
    assert before["E"] == {"p", "x"} and after["E"] == {"a", "x"}
    print(f"改成 L 先读 x  E 的入口需要 {sorted(before['E'])}，出口需要 {sorted(after['E'])}")

    loop = {"A": ["B"], "B": ["A", "exit"], "exit": []}
    before, after = solve(loop, {"A": set(), "B": {"q"}, "exit": set()},
                          {name: set() for name in loop})
    assert before["A"] == before["B"] == after["B"] == {"q"}
    print("含回边的循环  A 和 B 的入口都需要 q")


def merge():
    for p in (True, False):
        a = 2
        x = a + 1 if p else a + 2
        predecessor = "L" if p else "R"
        # 只记录实际走过的分支。若总取 x1，走 R 时就会读到未定义的名字。
        env = {"x1": a + 1} if p else {"x2": a + 2}
        incoming = {"L": "x1", "R": "x2"}[predecessor]
        x3 = env[incoming]
        folded = {"L": 3, "R": 4}[predecessor]
        assert x + 0 == x3 + 0 == folded
        print(f"汇合  {predecessor} → J  取 {incoming}，三种写法均返回 {folded}")
    a, b = 3, 4
    parallel = b, a
    a = b
    b = a
    assert parallel == (4, 3) and (a, b) == (4, 4)
    print(f"交换  先读两个旧值 {parallel}，直接顺序覆盖 {(a, b)}")


def frames():
    # 用 Python 的递归保存返回位置，只手工维护讲义中的值栈和基址。
    stack, returns = [], []

    def call(name, arity):
        base = len(stack) - arity
        if name == "main":
            stack.extend([10, 3])
            call("twice", 1)
            right = stack.pop()
            left = stack.pop()
            stack.append(left + right)
        elif name == "twice":
            stack.append(stack[base])
            call("inc", 1)
            call("inc", 1)
        else:
            assert name == "inc"
            stack.append(stack[base] + 1)
        result = stack[-1]
        del stack[base:]
        stack.append(result)
        returns.append(stack.copy())
        print("返回 ", name, "基址", base, "返回后的栈", stack)

    call("main", 0)
    assert returns == [[10, 3, 4], [10, 3, 5], [10, 5], [15]]


def spill():
    inputs = list(product((-1, 0, 2), repeat=4))
    for a, b, c, d in inputs:
        r0, r1 = a, b
        slot = r0 + r1
        r0, r1 = c, d
        r0 = r0 + r1
        r1 = slot
        assert r1 * r0 == (a + b) * (c + d)
    print(f"两个寄存器  暂存并重新载入 a+b，核对 {len(inputs)} 组输入")


def roots():
    heap = {"closure": ["upvalue"], "upvalue": ["data"], "data": [],
            "A": ["B"], "B": ["A"]}

    def reachable(start):
        seen, pending = set(), list(start)
        while pending:
            obj = pending.pop()
            if obj not in seen:
                seen.add(obj)
                pending.extend(heap[obj])
        return seen

    assert reachable(["closure"]) == {"closure", "upvalue", "data"}
    heap["data"].append("A")
    first = reachable(["closure"])
    second = reachable(["B"])
    assert first == set(heap) and second == {"A", "B"}
    assert not reachable([])
    print(f"新增 data → A  从 closure 保留 {sorted(first)}，改从 B 保留 {sorted(second)}")
    print("漏报唯一的寄存器根 B  保留集合为空，会误收 A 和 B")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("请使用普通 python3 运行，保留断言。")
    arithmetic()
    liveness()
    merge()
    frames()
    spill()
    roots()
