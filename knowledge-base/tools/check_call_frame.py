sp=0x1000;bp=0x2000;mem={}
def push(v):
 global sp
 sp-=4;mem[sp]=v
push(7);push(5);push('RA');push(bp);bp=sp;sp-=4
assert (bp,sp)==(0xff0,0xfec)
assert mem[bp+8]==5 and mem[bp+12]==7
ax=mem[bp+8]+mem[bp+12];mem[bp-4]=ax;ax+=1
assert mem[sp]==12 and ax==13
sp=bp;bp=mem[sp];sp+=4
ra=mem[sp];sp+=4
assert ra=='RA' and sp==0xff8 and bp==0x2000
sp+=8;assert sp==0x1000
print('32-bit teaching frame offsets, return value/address and stack balance passed')
