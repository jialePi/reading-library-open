"""五个固定的纸笔模型。只用本机计算，不连接任何服务。"""
from itertools import combinations, permutations


def clocks():
    # 每行列出本地前一个事件和收到的消息来自哪个事件。
    parents = {"a1": (), "c1": (), "a2": ("a1",), "b1": ("a2",),
               "a3": ("a2",), "b2": ("b1",), "c2": ("c1", "b2")}
    past, scalar, vector = {}, {}, {}
    for event, previous in parents.items():
        past[event] = set(previous)
        for p in previous:
            past[event].update(past[p])
        scalar[event] = 1 + max((scalar[p] for p in previous), default=0)
        stamp = [max((vector[p][i] for p in previous), default=0) for i in range(3)]
        stamp["abc".index(event[0])] += 1
        vector[event] = stamp

    # 沿箭头追到的祖先与逐分量比较应该一致。
    for a, b in permutations(parents, 2):
        earlier = vector[a] != vector[b] and all(x <= y for x, y in zip(vector[a], vector[b]))
        assert earlier == (a in past[b])
        if earlier:
            assert scalar[a] < scalar[b]
    assert "a2" in past["c2"] and "a3" not in past["c2"]
    assert "c2" not in past["a3"] and vector["c2"] == [2, 2, 2]
    assert scalar["c2"] == 5
    print("逻辑时钟　c2 的标量", scalar["c2"], "向量", vector["c2"], "因果前驱", sorted(past["c2"]))


def histories():
    # 每个操作给出名称、调用时刻、返回时刻和写入值或读到的值。
    for start, expected in [(3, []), (1.5, ["R2 → W → R1"])]:
        operations = [("W", 0, 8, 1), ("R1", 1, 2, 1), ("R2", start, 4, 0)]
        legal = []
        for order in permutations(operations):
            # 在候选次序中靠后的操作，不得早于靠前操作的调用就已结束。
            if any(second[2] < first[1] for first, second in combinations(order, 2)):
                continue
            value = 0
            for name, _, _, number in order:
                if name == "W":
                    value = number
                elif number != value:
                    break
            else:
                legal.append(" → ".join(op[0] for op in order))
        assert legal == expected
        print(f"读写历史　R2 从 {start} 开始，合法次序", legal)


def commit_prefix():
    # 五个副本，当前任期 7，日志索引从 1 开始。
    terms = [4, 6, 6, 7]
    committed = 1
    for lengths, expected in [([4, 4, 3, 3, 0], (3, 1)), ([4, 4, 4, 3, 0], (4, 4))]:
        quorum = len(lengths) // 2 + 1
        counts = [sum(n >= i for n in lengths) for i in range(1, len(terms) + 1)]
        majority = 0
        for i, term in enumerate(terms, 1):
            if counts[i - 1] >= quorum:
                majority = i
                if term == 7:
                    committed = max(committed, i)
        assert majority == sorted(lengths, reverse=True)[quorum - 1]
        assert (majority, committed) == expected
        print("复制日志　各位置确认数", counts, "多数匹配到", majority, "提交到", committed)


def partition_load():
    # 热键所在分片还要处理另外 250 次请求，缓存只服务热键。
    other = len(range(4, 1001, 4))
    loads = [other + 9000 * (100 - hit) // 100 for hit in range(101)]
    minimum = next(hit for hit, load in enumerate(loads) if load <= 3000)
    assert loads[0] == 9250 and minimum == 70
    assert loads[69:71] == [3040, 2950]
    print("分片负载　命中率 69%、70% 时每秒请求数", loads[69:71],
          f"最低整百分比 {minimum}%")


def rollout():
    # 新副本先等待，旧副本立即删除。分别试验一直无法就绪和允许就绪。
    for surge, unavailable in [(1, 0), (0, 1)]:
        cap, floor = 3 + surge, 3 - unavailable
        for can_start in (False, True):
            old, ready, waiting = 3, 0, 0
            steps = []
            while (old, ready, waiting) != (0, 3, 0):
                if ready + waiting < 3 and old + ready + waiting < cap:
                    waiting += 1
                    steps.append("新建")
                elif old and old + ready > floor:
                    old -= 1
                    steps.append("删除旧副本")
                elif waiting and can_start:
                    waiting -= 1
                    ready += 1
                    steps.append("就绪")
                else:
                    break
                assert old + ready + waiting <= cap and old + ready >= floor
            if can_start:
                assert (old, ready, waiting) == (0, 3, 0)
                print("允许就绪后，新副本全部可用，动作数", len(steps))
            else:
                assert (old + ready + waiting, old + ready) == (cap, floor)
                print(f"滚动更新　最多 {cap} 个，至少 {floor} 个可用。停在",
                      " → ".join(steps), "总数", old + ready + waiting, "可用", old + ready)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("请使用默认 Python 设置运行，保留结果断言。")
    clocks()
    histories()
    commit_prefix()
    partition_load()
    rollout()
