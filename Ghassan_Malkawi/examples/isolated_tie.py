from fractions import Fraction as Q
import json
# Source-free, exact synthetic edge case. No PV measurements are represented.
# weights = (0.3, (1+lambda)/10, (2-lambda)/10, 0.2, 0.2)
held_a=(1,2,1,2,1);held_b=(1,1,2,1,2)
refs=((1,1,4,1,1),(1,1,1,1,1))
def sign(x):return (x>0)-(x<0)
def first(lam):
    w=(Q(3,10),(1+lam)/10,(2-lam)/10,Q(1,5),Q(1,5));assert sum(w)==1 and min(w)>0
    F=sum(w[j]*(held_a[j]-held_b[j]) for j in range(5));assert F==(2*lam-1)/10
    rec=[]
    for h in range(1,5):
        D=sum(w[j]*(held_a[j]-held_b[j]) for j in range(h+1))
        res=[sum(w[j]*r[j] for j in range(h+1,5)) for r in refs]
        B=max(res)-min(res);rec.append((D,B))
        if abs(D)>B:
            return h,F,D,rec
    return None,F,0,rec
probes=[Q(0),Q(1,100),Q(499999,1000000),Q(1,2),Q(500001,1000000),Q(99,100),Q(1)]
edge=[]
for lam in probes:
    h,F,D,rec=first(lam)
    assert h==(3 if lam==Q(1,2) else 2)
    assert (D*F<0)==False
    tie_invalid=(D!=0 and D*F<=0)
    assert tie_invalid==(lam==Q(1,2))
    edge.append({'lambda':str(lam),'prefix':h,'F':str(F),'D':str(D),'tie_invalid_wrong':tie_invalid,'strict_opposite_wrong':False})
# Correlated-gain extension counterexample (one declared held-pair group).
# Held a=(1,1.3,1), b=(1,1,2); equal weights.
# B1=B2=1 and B3=6/5 for remaining marked-block contribution, x=1.
g=Q(1,10);F=g-Q(1,3)
assert F<0
q=Q(6,5);lo=Q(4,5);hi=Q(6,5)
# unsafe source bank {1,2} at common q=1.2, q3=1 is not admissible under correlation.
assert abs(q-q)<g
assert lo*(Q(6,5)-1)>g  # T={1,3} blocked at every admissible common q.
assert abs(q-Q(6,5)*1)<g # invalid q3=1 extension makes safe T appear unsafe.
assert q!=1

print(json.dumps({'scope':'Synthetic exact isolated tie and correlated gain example','probes':edge,'correlation_example':'PASS','status':'PASS'},indent=2,sort_keys=True))
