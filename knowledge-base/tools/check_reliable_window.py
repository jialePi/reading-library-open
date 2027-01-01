from math import isclose
expected=0;delivered=[];acks=[]
for seq in [0,2,3,1,2,3,3]:
    if seq==expected:
        delivered.append(seq);expected+=1
    acks.append(expected-1)
assert delivered==[0,1,2,3]
assert acks==[0,0,0,1,2,3,3]
outstanding={1,2,3}
for ack in [0,0,3]:
    outstanding={s for s in outstanding if s>ack}
assert not outstanding
assert list(range(1,1+4))==[1,2,3,4]
# Old 0 can be mistaken for new 0 after receiver advances by 3 modulo 4.
window={(3+i)%4 for i in range(3)}
assert window=={3,0,1} and 0 in window
for modulus in [4,8,16]:
    for w in range(1,modulus):
        old=set(range(w));new={(w+i)%modulus for i in range(w)}
        assert bool(old & new)==(2*w>modulus)
tx=1000/100000;cycle=tx+2*.05
assert isclose(tx/cycle,1/11)
assert isclose(min(1,11*tx/cycle),1)
srtt=200.;var=100.
assert srtt+4*var==600
var=.75*var+.25*abs(srtt-260)
srtt=.875*srtt+.125*260
assert var==90 and srtt==207.5
raw=srtt+max(1,4*var)
assert raw==567.5 and max(1000,raw)*2==2000
print('loss/duplicate trace, window overlap, utilization and RTO checks passed')
