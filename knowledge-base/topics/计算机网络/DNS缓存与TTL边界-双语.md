# DNS缓存与TTL边界 / DNS caching and TTL boundaries

**先预测**　解析器还可以用旧地址 30 秒。现在有人用它回答了一次查询，下一位用户是否又能用满 60 秒？先写下你认为不变的那个时刻。

Does a cache hit renew a DNS entry for another 60 seconds?

目标：追踪一次查询由谁继续查找，判断缓存是否仍可用。前置：客户端服务器、域名、时间差。

English: Trace who continues a lookup and decide whether cached data remains usable. Prerequisites: client/server roles, domain names and elapsed time.

## 查询责任 / Lookup responsibility

递归服务替请求者完成查找，返回答案或错误；非递归响应可能直接回答，也可能提供转介。客户端向解析器请求递归，并不意味着解析器向每个上游也请求递归；它可以自行追随转介。能从缓存回答时无需为同一答案重新完成整条查询链。

想象客户端请解析器代查一个名称。解析器先从上游收到“请向另一个服务器继续查”的转介，随后收到 IPv4 地址记录（A 记录）。第一次回复只解决了**向谁问**，第二次才解决**地址是什么**。客户端在这个过程中只需要等待解析器给出最终结果。

English: Recursive service completes resolution for the requester and returns an answer or error. A nonrecursive response can answer locally or refer elsewhere. A client's recursive request does not require recursive requests at every upstream hop: the resolver can follow referrals itself. A cache hit can avoid repeating the full lookup chain.

## 独立时间线 / Original timeline

TTL（time to live）是收到记录时允许缓存的时长，以秒计。解析器在 `t=100` 收到 A 记录，TTL 为 60。先固定到期时刻 `100 + 60 = 160`，随后每次查询都从这个时刻倒算。

|时刻|事件|可返回的旧记录剩余时长|
|---:|---|---|
|100|收到地址并缓存|60 秒|
|120|权威端改值，缓存未获即时通知|40 秒|
|130|客户端来问，命中|30 秒|
|159|再次命中|1 秒|
|160|到达有效区间右端|已过期，需要重新查询|

**看一次转交。** 假设第二个解析器在 `t=130` 接到缓存给出的旧记录，转交延迟忽略不计。它应收到剩余的 30 秒，自己的到期时刻仍是 `130 + 30 = 160`。若回传最初的 60 秒，就会把期限错延到 190。

English: A model resolver receives an A record at t=100 with TTL 60, expiring at 160. At 130 it has 30 seconds left; at 159, one; at 160 it expires for new cache lookups in this model. An authoritative change at 120 does not instantly notify the cache, so the old value can still be reused at 130. A hit does not move expiry to 190.

```python
def cache_lookup(entry, now):
    # entry = (value, received_time, ttl); integer seconds, monotonic now.
    value, received, ttl = entry
    assert all(type(x) is int for x in (received, ttl, now))
    assert ttl >= 0 and now >= received
    remaining = received + ttl - now
    return None if remaining <= 0 else (value, remaining)

entry = ('old-address', 100, 60)
assert cache_lookup(entry, 130) == ('old-address', 30)
value, left = cache_lookup(entry, 130)
forwarded = (value, 130, left)
assert cache_lookup(forwarded, 159) == ('old-address', 1)
assert cache_lookup(forwarded, 160) is None
assert cache_lookup(entry, 159) == ('old-address', 1)
assert cache_lookup(entry, 160) is None
assert cache_lookup(('address', 100, 0), 100) is None
assert entry == ('old-address', 100, 60)
```

输入为已接受的正回答缓存条目及不倒退的整数时刻；输出值与剩余秒数，或None表示未命中。TTL零允许当前事务使用数据，但此模型不存为以后查询的命中项。代码只验证期限，不解析网络包，不发查询，不处理恶意响应。

English: Input is an accepted positive-answer cache entry and nondecreasing integer time. Output is value plus remaining seconds, or None for a miss. Zero TTL may serve the current transaction but yields no later cache hit here. Code models expiry only, with no packet parsing, queries or hostile-response handling.

## 限制与误区 / Limits and pitfalls

过期不等于域名不存在；需要重新查找，结果可能相同、变化或失败。递归/迭代描述查询责任，不是有无缓存的同义词。模型只看一个正回答条目；排除CNAME链、负缓存、DNSSEC、预取和serve-stale扩展，不宣称所有实际解析器过期后行为都相同。不同类型记录不应混用：A命中不能直接当作AAAA答案。

English: Expiry does not mean the name is nonexistent: another lookup may return unchanged data, changed data or failure. Query mode describes responsibility, not whether caching exists. This single positive-entry model excludes CNAME chains, negative caching, DNSSEC, prefetch and serve-stale extensions; it does not claim identical expiry behavior across real resolvers. An A record cannot directly answer an AAAA query.

## 练习与答案 / Exercises and answers

1. t=150命中后，t=165能继续用同一缓存条目吗？ / After a hit at 150, can the same entry serve at 165?
2. TTL改短能立即缩短所有已缓存副本的旧期限吗？ / Does reducing authoritative TTL immediately shorten every existing copy?
3. 转介与最终地址答案是否相同？ / Is a referral a final address answer?

**通过标准**　按收到时刻与剩余 TTL 分别计算两级缓存的到期时刻，分开解释记录过期和名称不存在。/ Compute both expiry times and explain what a miss tells you.

<details>
<summary>核对转介与到期时刻 / Check referrals and expiry</summary>

1. 本模型不能；命中不刷新TTL。 / Not in this model; hits do not reset TTL.
2. 不能仅凭权威端修改作此保证；副本仍按先前收到的期限工作。 / That cannot be guaranteed; copies retain their received lifetime.
3. 不同；转介提供进一步查询方向，不等于已经得到所请求的地址。 / No; it directs further lookup rather than supplying the requested address.

</details>

<details>
<summary>编写依据与参考范围</summary>

书单145未下载；本节独立编写，不是Kurose摘要或原书正文覆盖。已读[RFC1034 4.3.1](https://www.rfc-editor.org/rfc/rfc1034#section-4.3.1)的递归与非递归响应区别，以及[RFC1035 3.2.1](https://www.rfc-editor.org/rfc/rfc1035#section-3.2.1)的TTL缓存期限说明。文中模型和练习自设计，不是完整解析器实现。

Book 145 is unavailable; this is independent exposition, not Kurose body coverage. RFC1034 section 4.3.1 and RFC1035 section 3.2.1 were read for query modes and TTL lifetime. The model and exercises are original, not a complete resolver.

</details>

<!-- reading-path -->

---

[M15 · 第 2/12 讲](../../知识体系补全/30模块核心路线.md#m15)　·　[上一讲 · 发送传播时延与存储转发（双语）](发送传播时延与存储转发-双语.md)　·　[下一讲 · IPv4 最长前缀匹配（双语）](IPv4最长前缀匹配-双语.md)

<!-- /reading-path -->
