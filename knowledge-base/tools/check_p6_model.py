import json
import math
from pathlib import Path
from tempfile import TemporaryDirectory

from project_checks import need, fails, run


def check(w):
    channel = w["channel"]
    for invalid in (-0.01, 1.1, True, float("nan")):
        fails(channel, invalid, 0.1)
        fails(channel, 0.4, invalid)
    for i in range(11):
        for j in range(11):
            p, e = i/10, j/10
            table = [[(1-p)*(1-e), (1-p)*e], [p*e,p*(1-e)]]
            expected = sum(x*math.log2(x/(sum(row)*sum(r[k] for r in table)))
                           for row in table for k,x in enumerate(row) if x)
            info, err = channel(p,e)
            need(abs(info-expected)<1e-10 and abs(err-(3*e**2-2*e**3))<1e-10, f"联合表 {p,e}")
    loss, fit, predict = w["loss_grad"], w["fit"], w["predict"]
    start = [0.4,0.,-0.3,0.]
    for invalid in ("","0","0x"):
        fails(loss, invalid, start)
    seq = "01"*6
    for text in ("01","100110",seq):
        for weights in (start,[0.6,-0.1,0.75,0.14]):
            value, grad = loss(text, weights)
            a,b,c,d = weights
            probs = [1/(1+math.exp(-(c*math.tanh(a*(2*int(x)-1)+b)+d))) for x in text]
            need(len(grad)==4 and math.dist(probs,predict(text,weights)) < 1e-9, "前向传播")
            expected = -sum(math.log(p if y=="1" else 1-p) for p,y in zip(probs,text[1:]))/(len(text)-1)
            need(abs(expected-value)<1e-9, "损失与标签位置")
            for i in range(4):
                def shifted(h):
                    ws = weights.copy()
                    ws[i] += h
                    return loss(text,ws)[0]
                need(abs((shifted(1e-5)-shifted(-1e-5))/2e-5-grad[i])<1e-7, f"偏导 {i}")
    expected = start
    for n in range(61):
        if n in (0,1,10,60):
            need(math.dist(fit(seq,n),expected)<1e-8, f"第 {n} 步")
        _, g = loss(seq, expected)
        expected = [a-0.3*b for a,b in zip(expected,g)]
    with TemporaryDirectory() as folder:
        path = Path(folder)/"weights.json"
        path.write_text(json.dumps(fit(seq,60)))
        weights = json.loads(path.read_text())
        need(predict("0011",weights)[:2] == predict("0000",weights)[:2], "改动后缀影响了前缀")
        need(w["generate"]("0",weights,7)=="01010101" and w["generate"]("11",weights,0)=="11", "逐位生成")
    return "121 组信道、24 项偏导、训练与保存加载、前缀隔离"


def demo(w):
    weights = w["fit"]("01"*6,60)
    for t in ("01"*6,"10"*4,"00001111"):
        print(t, "loss", w["loss_grad"](t,weights)[0])
    print(w["generate"]("0",weights,7))


if __name__ == "__main__":
    run("P6-model",check,demo,[
        ("3*e*e*(1-e)", "2*e*e*(1-e)"), ("1-h*h","1+h*h"),
        ("for x in bits]", "for x in bits[::-1]]"),
    ])
