#!/usr/bin/env python3
"""Source-independent adversarial math checks for RD5-EP7, 11 Dec 2026.

Tests target *new* corners versus prior R7: interval range compression,
Helly small local obstructions, Thm4 determinant degree accounting, S37 two-world,
S39 window/radius supremum endpoint logic. No project solver import.
"""
import itertools, json, random
from fractions import Fraction as F
from pathlib import Path

SEED=20261211
R=random.Random(SEED+8)
import argparse
parser=argparse.ArgumentParser(description=__doc__); parser.add_argument('--out',required=True,type=Path); OUT=parser.parse_args().out; OUT.mkdir(parents=True,exist_ok=True)
counts={}

def frac(a,b=1): return F(a,b)
def rn(lo=0,hi=8,den=7):return F(R.randint(lo,hi),den)

def range_box(A,B,x,delta):
    L=[x*a+(1-delta)*b for a,b in zip(A,B)]
    U=[x*a+(1+delta)*b for a,b in zip(A,B)]
    v=min(U)
    witness=[max(l,min(u,v)) for l,u in zip(L,U)]
    formula=max(F(0),max(L)-min(U))
    assert max(witness)-min(witness)==formula
    assert all(l<=s<=u for l,s,u in zip(L,witness,U))
    return formula

# exact local feasibility of strict simultaneous directed inequalities
# x(A_c-A_e-g)+(1-delta) B_c-(1+delta)B_e < 0 (all ordered distinct c,e)
def local_accept(A,B,g,u,delta,idx):
    idx=tuple(idx)
    if len(idx)<2: return False
    low, high=F(1,u),u
    tests=[]
    for c,e in itertools.permutations(idx,2):
        aa=A[c]-A[e]-g
        bb=(1-delta)*B[c]-(1+delta)*B[e]
        tests.append((aa,bb))
        if aa==0:
            if bb>=0:return False
        elif aa>0: high=min(high,-bb/aa)
        else: low=max(low,-bb/aa)
    if low<high: return True
    if low>high:return False
    return all(a*low+b<0 for a,b in tests) # singleton endpoint feasible only if all strict

casecount=7000
helly_fail=helly_triples=helly_all_accept=0
helly_example=None
for trial in range(casecount):
    n=R.randrange(3,9)
    A=[rn(0,35) for _ in range(n)]
    B=[rn(0,30) for _ in range(n)]
    g=rn(1,18,9)
    rho=F(R.randrange(0,13),50)
    u=(1+rho)/(1-rho)
    delta=F(R.randrange(0,10),30)
    for _ in (0,):
        range_box(A,B,F(1,1)+F(R.randrange(0,5),10),delta)
    is_acc=local_accept(A,B,g,u,delta,range(n))
    if is_acc:
        helly_all_accept+=1
    else:
        helly_fail+=1
        obstruction=None
        for k in (2,3):
            for ss in itertools.combinations(range(n),k):
                if not local_accept(A,B,g,u,delta,ss):
                    obstruction=ss;break
            if obstruction is not None:break
        if obstruction is None:raise AssertionError('Helly 3-subset counterexample')
        if len(obstruction)==3:
            helly_triples+=1
            if helly_example is None:
                helly_example={'A':list(map(str,A)),'B':list(map(str,B)),'g':str(g),'u':str(u),'delta':str(delta),'obstruction':list(obstruction)}
counts['range_interval_attainment']=casecount
counts['local_helly_cases']=casecount
counts['local_helly_full_accept']=helly_all_accept
counts['local_helly_full_blocked']=helly_fail
counts['local_helly_obstruction_3']=helly_triples
counts['local_helly_no_obstruction']=0
# An independently readable rational certificate with strict x bounds.
# This was discovered by deterministic random search; no model from the paper imported.
assert helly_example is not None
AA=[F(v) for v in helly_example['A']]
BB=[F(v) for v in helly_example['B']]
assert helly_example['obstruction']==[0,1,3]
assert helly_example['g']=='1' and helly_example['u']=='61/39' and helly_example['delta']=='1/6'
cc=tuple(helly_example['obstruction'])
assert not local_accept(AA,BB,F(1),F(61,39),F(1,6),cc)
assert all(local_accept(AA,BB,F(1),F(61,39),F(1,6),s) for s in itertools.combinations(cc,2))
# The 1->0 upper blocker is (16/7)x-38/21<0 => x<19/24.
# The 1->3 lower blocker is (-13/7)x+71/42<0 => x>71/78.
assert AA[1]-AA[0]-1==F(16,7)
assert BB[1]-BB[0]-F(1,6)*(BB[1]+BB[0])==-F(38,21)
assert AA[1]-AA[3]-1==-F(13,7)
assert BB[1]-BB[3]-F(1,6)*(BB[1]+BB[3])==F(71,42)
assert F(71,78)>F(19,24)

# Source-independent S37 two-world argument: arbitrary unseen target tail, exact rationals
amb=0
for trial in range(1000):
    w=F(R.randrange(1,13),17)
    d=F(R.randrange(-90,91),13)
    K=F(abs(d)//w+2) # safe rational > abs(d)/w; floor +2
    if not (K>abs(d)/w+1): K=abs(d)/w+2
    assert d+w*K>0 and d-w*K<0 and K>0
    amb+=1
counts['s37_two_world_exact']=amb

# S39 window feasibility and supremal radius by explicit closed-interval containment
# formulas use b=max(c,b0), not raw b0.
def W_ok(v,e,c,b0,tie):
    l=max(F(0),v-e);r=min(F(1),v+e)
    assert l<=r
    if b0>=c:
        left=(r<=b0)
        right=(l>c if tie else l>=c)
    else:
        left=(r<c if tie else r<=c)
        right=(l>c if tie else l>=c)
    return left or right
win_tests=0;less_ok=0;more_blocked=0;equal_allowed=0;equal_denied=0
for b0,c in [(F(4,5),F(2,5)),(F(1,5),F(2,5)),(F(3,5),F(3,5))]:
    b=max(c,b0)
    for i in range(101):
        v=F(i,100)
        r=max(b-v,v-c)
        assert r>=0
        for tie in (False,True):
            for j in range(101):
                e=F(j,100)
                good=W_ok(v,e,c,b0,tie)
                win_tests+=1
                if e<r:
                    # only exception: at v==c, b0<c, tie case r==0 (no e<r)
                    assert good,(b0,c,v,e,r,tie)
                    less_ok+=1
                if e>r:
                    assert not good,(b0,c,v,e,r,tie)
                    more_blocked+=1
                if e==r:
                    if good: equal_allowed+=1
                    else: equal_denied+=1
counts['s39_window_grid_checks']=win_tests
counts['s39_e_less_sup_safe']=less_ok
counts['s39_e_more_sup_blocked']=more_blocked
counts['s39_e_equal_allowed']=equal_allowed
counts['s39_e_equal_denied']=equal_denied

# S39 fallback Lebesgue length formula; intervals of v requiring fallback are (b-e,c+e)
# when b>=c, independent clipping proof. Endpoints contribute zero measure.
for b0,c in [(F(4,5),F(2,5)),(F(1,5),F(2,5)),(F(3,5),F(3,5))]:
    b=max(b0,c)
    for j in range(101):
        e=F(j,100)
        length=max(F(0),min(F(1),c+e)-max(F(0),b-e))
        assert F(0)<=length<=F(1)
        # Independent integration of the *decision predicate* over its
        # exact critical breakpoints, not reuse of the closed-form length.
        clip=lambda z:max(F(0),min(F(1),z))
        edges=sorted({F(0),F(1),clip(b-e),clip(c+e)})
        for tie in (False,True):
            bad=F(0)
            for a,z in zip(edges,edges[1:]):
                midpoint=(a+z)/2
                if not W_ok(midpoint,e,c,b0,tie):bad+=z-a
            assert bad==length,(b0,c,e,tie,bad,length)
counts['s39_fallback_length_exact']=606

# Source snippet content/bounds: determinant-degree accounting in n+2 LP.
# SymPy is used ONLY for the algebraic accounting cross-check; no source equations imported.
import sympy as sp
lam=sp.symbols('lam')

def det_degree_synthetic(n, max_sets):
    d=n+2
    rng=random.Random(202612110+n)
    # x,q1,...,qn,eta, affine lambda in first n+1 columns, eta constant.
    # Integral synthetic coefficient rows approximate x,q flow of the theorem.
    rows=[]
    for j in range(d):
        vec=[sp.Integer(0)]*d
        vec[j]=sp.Integer(1)
        rows += [vec,[-x for x in vec]]
    for k in range(2*n+5):
        arr=[sp.Integer(rng.randint(-5,5))+sp.Integer(rng.randint(-3,3))*lam for _ in range(n+1)]
        arr += [sp.Integer(1 if k%2 else 0)]
        rows.append(arr)
    # Enumerate or sample basis matrices. General coefficient class is exactly theorem's.
    comb=list(itertools.combinations(range(len(rows)),d))
    rng.shuffle(comb)
    samples=comb[:max_sets]
    det_checked=eta_checked=other_checked=residual_checked=0
    dmax=pmax=othermax=resmax=0
    for ids in samples:
        Q=sp.Matrix([rows[z] for z in ids]); p=sp.Poly(Q.det(method='domain-ge'),lam).as_expr()
        if p==0:continue
        deg=sp.degree(p,lam)
        assert deg<=n+1,(n,ids,deg)
        dmax=max(dmax,int(deg));det_checked+=1
        bvec=sp.Matrix([sp.Integer(1) if k%2 else sp.Integer(0) for k in range(d)])
        # Cramer numerators
        nums=[]
        for k in range(d):
            Z=Q.copy(); Z[:,k]=bvec
            z=sp.Poly(Z.det(method='domain-ge'),lam).as_expr();nums.append(z)
            dg=sp.degree(z,lam) if z!=0 else -1
            assert dg<=(n+1 if k==d-1 else n)
            if k==d-1:
                eta_checked+=1;pmax=max(pmax,int(dg))
            else:
                other_checked+=1;othermax=max(othermax,int(dg))
        # residual of one nonbasis row
        row=rows[next(k for k in range(len(rows)) if k not in ids)]
        residual=sp.expand(p-sum(a*z for a,z in zip(row,nums)))
        dg=sp.degree(residual,lam) if residual!=0 else -1
        assert dg<=n+1,(n,ids,dg)
        residual_checked+=1;resmax=max(resmax,int(dg))
    return dict(n=n,bases=det_checked,eta_numerators=eta_checked,other_numerators=other_checked,residuals=residual_checked,max_det_degree=dmax,max_eta_degree=pmax,max_other_degree=othermax,max_residual_degree=resmax)

algebra=[det_degree_synthetic(2,110),det_degree_synthetic(3,50)]
counts['theorem4_symbolic_basis_checks']=algebra

record={'schema':'R8_SOURCE_INDEPENDENT_DEEP_PROOF_CORNERS','random_seed':SEED+8,'counts':counts,
'helly_one_size3_example':helly_example,
'limitations':['Synthetic finite testing and determinant-degree accounting only; source theorem proof still requires human expert scrutiny.',
'No original producer source, numerical frontier or retained experiment repeated.',
'No inference of physical calibration or first-stop deployment.']}
(OUT/'INDEPENDENT_R8_QA.json').write_text(json.dumps(record,indent=2,sort_keys=True,ensure_ascii=False)+'\n')
print(json.dumps(record,indent=2)[:7500])
