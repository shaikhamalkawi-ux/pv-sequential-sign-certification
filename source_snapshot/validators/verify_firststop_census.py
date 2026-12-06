#!/usr/bin/env python3
"""Independent source-exact verifier for the complete two-cap fixed-bank safety census.
Imports the admitted source reader, but not the witness generator or interval engines.
No raw response matrix is emitted. All arithmetic uses Fraction.
"""
import argparse,csv,hashlib,itertools,json,sys
from collections import Counter
from fractions import Fraction as Q
from pathlib import Path
import locked_source_loader as src
if hasattr(sys,'set_int_max_str_digits'):sys.set_int_max_str_digits(0)
R=Q(23572788688111789979715820646,1973525607500675564748442531725)
G=Q(771653895399023175285905395659154417617487338919,63767815594521615774489701285897514299855026214460)
Z=Q(0);O=Q(1)
def lerp(a,t):return (1-t)*a[0]+t*a[1]
def intersection_feasible(conditions):
    # Intersect the WEAK versions first, then test the midpoint of the resulting closed interval.
    # A nonempty interval can have a strict affine constraint zero at its interior only if identically zero there.
    # A singleton is evaluated directly. No numerical optimizer or previous interval routines.
    lo,hi=Z,O
    for a,b,strict in conditions:
        if a<0 and b<0:return False
        slope=b-a
        if slope>0:lo=max(lo,-a/slope)
        elif slope<0:hi=min(hi,-a/slope)
        elif a<0:return False
        if lo>hi:return False
    t=(lo+hi)/2
    return all((lerp((a,b),t)>0 if strict else lerp((a,b),t)>=0) for a,b,strict in conditions)

def main(a):
    if not __debug__:raise RuntimeError('Assertions must remain enabled')
    src.admit(a);ws,esti,_,_,nodes,_=src.load(a);names=list(esti);w,orders=src.weights(ws,nodes);assert all(len(o)==14 and set(o)==nodes for o in orders)
    z={m:{j:esti[m][j]/esti[m][src.STC] for j in nodes} for m in names};parts=(lambda j:j[0]<600,lambda j:j[1]>25);banks={m for m in range(1<<len(names)) if m.bit_count()>=4};assert len(banks)==3797
    def members(m):return tuple(c for i,c in enumerate(names) if m>>i&1)
    # Rebuild affine coefficients from the node-level source values, directly from the raw-input parser.
    groups={}
    for held_a,held_b in itertools.combinations(names,2):
      for oi,order in enumerate(orders):
        F=tuple(sum(v[j]*(z[held_a][j]-z[held_b][j]) for j in nodes) for v in w)
        for pi,part in enumerate(parts):
          rows=[]
          for h in range(1,14):
            vis=set(order[:h+1]);rem=nodes-vis;D=tuple(sum(v[j]*(z[held_a][j]-z[held_b][j]) for j in vis) for v in w)
            rr={m:tuple(sum(v[j]*z[m][j] for j in rem) for v in w) for m in names if m not in (held_a,held_b)}
            bb={m:tuple(sum(v[j]*z[m][j] for j in rem if part(j)) for v in w) for m in rr};rows.append((D,rr,bb))
          groups[held_a,held_b,oi,pi]=(F,rows)
    assert len(groups)==264;qa={};records=[]
    for cap,d in [('R1',R),('G1',G)]:
      safe={int(r['bank_mask']) for r in csv.DictReader((a.budget/'results'/f'{cap}_census.csv').open()) if r['window']=='full' and r['allprefix_safe']=='True'}
      minima=sorted(m for m in safe if not any(s!=m and s&m==s for s in safe));assert len(minima)=={'R1':10,'G1':15}[cap];assert {m for m in banks if any(s&m==s for s in minima)}==safe
      # All-prefix certificate for each inclusion-minimal bank: test all relevant strict/weak affine systems.
      stats=Counter()
      for m in minima:
        for (aa,bb,oi,pi),(F,rows) in groups.items():
          cal=tuple(c for c in members(m) if c not in (aa,bb));assert len(cal)>=2
          for h,(D,rs,B) in enumerate(rows,1):
            stats['minimal_bank_prefixes']+=1
            for s in (-1,1):
              base=[(s*D[0],s*D[1],True),(-s*F[0],-s*F[1],False)]
              if not intersection_feasible(base):continue
              stats['dangerous_minimal_bank_prefix_signs']+=1
              constraints=base+[(s*D[0]-rs[i][0]+rs[j][0]+d*(B[i][0]+B[j][0]),s*D[1]-rs[i][1]+rs[j][1]+d*(B[i][1]+B[j][1]),True) for i,j in itertools.permutations(cal,2)]
              stats['directed_strict_inequalities']+=len(constraints)-2
              assert not intersection_feasible(constraints),(cap,m,aa,bb,oi,pi,h,s)
      # Every excluded bank must have a witnessed NON-TIED wrong first sign.
      wr=json.loads((a.witnesses/f'{cap}_witnesses.json').read_text());assert len(wr)==len(banks-safe) and {r['bank_mask'] for r in wr}==banks-safe
      for r in wr:
        m=r['bank_mask'];assert r['cap']==cap;aa,bb,oi,pi=r['held_a'],r['held_b'],r['order'],r['partition'];assert (aa,bb,oi,pi) in groups;cal=[c for c in members(m) if c not in (aa,bb)];q={c:Q(v) for c,v in r['q'].items()};t=Q(r['lambda']);assert 0<=t<=1 and set(cal)==set(q) and all(1-d<=v<=1+d for v in q.values());ww={j:lerp((w[0][j],w[1][j]),t) for j in nodes};order=orders[oi];F=sum(ww[j]*(z[aa][j]-z[bb][j]) for j in nodes);D=Z;part=parts[pi]
        for h,j in enumerate(order[1:],1):
          D+=ww[j]*(z[aa][j]-z[bb][j]);rem=order[h+1:];vals=[sum(ww[k]*z[c][k]*(q[c] if part(k) else O) for k in rem) for c in cal];spread=max(vals)-min(vals);stats['direct_witness_prefixes']+=1
          if abs(D)>spread:break
        else:raise AssertionError(('unresolved',cap,m))
        assert D*F<0 and not r['tie_only'] and (h+1,F,D,spread)==(r['first_count'],Q(r['F']),Q(r['D']),Q(r['range'])),(cap,m)
        stats['non_tied_wrong_first_witnesses']+=1
      qa[cap]={'cap_exact':str(d),'all_banks':len(banks),'first_stop_safe':len(safe),'allprefix_safe':len(safe),'unsafe_banks':len(wr),'unresolved_banks':0,'tie_conventions':'both; safe under tie-invalid, strict-opposite witnesses for every excluded bank','minimal_banks':len(minima),'minimal_masks':minima,**stats}
      records.extend({'cap':cap,'bank_mask':m,'size':m.bit_count(),'bank':'|'.join(members(m)),'first_stop_safe':m in safe,'allprefix_safe':m in safe,'certificate':'minimal-safe-subset' if m in safe else 'non-tied-wrong-first-witness'} for m in sorted(banks))
      print(cap,qa[cap],flush=True)
    a.out.mkdir(parents=True,exist_ok=True)
    with (a.out/'complete_firststop_classification.csv').open('w',newline='') as f:
      writer=csv.DictWriter(f,fieldnames=records[0].keys());writer.writeheader();writer.writerows(records)
    qa['status']='PASS_COMPLETE_FIXED_BANK_FIRST_STOP_CLASSIFICATION';qa['source_sha256']=src.HASHES;qa['scope']='ESTI14, u=1, lambda in [0,1], two fixed orders, two separate partitions, fixed held rows, common-path q; only R1 and G1 caps'
    (a.out/'Independent_QA.json').write_text(json.dumps(qa,indent=2)+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in src.HASHES:p.add_argument('--'+k,type=Path,required=True)
    for k in ('budget','witnesses','out'):p.add_argument('--'+k,type=Path,required=True)
    main(p.parse_args())
