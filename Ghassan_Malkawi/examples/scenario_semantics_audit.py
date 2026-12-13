#!/usr/bin/env python3
"""Source-free independent Fraction verifier for RD5-EP7 Proposition 8/Theorem 9
SCOPED: finite-scenario Boolean semantic checks, not a proof of continuous-parameter theorems.
"""
import argparse, itertools, json, hashlib, random
from fractions import Fraction as Q
from pathlib import Path

Q1=Q(1)

def weighted_sums(held_a,held_b,refs,weights,part,x,qs):
    h=len(held_a)-2 # non-STC prefix target count until last, one unvisited at last
    D=[]; F=sum((weights[j]*(held_a[j]-held_b[j]) for j in range(len(held_a))),Q(0))
    for k in range(1,h+1):
        D.append(sum((weights[j]*(held_a[j]-held_b[j]) for j in range(k+1)),Q(0)))
    s=[]
    for k in range(1,h+1):
        temp=[]
        for i,z in enumerate(refs):
            A=sum((weights[j]*z[j] for j in range(k+1,len(z)) if part[j]==0),Q(0))
            B=sum((weights[j]*z[j] for j in range(k+1,len(z)) if part[j]==1),Q(0))
            temp.append(x*A+qs[i]*B)
        s.append(temp)
    return D,F,s

def direct(selected,D,F,s,x,scoring):
    for h,(d,vs) in enumerate(zip(D,s),1):
        if d==0: continue
        a=[vs[i] for i in selected]
        if max(a)-min(a) < x*abs(d):
            isbad = d*F<0 or (scoring=='tie-invalid' and F==0)
            return not isbad,h,isbad
    return True,None,False

def cut_formula(selected,D,F,s,x,scoring):
    # implement source's sorted suffix construction, NOT direct extrema
    blockers=[];danger=[]
    for h,(d,values) in enumerate(zip(D,s)):
        t=x*abs(d)
        if t==0:
            B=True
        else:
            pi=sorted(range(len(values)),key=lambda j:(values[j],j))
            # source suffix OR variables L_j
            suffix=[False]*(len(pi)+1)
            for idx in range(len(pi)-1,-1,-1):
                suffix[idx]=(pi[idx] in selected) or suffix[idx+1]
            B=False
            for idx,ii in enumerate(pi):
                if ii not in selected:continue
                k=next((j for j in range(idx+1,len(pi)) if values[pi[j]]-values[ii]>=t),len(pi))
                if suffix[k]:B=True;break
        blockers.append(B)
        danger.append(d!=0 and (d*F<0 or (scoring=='tie-invalid' and F==0)))
    P=True
    for B,d in zip(reversed(blockers),reversed(danger)):
        P= (B and P) if d else ((not B) or P)
    return P

def mk_case(rng):
    n=rng.randint(4,8); h=rng.randint(1,5); J=h+2
    def row():return [Q1]+[Q(rng.randint(1,48),8) for _ in range(J-1)]
    a,b=row(),row()
    refs=[row() for _ in range(n)]
    w=[Q(1,J) for _ in range(J)]
    part=[0]+[rng.randint(0,1) for _ in range(J-1)]
    x=Q(rng.choice([19,20,21]),20)
    qs=[Q(rng.choice([18,19,20,21,22]),20) for _ in range(n)]
    # δ=1/10 is a valid cap for each q
    assert all(Q(9,10)<=q<=Q(11,10) for q in qs)
    return a,b,refs,w,part,x,qs

def nonmonotone_witness():
    # STC + conditions 1,2,3; one positive common-parameter path.
    # All weights =1/4, two held differences +1,-2,+2 across non-STC.
    held_a=[Q1,Q(5),Q(4),Q(6)]
    held_b=[Q1,Q(4),Q(6),Q(4)]
    refs=[[Q1,Q(2),Q(10),Q(10)], [Q1,Q(2),Q(10),Q(21,2)], [Q1,Q(2),Q(23,2),Q(21,2)]]
    part=[0,1,1,1];w=[Q(1,4)]*4;x=Q1;qs=[Q1]*3
    D,F,s=weighted_sums(held_a,held_b,refs,w,part,x,qs)
    out={}
    for C in [(0,1),(0,1,2)]:
        out[str(C)]={'direct':direct(C,D,F,s,x,'tie-invalid'), 'circuit':cut_formula(C,D,F,s,x,'tie-invalid')}
    assert out[str((0,1))]['direct'][0] is True
    assert out[str((0,1,2))]['direct'][0] is False
    assert D==[Q(1,4),Q(-1,4)] and F==Q(1,4)
    return {'F':str(F),'prefix_D':[str(z) for z in D],'small_bank_safe':True,'larger_bank_unsafe':True,'case':out}

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--out',required=True);parser.add_argument('--cases',type=int,default=800);args=parser.parse_args()
    rng=random.Random(20261211);tot=0;bad=0;accepted=0;tie_cases=0;zeroD=0;cut_tests=0;cut_failed=0
    per_case=[]
    for case in range(args.cases):
        a,b,refs,w,part,x,qs=mk_case(rng)
        D,F,s=weighted_sums(a,b,refs,w,part,x,qs)
        if F==0:tie_cases+=1
        zeroD+=sum(d==0 for d in D)
        n=len(refs);cand=[]
        for r in range(2,n+1):
            for C in itertools.combinations(range(n),r):
                for scoring in ['strict-opposite','tie-invalid']:
                    d=direct(C,D,F,s,x,scoring);c=cut_formula(C,D,F,s,x,scoring)
                    tot+=1;bad+=int(d[0]!=c);accepted+=int(d[1] is not None)
                    if d[2] and len(cand)<2:cand.append((C,scoring))
        # fixed scenario for each rejected bank extended with q=1 on unselected identities
        for C,scoring in cand:
            expanded_q=[qs[i] if i in C else Q1 for i in range(n)]
            DD,FF,ss=weighted_sums(a,b,refs,w,part,x,expanded_q)
            assert DD==D and FF==F
            assert direct(C,DD,FF,ss,x,scoring)[2]
            for size in range(2,n+1):
                for C2 in itertools.combinations(range(n),size):
                    cut_tests+=1
                    if direct(C2,DD,FF,ss,x,scoring)[0]!=cut_formula(C2,DD,FF,ss,x,scoring):cut_failed+=1
        per_case.append([case,n,len(D),len(cand)])
    nm=nonmonotone_witness()
    assert bad==0 and cut_failed==0
    result={'title':'Independent source-free Prop8 scenario truth and q-extension finite audit','date':'2026-12-11','random_seed':20261211,'generated_scenarios':args.cases,'eligible_bank_decision_comparisons':tot,'circuit_vs_direct_mismatches':bad,'accepted_paths_checked':accepted,'scenarios_with_tied_full_contrast':tie_cases,'exact_zero_partial_prefixes':zeroD,'witness_extended_bank_tests':cut_tests,'witness_extension_mismatches':cut_failed,'nonmonotonic_positive_STC_scenario':nm,'claim_limit':'Synthetic finite tests, NOT theorem proof, human proof review, physical validation, or complete source reproduction.'}
    p=Path(args.out);p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(result,ensure_ascii=False,indent=2,sort_keys=True)+'\n',encoding='utf-8');print(json.dumps({k:v for k,v in result.items() if k!='nonmonotonic_positive_STC_scenario'},indent=2))
if __name__=='__main__':main()
