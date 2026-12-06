#!/usr/bin/env python3
"""Compact, source-hash-gated replay of the EC6, EC9 and EC10 independent certificate verifiers.
Only manifest-checked evidence archives are needed, not full editorial ancestor ZIPs.
Does not rerun witness searches, all historical proofs or prior deadline upper-bound construction.
"""
import argparse,hashlib,json,os,subprocess,sys,zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from verify_decisions import verify_archives
H={'power':'498767190666cb2685dcdc82ded74a6a426bcd9f31ea2e8e652ecb2bd3af87ae','weights':'8efb12bd927ba19686b7d460efc41bae6e49e35fd3ce4cbf555024d2144956f8','nrel':'7bda8da9b8fe5cf0aa25c487b9f2df79ecc95a47f7bf98feeb54960a514d4e33','sandia':'9083c1b90616b35e10fcf127e80d386f1bf37722f946476a090ed6ef35526bca'}
def main(a):
 assert __debug__
 for k,h in H.items():assert hashlib.sha256(getattr(a,k).read_bytes()).hexdigest()==h,k+' SHA-256 mismatch'
 zs,n=verify_archives();o=a.out.resolve();o.mkdir(parents=True,exist_ok=True);assert not list(o.iterdir()),'Use an empty output directory'
 names={'budget':'Scientific_Budget_Audit_RETAINED.zip','ec6':'FirstStop_Census_Audit.zip','ec9':'Shared_Gain_Campaign_Audit.zip','ec10':'Shared_Pair_Mean_Audit.zip'}
 for k,v in names.items():zs[v].extractall(o/k)
 common=[v for k in H for v in ('--'+k,str(getattr(a,k).resolve()))]
 tasks=[('EC6',o/'ec6/verify_firststop_census.py',['--budget',o/'budget','--witnesses',o/'ec6/results','--out',o/'ec6_replay'],[(o/'ec6_replay/Independent_QA.json',o/'ec6/results/Independent_QA.json'),(o/'ec6_replay/complete_firststop_classification.csv',o/'ec6/results/complete_firststop_classification.csv')]),('EC9',o/'ec9/verify_shared_policy.py',['--witness',o/'ec9/results/witness_policy.csv','--bounds',o/'ec9/results/shared_gain_bounds.csv','--out',o/'EC9_QA.json'],[(o/'EC9_QA.json',o/'ec9/results/Independent_QA.json')]),('EC10',o/'ec10/verify_mean_policy.py',['--witness',o/'ec10/final/mean_witness_policy.csv','--bounds',o/'ec10/final/shared_pair_mean_bounds.csv','--out',o/'EC10_QA.json'],[(o/'EC10_QA.json',o/'ec10/final/Independent_QA.json')])]
 def run(task):
  k,p,extra,outputs=task;env=dict(os.environ,PYTHONPATH=str(o/'budget'));env.pop('PYTHONOPTIMIZE',None)
  with (o/(k+'.log')).open('w') as f:subprocess.run([sys.executable,str(p),*common,*map(str,extra)],env=env,stdout=f,stderr=subprocess.STDOUT,check=True)
  for x,y in outputs:assert x.read_bytes()==y.read_bytes(),str(x)
  print(k,'PASS',len(outputs),'byte-identical outputs',flush=True)
  return k,{'status':'PASS','matched_outputs':[x.name for x,y in outputs]}
 with ThreadPoolExecutor(max_workers=a.jobs) as pool:results=dict(pool.map(run,tasks))
 q={'status':'PASS','source_sha256':H,'archives_verified':len(zs),'manifest_rows_verified':n,'replays':results,'scope':'Retained independent EC6 first-stop witness/minimal safety verifier and EC9/EC10 shared-vector feasible-policy verifiers, not whole historical pipeline or independent human review.'};(o/'COMPACT_REPLAY_QA.json').write_text(json.dumps(q,indent=2)+'\n');print(json.dumps(q,indent=2))
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in (*H,'out'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--jobs',type=int,choices=(1,2,3),default=1);main(p.parse_args())
