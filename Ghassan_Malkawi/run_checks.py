#!/usr/bin/env python3
"""Public synthetic regression; no producer inputs or historical scientific rerun."""
import sys, random, json
from fractions import Fraction as Q
from pathlib import Path
BASE=Path(__file__).resolve().parent
if not __debug__: raise RuntimeError('Do not use Python -O')
def smoke():
 sys.path.insert(0,str(BASE/'algorithms/rd2'))
 from selector import Scenario
 rng=random.Random(20261211)
 checked=accepted=wrong=0
 for trial in range(88):
  M=3+trial%5;H=2+trial%4; elig=tuple(range(M));rows=[]
  for h in range(H):
   rows.append((Q(rng.randrange(5)),bool(rng.randrange(2)),tuple(Q(rng.randrange(-4,6)) for _ in elig)))
  sc=Scenario(elig,tuple(rows),'SYN'+str(trial),'0','1',('1',)*M)
  masks=[bank for bank in range(1<<M) if bank.bit_count()>=2]
  selection=[sum(1<<j for j,bank in enumerate(masks) if bank>>i&1) for i in range(M)]
  cut=sc.bad_bits(selection,(1<<len(masks))-1)
  for bank in range(1<<M):
   if bank.bit_count()<2:continue
   got=sc.first(bank);oracle=(None,False)
   ix=[i for i in elig if (bank>>i)&1]
   for h,(threshold,is_bad,values) in enumerate(rows):
    available=[values[i] for i in ix]
    if max(available)-min(available)<threshold:
     oracle=(h,is_bad);break
   assert bool(cut & (1<<masks.index(bank))) == oracle[1]
   if got!=oracle:raise ValueError('first-stop mismatch: '+str((trial,bank)))
   checked+=1;accepted+=got[0] is not None;wrong+=got[1]
 # strict acceptance: a spread equal to threshold does NOT accept
 a=Scenario((0,1),((Q(1),True,(Q(0),Q(1))),(Q(2),True,(Q(0),Q(1)))),'strict','0','1',('1','1'))
 b=Scenario((0,1),((Q(2),False,(Q(0),Q(1))),(Q(2),True,(Q(0),Q(1)))),'chronological','0','1',('1','1'))
 if a.first(3)!=(1,True) or b.first(3)!=(0,False):raise ValueError('boundary/first-stop contract violated')
 return {'status':'PASS','seed':20261211,'synthetic_bank_path_comparisons':checked,'accepted':accepted,'wrong_first':wrong,'mismatches':0,'strict_equality_and_chronology':'PASS','scope':'Synthetic smoke only; not physical validation'}

if __name__=='__main__': print(json.dumps(smoke(),indent=2,sort_keys=True))
