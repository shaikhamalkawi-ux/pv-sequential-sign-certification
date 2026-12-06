#!/usr/bin/env python3
"""Reaggregate exact archived diagnostic ledgers. Does not reperform source extraction or certify metrology.
Usage: python check_diagnostics.py M11.zip M09.zip M10.zip output.json
The three inputs must be lawfully obtained; their raw-source-containing ancestors are not distributed here.
"""
import csv, io, json, sys, hashlib, zipfile, itertools
from pathlib import Path
from fractions import Fraction as F
from collections import defaultdict
expected=['100b3b86380794b20fd0d21a733e691d8eb8d5cd0b1d464cd94e2c33df725c2b','d09edc40f2d668e63d65989efd7c9c7cb15f31c6777a24ed5a7d7bba8ea1a2c1','ca92cf6454dec230ca9c2d5b337625e2c04488e3b38ab9d436d2704682286fc9']
zs=[]; manifests=[]
for p,h in zip(sys.argv[1:4],expected):
 assert hashlib.sha256(Path(p).read_bytes()).hexdigest()==h
 z=zipfile.ZipFile(p);assert z.testzip() is None
 lines=z.read('SHA256SUMS.txt').decode().splitlines();count=0
 for line in lines:
  if not line.strip():continue
  hh,n=line.split(maxsplit=1);assert hashlib.sha256(z.read(n.strip().lstrip('*'))).hexdigest()==hh;count+=1
 manifests.append(count);zs.append(z)
M11,M09,M10=zs
def rows(z,n):return list(csv.DictReader(io.StringIO(z.read('results/'+n+'.csv').decode('utf-8-sig'))))
def sign(x):return (x>0)-(x<0)
def at(ab,t):return (1-t)*ab[0]+t*ab[1]
def length(a,b):
 cuts={F(0),F(1)}
 for x,y in [a,b]:
  if x!=y:
   z=-x/(y-x)
   if 0<z<1:cuts.add(z)
 cuts=sorted(cuts);return sum((r-l for l,r in zip(cuts,cuts[1:]) if sign(at(a,(l+r)/2))!=sign(at(b,(l+r)/2))),F(0))
p=rows(M11,'pair_ledger');assert len(p)==90
for r in p:
 a=F(r['corr_A']),F(r['corr_S']);b=F(r['raw_A']),F(r['raw_S']);assert length(a,b)==F(r['disagreement_exact']);assert sum(sign(at(a,F(i,4)))!=sign(at(b,F(i,4))) for i in range(5))==int(r['anchor_disagree']);assert int(r['JOINT_pass'])==int(r['IV_pass'])&int(r['FF_pass'])
rr=[]
for k in ['UNGATED','IV','FF','JOINT']:
 q=[r for r in p if k=='UNGATED' or int(r[k+'_pass'])];n=len(q);ds=sum((F(r['disagreement_exact']) for r in q),F(0)); rr.append(dict(rule=k,eligible=n,affected=sum(F(r['disagreement_exact'])>0 for r in q),mean_length_percent=float(ds*100/n),anchor_disagree=sum(int(r['anchor_disagree']) for r in q),anchor_total=5*n,lowlight_reversals=sum(int(r['lowlight_reverse']) for r in q)))
assert [(r['eligible'],r['affected'],r['anchor_disagree'],r['lowlight_reversals']) for r in rr]==[(90,6,22,7),(64,6,22,5),(45,2,6,3),(28,2,6,1)]
assert not any(r['group']=='Golden' and int(r['JOINT_pass']) for r in p)
# Verify numerical witness values and entire interval partition coverage using exact rationals.
for r in p:
 if r['a']=='mSi0188' and r['b']=='CIGS8-001':assert F(r['corr_A'])<0 and F(r['corr_S'])<0 and F(r['raw_A'])>0 and F(r['raw_S'])>0 and int(r['JOINT_pass'])==1 and F(r['disagreement_exact'])==1
nom=rows(M09,'pair_paths');anc=rows(M09,'pair_anchors');ev=rows(M09,'event_cells');assert len(nom)==24 and len(anc)==120 and len(ev)==34;assert all(int(x['early']) and not int(x['wrong']) and not int(x['tail_breach']) for x in anc)
for r in nom:
 q=sorted([x for x in ev if all(x[k]==r[k] for k in ['bank','order','a','b'])],key=lambda x:F(x['lambda_left']));assert F(q[0]['lambda_left'])==0 and F(q[-1]['lambda_right'])==1 and all(F(a['lambda_right'])==F(b['lambda_left']) for a,b in zip(q,q[1:]));assert all(not int(x['wrong']) and not int(x['tail_breach']) and 0<int(x['depth'])<14 for x in q);assert sum((F(x['length_exact'])*int(x['depth']) for x in q),F(0))==F(r['mean_conditions_exact'])
paths=rows(M10,'paths');a10=rows(M10,'anchors');ev10=rows(M10,'event_cells');bound=rows(M10,'boundaries');w=rows(M10,'verified_failure_witnesses');assert (len(paths),len(a10),len(ev10),len(bound),len(w))==(96,480,244,340,120)
assert all(int(x['sign_certified']) and int(x['latest_upper'])<=12 for x in a10+ev10+bound)
for r in paths:
 q=sorted([x for x in ev10 if all(x[k]==r[k] for k in ['bank','order','partition','cap','a','b'])],key=lambda x:F(x['left']));assert F(q[0]['left'])==0 and F(q[-1]['right'])==1 and all(F(a['right'])==F(b['left']) for a,b in zip(q,q[1:]));assert all(sum(((F(x['right'])-F(x['left']))*int(x[k]) for x in q),F(0))==F(r[k+'_exact']) for k in ['earliest','latest_upper','nominal','sign_certified','tail_certified'])
for r in w:
 pre,tail,spread,full=[F(r[k+'_exact']) for k in ['prefix','tail','spread','full']];assert pre+tail==full and abs(pre)>spread and abs(tail)>spread and sign(pre)==sign(full) and r['bank']=='CFV' and (r['a'],r['b'])==('B','C')
wa=[r for r in w if r['probe']=='anchor'];assert len(wa)==40
s=[]
for bank in ['CFV','ESTI','Golden','Cocoa/Eugene']:
 n=[r for r in nom if r['bank']==bank];b=[r for r in paths if r['bank']==bank];a=[r for r in a10 if r['bank']==bank];assert len(n)==6 and len(b)==24 and len(a)==120
 s.append(dict(bank=bank,nominal=float(sum((F(r['mean_conditions_exact']) for r in n),F(0))/len(n)),earliest=float(sum((F(r['earliest_exact']) for r in b),F(0))/len(b)),upper=float(sum((F(r['latest_upper_exact']) for r in b),F(0))/len(b)),correct=sum(int(r['sign_certified']) for r in a),residual_premise=sum(int(r['tail_certified']) for r in a)))
assert [(r['correct'],r['residual_premise']) for r in s]==[(120,80),(120,120),(120,120),(120,120)]
res=dict(status='PASS',scope='Exact archived-ledger reaggregation; not a fresh raw-source or full proof-chain replay',archive_manifest_entries=manifests,record_target_pairs=rr,measured_curve_transfer=s,nominal_paths=len(nom),nominal_anchors=len(anc),nominal_open_cells=len(ev),positive_paths=len(paths),positive_anchors=len(a10),positive_open_cells=len(ev10),positive_boundaries=len(bound),residual_failure_witness_arithmetic=len(w),residual_failure_anchor_witnesses=len(wa))
Path(sys.argv[4]).write_text(json.dumps(res,indent=2)+'\n');print(json.dumps(res,indent=2))
