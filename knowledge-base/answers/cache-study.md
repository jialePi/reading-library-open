# 研究实作参考记录

[返回独立任务](../知识体系补全/复现实验.md)

## R1

严格小于是容易被推翻的部分。如果某个场景中两个方案各有两次超时，两个 p95 都会落在超时值上。不能由 HTTP 文档里的允许条件推出某次部署的真实延迟。

## R2

第 5、6 秒不能回源时，TTL 4 在 0、4、8、12、16 秒各回源一次，另外 15 次命中。平均值为 (5×30+15×2)/20=9 毫秒，第 19 个值为 30。第 1 秒的写到第 4 秒的读才可见，早先返回过旧版本，但没有超出本题的 5 秒时限。

|故障起点 / 秒|TTL / 秒|命中|超时|超期旧读|p95 / 毫秒|平均 / 毫秒|
|---:|---:|---:|---:|---:|---:|---:|
|5|0|0|2|0|1000|127|
|5|4|15|0|0|30|9|
|5|8|17|0|2|30|6.2|
|8|0|0|2|0|1000|127|
|8|4|13|2|0|1000|108.8|
|8|8|15|2|2|1000|106|

复核使用同一台 Linux 机器的 Python 3.12.14 和 3.13.5。两份原始输出一致，六组共 120 次读取与另一算法逐项相同。按 LF 换行的 TSV 表 SHA-256 为 `9349b49044a4ea7a22424c415050b71ccb7140fcf24deffa786cd0f2529146a8`。这是跨解释器和实现的复算，尚无独立机器上的测量。

## R3

第二个场景让故障恰好撞上过期。第 8 秒未命中，第 9 秒重试也失败，直到第 10 秒才更新。平均值降低但 p95 未下降。TTL 8 在第 6、7 秒都遗漏了满 5 秒的更新。把“更低平均值”当成“达标”会选错。

> In a deterministic replay of 20 reads per condition, a four-second cache reduced the modeled 95th-percentile cost from 1,000 to 30 ms when the origin outage started at second five. Shifting the same outage to second eight eliminated that reduction. Neither four-second run served a version past the withdrawal deadline. The replay used fixed costs and did not measure production latency.

下一次可只改变回源耗时，记录版本取样与缓存入库的时间差。先说明是在新鲜期起点还是在主库提交点计时，再讨论能否沿用原证明。
