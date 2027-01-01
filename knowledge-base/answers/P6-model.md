# P6 选修参考解

[回到练习](../知识体系补全/P6-model.md)

## M09

输出为 1 的概率是 p(1−e)+(1−p)e。给定 X 后，翻转与否贡献 H(e)。均匀输入使输出熵达到 1，比特/次容量为 1−H(e)。当 e=1/2 时任何输入都没有信息；当 e=1 时翻转即可恢复，但不翻转的多数表决必错。三次发送中的错误若完全相关，不再适用二项公式。

变长码的平均长度是 1.75 位/符号。最后一个符号编码为 111，共 3 位，每位发三次共 9 次信道使用。若所有码字都这样发送，平均 5.25 次/符号，重复并不免费。

## M11

对 `01`，初始 h 为负，q−y 为负，故 c 的梯度为正，d 的为负。梯度符号若反过来，检查是否把预测与标签顺序交换了。单次参数更新只能读同一组旧参数。

```python
from math import exp, isfinite, log1p, log2, tanh


def channel(p, e):
    if any(type(x) not in (float,int) or not 0 <= x <= 1 or not isfinite(x) for x in (p,e)):
        raise ValueError("probability")
    def entropy(x):
        return -sum(t*log2(t) for t in (x,1-x) if t)
    return entropy(p*(1-e)+(1-p)*e)-entropy(e), 3*e*e*(1-e)+e**3


def forward(bit, weights):
    a,b,c,d = weights
    s = 2*int(bit)-1
    h = tanh(a*s+b)
    z = c*h+d
    return s,h,z,1/(1+exp(-z))


def loss_grad(bits, weights):
    if type(bits) is not str or len(bits)<2 or set(bits)-set("01"):
        raise ValueError("bits")
    loss, grad = 0, [0]*4
    for x,y in zip(bits, bits[1:]):
        s,h,z,q = forward(x, weights)
        loss += log1p(exp(z))-int(y)*z
        dz = q-int(y)
        dh = dz*weights[2]*(1-h*h)
        grad = [v+g for v,g in zip(grad, (dh*s,dh,dz*h,dz))]
    n = len(bits)-1
    return loss/n, [g/n for g in grad]


def fit(bits, steps):
    w = [0.4,0.0,-0.3,0.0]
    for _ in range(steps):
        _, grad = loss_grad(bits, w)
        w = [a-0.3*g for a,g in zip(w,grad)]
    return w


def predict(bits, weights):
    return [forward(x, weights)[3] for x in bits]


def generate(prefix, weights, n):
    text = prefix
    for _ in range(n):
        text += "1" if forward(text[-1],weights)[3] >= 0.5 else "0"
    return text
```

固定权重后，每个输出仅依赖当前位置一位，后缀不在计算式内。周期串 00110011 中，最后一位为 0 时下一位既可能是 0 也可能是 1，最近两位却能决定下一位。若连两位前缀都相同而后续不同，扩大到两位仍不足。交替样本中的低损失不能说明分布变化后仍可靠。
