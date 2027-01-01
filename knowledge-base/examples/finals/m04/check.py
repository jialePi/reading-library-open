"""Solo prompts and a deterministic model for the museum display exercise."""
import argparse
from time import monotonic

CHANGE = """第二段。读取量变为原来的 8 倍。撤回提交满 3000 毫秒时，旧内容必须从屏幕消失。
可把热门内容复制到 r 个缓存节点，请求在这些副本间均分。其他读照旧均分。
新方案从发起读主库时起计时，满 2000 毫秒停止发送，命中率估为 92%。
每次读从客户端发起至显示不得超过 400 毫秒，屏幕每次显示至多 500 毫秒。
命中不延长有效期。超时结果丢弃，屏幕断网也到期清空。用本地经过时长计时。
先按原策略命中率 95% 重算，再比较新策略。说出最低副本数、最低命中率和撤回时限的依据。
按整数毫秒重放。第 0 毫秒发起读取，第 40 毫秒取到旧值，第 100 毫秒撤回提交，
第 350 毫秒旧值才到缓存。若改成收到旧值时起算，最晚发送和清屏时刻会怎样变化？"""

FAILURE = """第三段。承载热门内容的一台缓存节点下线，其他节点均分普通流量。
热门内容只在剩余副本间均分。命中率降为 80%。
请重算原本至少应部署多少副本。你会部署多少副本？
先保护写入。假设入口等比例限流不改变命中率，与只限制回源相比，各要拒绝多少次读？
随后假设所有缓存离线。说清能保留多少服务、怎样恢复、哪项观察会推翻方案。"""

TRANSFER = """追加追问。回到六节点健康状态。客户端显示时长上限变为 800 毫秒。
写入翻倍，调整有效期后命中率估为 90%。
请重算安全有效期、主库缺口和两种限流各自至少要拒绝的读请求，说明如何实测。"""


def practice():
    start = monotonic()
    print("自行启动本地录音。程序只显示题卡和用时，不录音。先按题面讲第一段。")
    for prompt in (CHANGE, FAILURE, TRANSFER, "请停止录音，保存预测后再核对。"):
        input("讲完这一段后按回车。")
        print(f"\n已用 {int(monotonic() - start)} 秒。{prompt}")


def busiest(reads, nodes, replicas):
    """Dispatch individual hot and ordinary reads over a one-second window."""
    counts = [0] * nodes
    hot = reads * 3 // 10
    for i in range(hot):
        counts[i % replicas] += 1
    for i in range(reads - hot):
        counts[i % nodes] += 1
    return max(counts)


def source(reads, hit_percent, writes):
    """Write capacity is reserved. These scenarios all give integer rates."""
    read_budget = 1300 - writes * 5
    miss_percent = 100 - hit_percent
    misses = reads * miss_percent // 100
    demand = misses + writes * 5
    refused_at_origin = max(0, misses - read_budget)
    refused_at_entry = max(0, reads - read_budget * 100 // miss_percent)
    return demand, refused_at_entry, refused_at_origin


def last_hide(start, ttl, network, display):
    """Integer milliseconds. The send gate rejects an age equal to the TTL."""
    return start + ttl - 1 + network + display


def require(value, expected):
    if value != expected:
        raise RuntimeError(f"expected {expected}, saw {value}")


def check():
    print("最忙节点每秒读取量")
    require(busiest(1500, 6, 1), 625)
    print("初始 625")
    for r, normal, failure in [(1, 5000, None), (2, 3200, 5280),
                               (3, 2600, 3480), (4, 2300, 2880),
                               (5, 2120, 2580), (6, 2000, 2400)]:
        require(busiest(12000, 6, r), normal)
        if r > 1:
            require(busiest(12000, 5, r - 1), failure)
        print(f"副本 {r}：健康 {normal}，丢一个热门副本 {failure or '无副本'}")
    print("主库每秒操作需求、等比例限流每秒拒读、仅限制回源每秒拒读")
    for label, args, expected in [
        ("初始", (1500, 95, 20), (175, 0, 0)),
        ("旧策略扩量", (12000, 95, 20), (700, 0, 0)),
        ("新策略健康", (12000, 92, 20), (1060, 0, 0)),
        ("单点故障", (12000, 80, 20), (2500, 6000, 1200)),
        ("缓存全失效", (12000, 0, 20), (12100, 10800, 10800)),
        ("追加追问", (12000, 90, 40), (1400, 1000, 100)),
    ]:
        observed = source(*args)
        require(observed, expected)
        print(label, *observed)
    print("第 100 毫秒撤回。第 3100 毫秒起，旧内容必须已消失。")
    for label, args, expected in [
        ("从发起读开始", (0, 2000, 400, 500), 2899),
        ("从收到结果开始", (350, 2000, 400, 500), 3249),
        ("追加追问，调整后", (0, 1800, 400, 800), 2999),
    ]:
        hidden = last_hide(*args)
        require(hidden, expected)
        print(f"{label}，最晚清屏时间 {hidden} 毫秒，{'合规' if hidden <= 3100 else '超时'}")
    print("仅核对题设模型，没有执行服务压测。")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--practice", action="store_true")
    if parser.parse_args().practice:
        practice()
    else:
        check()
