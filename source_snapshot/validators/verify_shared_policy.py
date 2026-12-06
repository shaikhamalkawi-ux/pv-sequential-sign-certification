#!/usr/bin/env python3
"""Independent verification of attained common-gain campaign integrals.
Uses direct no-stop unions of weak halfspaces, not first-crossing event sweeps.
Every interval has a fixed admissible vector. Equality points have zero measure.
"""
import argparse,csv,itertools,json,sys,math
from collections import defaultdict,Counter
from pathlib import Path
from fractions import Fraction as Q
import locked_source_loader as src
sys.set_int_max_str_digits(0)
CAPS={'R1':Q('23572788688111789979715820646/1973525607500675564748442531725'),'G1':Q('771653895399023175285905395659154417617487338919/63767815594521615774489701285897514299855026214460')}
Z,O=Q(0),Q(1)
def union(xs):
 ys=[]
 for a,b in sorted(xs):
  if a>=b:continue
  if ys and a<=ys[-1][1]:ys[-1]=(ys[-1][0],max(ys[-1][1],b))
  else:ys.append((a,b))
 return ys
def inter(xs,ys):
 i=j=0;zs=[]
 while i<len(xs) and j<len(ys):
  a,b=xs[i];c,d=ys[j]
  if max(a,c)<min(b,d):zs.append((max(a,c),min(b,d)))
  if b<=d:i+=1
  else:j+=1
 return zs
def ge(a,b):
 if a>=0 and b>=0:return [(Z,O)]
 if a<=0 and b<=0:return [] # at most isolated endpoints, except a=b=0 above
 if a<0:return [(Q(-a,b-a),O)]
 return [(Z,Q(a,a-b))]
def length(xs):return sum((b-a for a,b in xs),Z)
def main(a):
 src.admit(a);ws,P,_,_,nodes,_=src.load(a);wv,orders=src.weights(ws,nodes);names=list(P);N=len(nodes);assert N==14 and all(len(x)==N for x in orders)
 rows=list(csv.DictReader(a.witness.open()));results=list(csv.DictReader(a.bounds.open()));ref={(r['cap'],int(r['mask'])):r for r in results};assert len(ref)==25
 groups=defaultdict(list);all_groups=defaultdict(list)
 for r in rows:
  cap=r['cap'];mask=int(r['mask']);oi=int(r['order']);pi=int(r['partition']);t=tuple(map(int,r['t'].split('|')));l,u=Q(r['left']),Q(r['right']);n=int(r['cells']);assert len(t)==mask.bit_count() and all(-1<=v<=1 for v in t) and 0<=l<u<=1
  groups[cap,mask,oi,pi,t].append((l,u,n));all_groups[cap,mask,oi,pi].append((l,u,n))
 assert set(all_groups)=={(c,m,o,p) for c,m in ref for o,p in itertools.product(range(2),repeat=2)}
 for r in all_groups.values():
  rr=sorted(r);assert rr[0][0]==0 and rr[-1][1]==1 and all(b[0]==a[1] for a,b in zip(rr,rr[1:]))
 # Independent weighted coefficients via total minus prefix, not primary code.
 base={}
 for oi,o in enumerate(orders):
  for pi in range(2):
   blocks=[]
   for m in names:
    a0=[[w[n]*P[m][n]/P[m][src.STC] for n in o] for w in wv]
    a1=[[v if (n[0]<600 if pi==0 else n[1]>25) else Z for v,n in zip(arr,o)] for arr in a0]
    blocks.append((a0,a1))
   for cap,delta in CAPS.items():
    recs=[]
    for h in range(2,N):
     coeff=[]
     for j in range(12):
      a0,a1=blocks[j];coef=tuple(tuple(sum(arr[:h]) for arr in a0) if typ==0 else tuple(sum(arr)-sum(arr[:h]) for arr in a0) if typ==1 else tuple(delta*(sum(arr)-sum(arr[:h])) for arr in a1) for typ in range(3));coeff.append(coef)
     den=math.lcm(*(x.denominator for z in coeff for v in z for x in v));recs.append([tuple(tuple(int(x*den) for x in v) for v in z) for z in coeff])
    base[cap,oi,pi]=recs
 stats=Counter();means=defaultdict(Q)
 for (cap,mask,oi,pi,t),segs in groups.items():
  S=[i for i in range(12) if mask>>i&1];assert '|'.join(names[i] for i in S)==ref[cap,mask]['bank'];q=dict(zip(S,t));non=[i for i in range(12) if i not in S];scope=union((l,u) for l,u,n in segs)
  pairs=[ab for ab in itertools.combinations(range(12),2) if any(x in non for x in ab)];waiting={ab:scope for ab in pairs};vals=[Q(N*len(S)+2*len(non))*(u-l) for l,u,n in segs]
  for rec in base[cap,oi,pi]:
   R={i:tuple(rec[i][1][j]+q[i]*rec[i][2][j] for j in range(2)) for i in S};module={i:[] for i in non}
   for ab in pairs:
    a1,b1=ab
    if not waiting[ab]:continue
    D=tuple(rec[a1][0][j]-rec[b1][0][j] for j in range(2));cal=[i for i in S if i not in ab];no=[]
    for i,j in itertools.permutations(cal,2):
     dif=tuple(R[i][k]-R[j][k] for k in range(2));v=inter(ge(dif[0]-D[0],dif[1]-D[1]),ge(dif[0]+D[0],dif[1]+D[1]));no+=v;stats['weak_pair_tests']+=1
    waiting[ab]=inter(waiting[ab],union(no));stats['prefix_waiting_checks']+=1
    for i in ab:
     if i in module:module[i]+=waiting[ab]
   for i in non:
    v=union(module[i]);stats['module_deadline_unions']+=1
    for k,(l,u,n) in enumerate(segs):vals[k]+=length(inter(v,[(l,u)]))
  for (l,u,n),actual in zip(segs,vals):
   assert actual==(u-l)*n,(cap,mask,oi,pi,t,l,u,n,float(actual/(u-l)));means[cap,mask]+=actual/4;stats['policy_cells_verified']+=1
  stats['fixed_policy_groups']+=1
 for k,r in ref.items():assert means[k]==Q(r['lower_exact'])==Q(r['upper_exact']),(k,float(means[k]));stats['exact_equalities_verified']+=1
 a.out.write_text(json.dumps(dict(status='PASS',**stats,scope='Independent weak no-stop union integration verifies each selected policy cell and all 25 exact upper/lower equalities. Not a physical metrology or all-row gain model.'),indent=2,sort_keys=True)+'\n');print(a.out.read_text(),flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('power','weights','nrel','sandia','witness','bounds','out'):p.add_argument('--'+k,type=Path,required=True)
 main(p.parse_args())
