from math import isclose
prior=[.6,.4];T=[[.2,.8],[0,1]]
pred=[sum(prior[s]*T[s][j] for s in range(2)) for j in range(2)]
def posterior(likelihood):
 weights=[sum(prior[s]*T[s][j]*likelihood[j] for s in range(2)) for j in range(2)]
 return [x/sum(weights) for x in weights]
assert all(isclose(x,y) for x,y in zip(pred,[.12,.88]))
assert isclose(posterior([.1,.9])[1],66/67)
assert isclose(posterior([.9,.1])[0],27/49)
assert isclose(posterior([.4,.6])[1],11/12)
assert all(isclose(x,y) for x,y in zip(posterior([.5,.5]),pred))
for accuracy,cost,want in [(.9,1,7),(.9,9,-1),(.6,1,1)]:
 assert isclose(-cost+accuracy*10-(1-accuracy)*10,want)
print('joint probability enumeration, filtering and information-action values passed')
