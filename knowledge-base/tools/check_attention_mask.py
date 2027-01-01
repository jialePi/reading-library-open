from math import exp,log,isclose

def softmax(xs):
 m=max(xs);es=[exp(x-m) for x in xs];return [x/sum(es) for x in es]
def out(scores,values):return sum(a*v for a,v in zip(softmax(scores),values))
assert isclose(out([0,log(3)],[2,8]),6.5)
assert isclose(out([0,2*log(3)],[2,8]),7.4)
for future in [8,80,-100]:assert out([0,float('-inf')],[2,future])==2
assert isclose(out([0,log(3)],[2,80]),60.5)
assert isclose(softmax([0,log(3)])[0]*2,.5)
assert out([0,0],[2,8])==5
assert all(isclose(a,b) for a,b in zip(softmax([0,log(3)]),softmax([100,100+log(3)])))
assert 2*3*8*4+8*8==256
print('Attention weights, causal perturbation and wrong-mask counterexamples passed')
