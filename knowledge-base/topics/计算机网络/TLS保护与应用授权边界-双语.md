# TLS保护与应用授权边界 / TLS protection and application authorization

**先判断**　学校成绩单通过受保护的连接送达学生。谁来决定眼前的用户可以读哪一张成绩单？先写下通道、登录、数据归属分别需要谁来确认。

A protected channel carries the grade report. Which component decides whose report a student may read?

目标：给出一个TLS保护成功但应用仍不安全的例子，并区分认证与授权。前置：客户端服务器、网络攻击者、请求与响应。

English: Give a case where TLS succeeds but the application remains unsafe, and distinguish authentication from authorization. Prerequisites: client/server roles, network attackers and requests.

## 通道保证 / Channel guarantees

在正确实现、正确验证对端身份且密钥未泄露等前提下，TLS建立受保护通道：应用数据内容对通道端点之外保密，篡改可被检测。端点本身能看到明文，长度等流量信息并非全部隐藏。服务器认证与可选客户端认证不自动决定应用资源访问权限。

English: With correct implementation, peer-identity validation and uncompromised keys, TLS protects application data confidentiality outside its endpoints and detects tampering. Endpoints can see plaintext; traffic information such as length is not fully hidden. Server authentication and optional client authentication do not automatically grant access to application resources.

## 独立场景 / Original scenario

Alice 是没有管理员授权的普通学生。她通过正确验证的 HTTPS 登录学校系统，尝试读取 Bob 的成绩。连接加密成功只能保护这次传输；服务器仍必须根据Alice的身份和成绩所属者拒绝读取。即使攻击者无法在途中修改请求，Alice自己也能发送不被授权的请求。

English: Alice, a student without administrator privileges, logs into a school system over correctly validated HTTPS and requests Bob's grades. Encryption protects transport; the server must still deny access based on Alice's identity and record ownership. An inability to tamper in transit does not stop Alice from submitting unauthorized requests herself.

若TLS在反向代理终止，代理是解密端点；代理到后端是另一段连接，需要独立保护与可信身份传递。不能用浏览器上的HTTPS状态推断数据库、日志或后端连接都已加密。

English: A reverse proxy terminating TLS is a decryption endpoint. Its backend connection needs separate protection and trusted identity propagation. Browser HTTPS status does not establish encryption of databases, logs or backend links.

## 可执行策略模型 / Executable policy model

模型输入四项布尔值：通道通过既定安全检查、应用会话已认证、请求者是资源所有者、请求者具有管理员授权。策略是前两项都为真且后两项至少一项为真时允许。本模型不建立TLS、不验证证书、不认证真实用户；布尔值必须由相应可信组件提供，不能直接信任客户端自报。

English: Inputs are four booleans: channel checks passed, application session authenticated, requester owns the resource, requester has administrator authorization. Allow only if the first two hold and at least one of the latter two holds. This does not implement TLS, certificates or real authentication. Trusted components must supply the inputs, not client assertions.

下表只用虚构记录。设学校策略允许本人或有相应权限的管理员读取成绩单，且通道和会话两项检查必须都通过。用 `1` 表示真，`0` 表示假，先遮住最后一列。

|通道合格|已登录|本人|管理员|教学策略的决定|
|---|---|---|---|---|
|1|1|1|0|允许本人查看|
|1|1|0|0|拒绝，即使通道已受保护|
|1|1|0|1|允许有授权的管理员查看|
|1|0|1|1|拒绝，缺少可信会话|
|0|1|1|1|拒绝，通道不符合策略|

最后两行是故意构造的输入组合，用来检验**必要条件**。在真实应用中，未认证时也不能把身份相关的字段视为可信。

The last two rows test required conditions with synthetic inputs. Neither row describes how a real application derives identity.

```python
def allow_read(channel_ok, authenticated, owner, admin):
    if any(type(x) is not bool for x in (channel_ok, authenticated, owner, admin)):
        raise TypeError('booleans required')
    return channel_ok and authenticated and (owner or admin)

assert allow_read(True, True, True, False)
assert not allow_read(True, True, False, False)
assert not allow_read(True, False, True, True)
assert not allow_read(False, True, True, True)
assert allow_read(True, True, False, True)
```

预期断言通过，无输出。它演示授权是独立判断，而非TLS测试；不能把结果作为真实部署安全证据。

English: Assertions pass silently. This illustrates a separate authorization decision, not a TLS test or evidence that a deployment is secure.

## 限制与误区 / Limits and pitfalls

加密不保证端点无恶意软件、输入无注入漏洞或服务不宕机。证书验证失败时继续发送秘密会破坏身份信任前提，不能把“握手能连上”当作充分依据。本节不覆盖证书部署细节、0-RTT重放、密钥轮换或密码套件选择，不给生产配置建议。

English: Encryption does not establish malware-free endpoints, injection-safe input handling or availability. Sending secrets despite certificate validation failure breaks the peer-trust premise; merely connecting is insufficient. Certificate deployment, 0-RTT replay, key rotation and cipher selection are excluded; this is not production configuration guidance.

## 练习与答案 / Exercises and answers

1. TLS成功但owner和admin都false，能读取吗？ / TLS succeeds but neither owner nor admin holds: allow?
2. 代理记录明文密码是否违反“端点能解密”的模型？ / Does a proxy logging plaintext passwords contradict endpoint decryption?
3. 客户端发admin=true可直接代入吗？ / Can client-supplied admin=true be used directly?

**通过标准**　能指出每一行的决定依据，解释哪些信息必须由服务端独立判断。/ Identify the deciding condition in each row.

<details>
<summary>核对通道、会话与授权 / Check each decision</summary>

1. 不能，通道安全不授予资源权限。 / No; channel security grants no resource permission.
2. 没有矛盾，但形成敏感日志风险；TLS不能解决。 / No, but it creates a sensitive-log risk TLS does not solve.
3. 不能，这是未受信任声明，需要服务器的权限判断。 / No; server-side authorization must establish it.

</details>

<details>
<summary>编写依据与参考范围</summary>

书单145未下载，本节独立编写，非Kurose摘要，无原书正文覆盖。已读[RFC8446第1节](https://www.rfc-editor.org/rfc/rfc8446#section-1)，仅依据其通道认证、机密性、完整性及应用协议边界说明。以下场景和策略模型自设计。

Book 145 is unavailable; this is independent exposition without Kurose body coverage. RFC8446 section 1 was read for channel properties and the application boundary. Scenarios and policy model are original.

</details>

<!-- reading-path -->

---

[M15 · 第 10/12 讲](../../知识体系补全/30模块核心路线.md#m15)　·　[上一讲 · HTTP 语义缓存与连接复用](HTTP语义缓存与连接复用.md)　·　[下一讲 · 从名称到响应的分层诊断](从名称到响应的分层诊断.md)

<!-- /reading-path -->
