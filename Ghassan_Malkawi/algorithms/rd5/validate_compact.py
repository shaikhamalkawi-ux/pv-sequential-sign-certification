"""Exhaustive small truth tables for independent direct-pair MILP encoding."""
from pathlib import Path
import sys,random,json,itertools,time
from types import SimpleNamespace
sys.path.insert(0,str(Path(__file__).resolve().parent))
from compact_master import CompactMaster as MILPMaster
from selector import Q
from selector import Scenario
OUT=Path(__file__).resolve().parent/'results'
rng=random.Random(20261208);records=[];total=0;t0=time.perf_counter()
for case in range(18):
    M=3+case%5;scenarios=[]
    for si in range(1+case%3):
        eligible=tuple(range(M))
        rows=tuple((Q(rng.randrange(4)),bool(rng.randrange(2)),tuple(Q(rng.randrange(-2,4)) for _ in eligible)) for h in range(2+case%4))
        scenarios.append(Scenario(eligible,rows,f'test{case}_{si}','0','1',tuple('1' for _ in eligible)))
    m=MILPMaster(M,[SimpleNamespace(eligible=tuple(range(M)))],2,M)
    for sc in scenarios:m.add_scenario(sc)
    nr=len(m.rows);checks=safe=0
    for mask in range(1<<M):
        if mask.bit_count()<2:continue
        for i in range(M):m.add({i:1},mask>>i&1,mask>>i&1)
        ans=m.next();m.rows=m.rows[:nr]
        truth=all(not s.first(mask)[1] for s in scenarios)
        assert (ans is not None)==truth,(case,mask,ans,truth)
        if ans is not None:assert ans==mask
        checks+=1;safe+=truth
    records.append({'case':case,'M':M,'scenarios':len(scenarios),'checks':checks,'safe':safe});total+=checks
out={'seed':20261208,'cases':len(records),'truth_table_checks':total,'all_pass':True,'elapsed_s':time.perf_counter()-t0,'records':records}
(OUT/'compact_truth_validation.json').write_text(json.dumps(out,indent=2)+'\n');print({k:v for k,v in out.items() if k!='records'})

extra=0
e=(0,2,3,5)
for k,rows in enumerate([[(1,True,[0,1,1,0])],[(0,True,[0,0,0,0])],[(1,False,[0,0,0,0]),(1,True,[0,0,0,0])],[(1,True,[0,1,1,0]),(1,False,[0,0,0,0])],[(1,False,[0,1,1,0]),(1,True,[0,0,0,0])]]):
    sc=Scenario(e,tuple((Q(t),bad,tuple(map(Q,v))) for t,bad,v in rows),str(k),'0','1',('1',)*4)
    m=MILPMaster(6,[sc],4,6);m.add_scenario(sc);nr=len(m.rows)
    for mask in range(64):
        if mask.bit_count()<4:continue
        for i in range(6):m.add({i:1},mask>>i&1,mask>>i&1)
        ans=m.next();m.rows=m.rows[:nr];assert (ans is not None)==(not sc.first(mask)[1]);extra+=1
out['extra_checks']=extra
(OUT/'compact_truth_validation.json').write_text(json.dumps(out,indent=2)+'\n');print('extra',extra,flush=True)
