"""Independent finite-difference checks for the teaching examples."""
from math import isclose
for h in (1e-4, 1e-5, 1e-6):
    for x,w in ((2.,3.),(0.,3.),(-2.,.7)):
        loss=lambda t:(t+t*x)**2
        numeric=(loss(w+h)-loss(w-h))/(2*h)
        assert isclose(numeric,2*w*(1+x)**2,rel_tol=1e-7,abs_tol=1e-7)
    loss=lambda w,b:(w*2+b-5)**2
    assert isclose((loss(3+h,1)-loss(3-h,1))/(2*h),8,rel_tol=1e-7)
    assert isclose((loss(3,1+h)-loss(3,1-h))/(2*h),4,rel_tol=1e-7)
print("Shared-path and regression gradient examples passed at three step sizes")
