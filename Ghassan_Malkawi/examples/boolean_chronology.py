"""Source-free abstract Boolean chronology checks extracted from the prior R16 audit."""
from fractions import Fraction as F
from itertools import product
import json
def direct_blocker(vals,mask,t):
    v=[z for i,z in enumerate(vals) if mask>>i&1]
    return (max(v)-min(v)>=t) if t>0 else True

def suffix_blocker(vals,mask,t):
    if t==0:return True
    order=sorted(range(len(vals)),key=lambda i:(vals[i],i))
    vs=[vals[i] for i in order]
    suffix=[False]*(len(vals)+1)
    for j in range(len(vals)-1,-1,-1):suffix[j]=bool(mask>>order[j]&1) or suffix[j+1]
    for i in range(len(vals)):
        j=i+1
        while j<len(vals) and vs[j]-vs[i]<t:j+=1
        if (mask>>order[i]&1) and suffix[j]:return True
    return False

def first_safe(blocks,danger):
    for b,d in zip(blocks,danger):
        if not b:
            return not d
    return True

def recursion_safe(blocks,danger):
    p=True
    for b,d in zip(reversed(blocks),reversed(danger)):
        p=(b and p) if d else ((not b) or p)
    return p

def radius_membership(b0,c,v,e):
    b=max(b0,c)
    l=max(F(0),v-e);r=min(F(1),v+e)
    return (l>=0 and r<=b) or (l>c and r<=1) if b0>=c else (r<c) or (l>c)

def main():
    blocker_checks=0
    value_sets=[tuple(F(x,10) for x in raw) for raw in
       ((0,2,4,7,7,9),(0,0,0,0,0,0),(1,3,3,5,7,7),(0,1,1,1,2,5),(5,2,2,1,4,8))]
    for vs in value_sets:
        for n in range(2,7):
            sub=vs[:n]
            for mask in range(1<<n):
                if mask.bit_count()<2:continue
                for t in (F(0),F(1,10),F(2,10),F(3,10),F(7,10),F(1)):
                    assert direct_blocker(sub,mask,t)==suffix_blocker(sub,mask,t),(sub,mask,t)
                    blocker_checks+=1
    recurrence_checks=0
    for H in range(1,9):
        for b in product((False,True),repeat=H):
            for danger in product((False,True),repeat=H):
                assert first_safe(b,danger)==recursion_safe(b,danger),(H,b,danger)
                recurrence_checks+=1
    # Radius equality cannot alone certify an open endpoint under tie-invalid.
    c=F(1,2);b0=F(2,5);v=c;e=F(0)
    r4=max(max(c,b0)-v,v-c)
    assert e==r4==0 and not radius_membership(b0,c,v,e)
    print(json.dumps({'status':'PASS','suffix':blocker_checks,'chronology':recurrence_checks,'radius_boundary':'PASS','scope':'Synthetic logic only'},indent=2))

if __name__=='__main__':main()
