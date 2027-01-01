"""M13 的纸面模型复算。只在内存中计算，不运行机器码、线程或存储设备实验。"""

from collections import Counter
from graphlib import CycleError, TopologicalSorter
from itertools import combinations, product


def counter_interleavings():
    # 每人依次读、加、写。选定 A 的三个位置后，余下的位置就属于 B。
    outcomes = Counter()
    serial = []
    for positions in combinations(range(6), 3):
        order = "".join("A" if i in positions else "B" for i in range(6))
        value = 0
        local = {}
        step = Counter()
        for who in order:
            if step[who] == 0:
                local[who] = value
            elif step[who] == 1:
                local[who] += 1
            else:
                value = local[who]
            step[who] += 1
        outcomes[value] += 1
        if value == 2:
            serial.append(order)
    assert outcomes == {1: 18, 2: 2} and serial == ["AAABBB", "BBBAAA"]
    print(f"计数器　{sum(outcomes.values())} 种交错，结果 1 有 {outcomes[1]} 种，结果 2 仅 {serial}")


def consumers():
    # C1 已收到通知。两人拿锁的顺序、是否已关闭，分别作为输入。
    for closed, first in product((False, True), ("C1", "C2")):
        queue = ["x"]
        actions = {}
        second = "C2" if first == "C1" else "C1"
        for who in (first, second):
            if not queue and not closed:
                actions[who] = "继续等待"
            elif not queue:
                actions[who] = "END"
            else:
                actions[who] = queue.pop()
        assert actions[first] == "x" and not queue
        assert actions[second] == ("END" if closed else "继续等待")
        state = "已关闭" if closed else "未关闭"
        print(f"队列　{state}，{first} 先拿锁，C1={actions['C1']}，C2={actions['C2']}")


def lock_orders():
    # “先拿第一把，再申请第二把”形成顺序约束。两条相反的约束形成环。
    for other in [(2, 1), (1, 2)]:
        graph = TopologicalSorter()
        for held, wanted in [(1, 2), other]:
            graph.add(wanted, held)
        try:
            list(graph.static_order())
            cycle = False
        except CycleError:
            cycle = True
        assert cycle == (other == (2, 1))
        print(f"锁序　A 先 1 后 2，B 先 {other[0]} 后 {other[1]}，有环={cycle}")


def call_frame():
    for local_bytes in (4, 12):
        memory = {}
        esp, ebp = 0x1000, 0x2000
        for word in (7, 5, "RA", ebp):
            esp -= 4
            memory[esp] = word
        ebp = esp
        esp -= local_bytes
        a, b = memory[ebp + 8], memory[ebp + 12]
        assert (a, b, ebp) == (5, 7, 0x0FF0)
        eax = a + b
        memory[ebp - 4] = eax
        eax += 1
        assert memory[0x0FEC] == 12
        print(f"调用帧　局部 {local_bytes} 字节，ESP={esp:#06x}，a 在 {ebp+8:#06x}，b 在 {ebp+12:#06x}")
        esp = ebp
        ebp = memory[esp]
        esp += 4
        destination = memory[esp]
        esp += 4
        assert (ebp, destination, esp) == (0x2000, "RA", 0x0FF8)
        esp += 8
        assert (eax, esp) == (13, 0x1000)
        print(f"返回　EAX={eax}，回到 {destination}，回收参数后 ESP={esp:#06x}")


def file_offsets():
    block_size = 4096
    inode_address = 12288 + 18 * 256
    assert inode_address == 16896 and divmod(inode_address - 12288, block_size) == (1, 512)

    def locate(offset, length):
        # 逐字节定位，只在这里的短区间使用。达到文件长度就结束。
        for index in range(offset, min(offset + length, 6000)):
            block, within = divmod(index, block_size)
            yield (40, 73)[block], within

    address, = locate(5000, 1)
    pieces = Counter(block for block, _ in locate(4090, 20))
    assert address == (73, 904) and pieces == {40: 6, 73: 14}
    assert len(list(locate(5999, 10))) == 1 and not list(locate(6000, 1))
    print(f"文件　inode 18 在 {inode_address}，偏移 5000 对应 {address}，跨块读取 {dict(pieces)} 字节")


def redo():
    # D 是待分配块的内容，I 记录文件长度和块号，B 表示新块是否已分配。
    old = {"D": None, "I": (4096, (40,)), "B": False}
    image = {"D": "new", "I": (8192, (40, 73)), "B": True}

    def recover(disk, committed):
        if committed:
            for key, value in image.items():
                disk[key] = value

    disk = old.copy()
    recover(disk, False)
    assert disk == old
    states = 0
    for flags in product((False, True), repeat=3):
        disk = old.copy()
        for key, written in zip(image, flags):
            if written:
                disk[key] = image[key]
        for _ in range(2):
            recover(disk, True)
            assert disk == image
        states += 1
    assert states == 8
    # 错误方案只记录“长度加一块”，重复执行两遍就会多算。
    wrong = old["I"][0] + 2 * 4096
    assert wrong != image["I"][0]
    print(f"重做日志　未提交保留 {old['I'][0]} 字节，提交后 {states} 种写回组合重放两遍均为 {image['I'][0]} 字节")
    print(f"反例　把“加一块”重复执行两次，长度会变成 {wrong} 字节")


def cache_traces():
    # 用上次访问的序号判定组内最久未用的标签，和讲义中的列表法对照。
    def trace(addresses, line_bytes, sets, ways):
        last_seen = [{} for _ in range(sets)]
        result = ""
        for time, address in enumerate(addresses):
            block, offset = divmod(address, line_bytes)
            tag, index = divmod(block, sets)
            assert (tag * sets + index) * line_bytes + offset == address
            group = last_seen[index]
            if tag in group:
                result += "H"
            else:
                result += "M"
                if len(group) == ways:
                    del group[min(group, key=group.get)]
            group[tag] = time
        return result

    sample = [0, 8, 32, 0, 8, 32]
    two_way = trace(sample, 8, 2, 2)
    direct = trace(sample, 8, 4, 1)
    assert (two_way, direct) == ("MMMHHH", "MMMMHM")
    assert trace([0, 16, 0, 32, 16], 8, 2, 2) == "MMHMM"
    print(f"缓存　M 未命中，H 命中。二路 {two_way}，直接映射 {direct}")
    rows = list(range(0, 64, 4))
    columns = [start + step for start in range(0, 16, 4) for step in range(0, 64, 16)]
    assert sorted(columns) == rows
    for ways, expected in [(2, (4, 16)), (4, (4, 4))]:
        by_row = trace(rows, 16, 1, ways).count("M")
        by_column = trace(columns, 16, 1, ways).count("M")
        assert (by_row, by_column) == expected
        print(f"矩阵　容量 {16*ways} 字节，逐行未命中 {by_row} 次，逐列未命中 {by_column} 次")


if __name__ == "__main__":
    counter_interleavings()
    consumers()
    lock_orders()
    call_frame()
    file_offsets()
    redo()
    cache_traces()
