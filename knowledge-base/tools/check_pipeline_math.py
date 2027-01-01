from math import isclose
# EX start must be later than the producer's ready-at-end cycle.
load_ready=4;consumer_ex=max(4,load_ready+1)
third_ex=max(consumer_ex+1,consumer_ex+1)
assert consumer_ex==5 and third_ex+2==8
alu_ready=3;assert max(4,alu_ready+1)==4
state=1;pred=[];errors=0
for actual in [1,1,0,1,0,0]:
 prediction=int(state>=2);pred.append(prediction);errors+=prediction!=actual
 state=min(3,state+1) if actual else max(0,state-1)
assert pred==[0,1,1,1,1,1] and errors==4 and state==1
cpi=1+.2*.05*3+.1
assert isclose(cpi,1.13) and isclose(1e6*cpi/2e9,.000565)
assert isclose(1/(.4+.6/3),5/3)
print('pipeline availability, predictor trace, CPI and Amdahl checks passed')
