def coverage(segments):
    seen=set();overlap=0
    for start,length in segments:
        current=set(range(start,start+length))
        overlap+=len(current & seen)
        seen |= current
    return len(seen),overlap
assert coverage([(1000,100),(1100,100),(1050,100)])==(200,100)
assert coverage([(1000,100),(1100,100),(1150,100)])==(250,50)
assert coverage([(0,3000)])==coverage([(0,1000),(1000,1000),(2000,1000)])==(3000,0)
assert 100-80==20
assert (100-85,100-75)==(15,25)
# A fixed clock offset changes cross-clock subtraction, not same-clock intervals.
for offset in [-80,0,80]:assert (241+offset)-(0+offset)==241
print('interval overlap, segmentation invariance and timestamp uncertainty checks passed')
