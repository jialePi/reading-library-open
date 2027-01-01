# IPv4最长前缀匹配 / IPv4 longest-prefix matching

**先预测**　四条记录都能匹配同一个目的地址。把表倒过来，下一跳会改变吗？如果只改目的地址的最后一位，哪些前缀仍能匹配？

If four entries match, does reversing the table change the selected next hop?

目标：从给定转发表选下一跳，解释默认路由为何被更具体路由覆盖。前置：二进制、IPv4地址、掩码。

English: Select a next hop from a supplied forwarding table and explain why a specific route overrides a default. Prerequisites: binary, IPv4 and masks.

## 原理 / Principle

先保留目的地址落在其前缀内的条目，再选前缀位数最多者。位数描述匹配精度，不描述跳数或速度。/0不限制任何目的位；/32匹配单个地址。本模型假定表已经选定可用路由，不处理同前缀多下一跳的竞争。

English: Retain entries whose prefixes contain the destination, then choose the greatest prefix length. Length describes specificity, not hop count or speed. /0 constrains no destination bits; /32 identifies one address. The model assumes usable routes are already selected and excludes competing next hops for one prefix.

## 独立例子 / Original example

左侧是给定的四条转发表记录。每列放一个目的地址，从上到下保留所有匹配项，再选择长度最大的那个。

|前缀 → 下一跳|`10.2.3.9`|`10.2.4.9`|`10.9.1.1`|`192.0.2.1`|
|---|---|---|---|---|
|`0.0.0.0/0` → D|匹配|匹配|匹配|匹配|
|`10.0.0.0/8` → A|匹配|匹配|匹配|—|
|`10.2.0.0/16` → B|匹配|匹配|—|—|
|`10.2.3.0/24` → C|匹配|—|—|—|
|**所选下一跳**|C|B|A|D|

如果删掉默认项 D，`192.0.2.1` 那列就不再有匹配项。遇到这种情况，本模型返回 `None`。

**前缀还可以截在字节中间。** 假设再加 `10.2.3.128/25` → E。除了前 24 位相同，末字节的最高位也必须为 1。`127` 写成二进制是 `01111111`，`128` 是 `10000000`。因此 `10.2.3.127` 仍走 C，`10.2.3.128` 改走 E。这里讨论前缀包含关系，无须把这些地址分配给真实设备。

English: With /0→D, 10/8→A, 10.2/16→B and 10.2.3/24→C, destination 10.2.3.9 selects C, 10.2.4.9 selects B, 10.9.1.1 selects A and 192.0.2.1 selects D. If no entry matches and no default exists, do not arbitrarily choose the first entry.

The extra `/25` constrains one more bit. An address ending in 127 uses C, while an address ending in 128 uses E. The original four routes remain unchanged.

```python
from ipaddress import IPv4Address, IPv4Network

def next_hop(destination, routes):
    address = IPv4Address(destination)
    seen = set()
    best_length, best_hop = -1, None
    for prefix, hop in routes:
        if hop is None:
            raise ValueError('None is reserved for no match')
        network = IPv4Network(prefix, strict=True)
        if network in seen:
            raise ValueError('duplicate prefix not supported')
        seen.add(network)
        if address in network and network.prefixlen > best_length:
            best_length, best_hop = network.prefixlen, hop
    return best_hop

routes = [('0.0.0.0/0','D'), ('10.0.0.0/8','A'),
          ('10.2.0.0/16','B'), ('10.2.3.0/24','C')]
assert next_hop('10.2.3.9', routes) == 'C'
assert next_hop('10.2.4.9', routes) == 'B'
assert next_hop('10.9.1.1', routes) == 'A'
assert next_hop('192.0.2.1', routes) == 'D'
assert next_hop('192.0.2.1', routes[1:]) is None
assert next_hop('10.2.3.9', list(reversed(routes))) == 'C'
extra = routes + [('10.2.3.128/25', 'E')]
assert next_hop('10.2.3.127', extra) == 'C'
assert next_hop('10.2.3.128', extra) == 'E'
```

输入IPv4地址及规范网络前缀和非None下一跳标签；输出标签或None表示无匹配。错误地址、前缀含主机位、重复前缀被拒绝；代码不修改表。预期断言通过无输出。扫描 N 条路由，假设集合查询与插入平均耗时为常数，则平均时间 O(N)，重复检查空间 O(N)；不是硬件路由查找实现。

English: Input an IPv4 destination and canonical prefixes with non-None next-hop labels. Return a label or None for no match. Invalid addresses, host bits in prefixes and duplicate prefixes are rejected. Input is unchanged and assertions pass silently. Assuming constant average cost per set operation, scanning takes O(N) time on average and duplicate detection O(N) space, not hardware lookup performance.

## 限制与误区 / Limits and pitfalls

10.2.3.0/24覆盖末字节0至255；这里的前缀包含判断不等于主机可用地址分配判断。默认路由存在不保证远端可达；选中下一跳也不保证ARP、链路或远端服务成功。不涵盖策略路由、多路径、动态协议选路或特殊目的地址处理。

English: The /24 contains last-octet values 0–255; prefix membership is not host-address assignment eligibility. A default does not guarantee reachability, and choosing a next hop does not guarantee ARP, link or service success. Policy routing, multipath, dynamic route selection and special-destination handling are excluded.

## 练习与答案 / Exercises and answers

以下各题都从原来的四条路由独立出发，不保留临时加入的 E。 / Start each question from the original four routes.

1. 加 10.2.3.9/32 → H 后，10.2.3.9与10.2.3.10各走哪里？ / Add host route to H: where do .9 and .10 go?
2. C较慢时是否自动改走A？ / Does a slower C automatically make A win?
3. 删除/24后10.2.3.9走默认吗？ / Delete /24: does .9 use default?

**通过标准**　每题先列出所有匹配的前缀长度，再选下一跳。能说明缺少匹配项时应该返回什么。/ List all matching lengths before selecting a next hop.

<details>
<summary>核对主机路由与回退选择 / Check host routes and fallback</summary>

1. `.9` 匹配 0、8、16、24、32 位，最长 32 位选 H。`.10` 只匹配 0、8、16、24 位，最长 24 位选 C。 / Both match lengths 0, 8, 16 and 24. Only .9 also matches 32, so .9 uses H and .10 uses C.
2. 不会，本模型按前缀，不测速。 / No; the model matches prefixes, not measured speed.
3. 仍匹配 0、8、16 位，最长 16 位选 B。 / Lengths 0, 8 and 16 still match, so /16 selects B.

</details>

<details>
<summary>编写依据与参考范围</summary>

书单145未下载，本节是独立主题笔记，非原书摘要。已核对[RFC1812 5.2.4.3](https://datatracker.ietf.org/doc/html/rfc1812#section-5.2.4.3)的Basic Match与Longest Match规则；RFC Editor访问超时后使用此官方镜像，不再重试原路径。以下例子与实现自设计。

Book 145 is unavailable; this is independent exposition. RFC1812 section 5.2.4.3 was checked for basic and longest matching using the official IETF mirror after the RFC Editor timed out. Examples and implementation are original.

</details>

<!-- reading-path -->

---

[M15 · 第 3/12 讲](../../知识体系补全/30模块核心路线.md#m15)　·　[上一讲 · DNS 缓存与 TTL 边界（双语）](DNS缓存与TTL边界-双语.md)　·　[下一讲 · 地址解析学习交换与无线竞争](地址解析学习交换与无线竞争.md)

<!-- /reading-path -->
