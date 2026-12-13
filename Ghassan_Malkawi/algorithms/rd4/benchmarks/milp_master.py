"""Independent direct pair-gap MILP master for RD4.

No call to Scenario.blocked_structure, cut_smt or bad_bits. Every residual
comparison is rational before building a 0/1 mixed-integer linear model.
SciPy/HiGHS numerical optimality/infeasibility is not an exact proof certificate.
"""
from pathlib import Path
import sys, time, math, itertools, warnings
import numpy as np
from scipy.optimize import milp, Bounds, LinearConstraint
from scipy.sparse import csc_array
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'rd2'))
from selector import Q

class MILPMaster:
    def __init__(self,M,groups,minsize,maxsize,timeout_ms=15000):
        self.M=M; self.n=M; self.minsize=minsize; self.maxsize=maxsize
        self.timeout_ms=timeout_ms;self.scenarios=[];self.pairs={};self.rows=[]
        self.last_result=None;self.solve_stats=[];self.lexicographic=False
        self.add({i:1 for i in range(M)},minsize,maxsize)
        self.eligibles=sorted(set(tuple(g.eligible) for g in groups))
        for e in self.eligibles:self.add({i:1 for i in e},2,math.inf)
    def var(self):
        v=self.n;self.n+=1;return v
    def add(self,d,lo=-math.inf,hi=math.inf):
        self.rows.append((d,lo,hi))
    def pairvar(self,i,j):
        key=tuple(sorted((i,j)))
        if key not in self.pairs:
            t=self.var();self.pairs[key]=t
            self.add({t:1,i:-1},hi=0);self.add({t:1,j:-1},hi=0)
            self.add({t:1,i:-1,j:-1},lo=-1)
        return self.pairs[key]
    def add_scenario(self,sc):
        prior=[]
        for threshold,bad,values in sc.rows:
            if threshold==0: # strict acceptance is impossible; B_h=1
                prior.append(True);continue
            edges=[self.pairvar(sc.eligible[i],sc.eligible[j])
                   for i,j in itertools.combinations(range(len(values)),2)
                   if abs(values[i]-values[j])>=threshold]
            if not edges:blocked=False
            else:
                blocked=self.var()
                # Full (strong) OR linearization, no aggregate big-M lower bound.
                for edge in edges:self.add({blocked:1,edge:-1},lo=0)
                self.add({blocked:1,**{e:-1 for e in edges}},hi=0)
            if bad:
                # First wrong acceptance is forbidden: B_h OR any earlier !B_j.
                # Boolean constants are deliberately handled apart from var indices.
                if any(v is False for v in prior) or blocked is True:pass
                else:
                    d={};true_count=0
                    for v in prior:
                        if v is True:true_count+=1
                        else:d[v]=d.get(v,0)-1
                    if blocked is not False:d[blocked]=d.get(blocked,0)+1
                    self.add(d,lo=1-len(prior)+true_count)
            prior.append(blocked)
        self.scenarios.append(sc)
    def exclude(self,mask,scenario=None):
        if scenario is None:
            d={i:-1 if mask>>i&1 else 1 for i in range(self.M)}
            self.add(d,lo=1-mask.bit_count())
        else:
            assert scenario.first(mask)[1]
            self.add_scenario(scenario)
    def matrices(self):
        ii=[];jj=[];vv=[];lo=[];hi=[]
        for r,(d,a,b) in enumerate(self.rows):
            for j,v in d.items():
                if v:ii.append(r);jj.append(j);vv.append(v)
            lo.append(a);hi.append(b)
        A=csc_array((np.array(vv,dtype=float),(np.array(ii,dtype=np.int32),np.array(jj,dtype=np.int32))),shape=(len(self.rows),self.n))
        return A,np.array(lo),np.array(hi)
    def next(self):
        ts=time.perf_counter();A,lo,hi=self.matrices();setup=time.perf_counter()-ts
        c=np.zeros(self.n);c[:self.M]=[(1<<self.M)+(1<<i) for i in range(self.M)] if self.lexicographic else 1
        ts=time.perf_counter()
        # SciPy passes unknown options verbatim to HiGHS. Single thread avoids
        # contention in shared hosts; warning is suppressed but option is logged.
        with warnings.catch_warnings():
            warnings.simplefilter('ignore',RuntimeWarning)
            r=milp(c,integrality=np.ones(self.n),bounds=Bounds(np.zeros(self.n),np.ones(self.n)),constraints=LinearConstraint(A,lo,hi),options={'time_limit':max(0.001,self.timeout_ms/1000-setup),'mip_rel_gap':0.0,'presolve':True,'threads':1,'random_seed':0})
        elapsed=time.perf_counter()-ts
        stats={'status':int(r.status),'message':r.message,'matrix_setup_s':setup,'solver_s':elapsed,'variables':self.n,'constraints':len(self.rows),'nonzeros':A.nnz,'nodes':getattr(r,'mip_node_count',None),'dual_bound':getattr(r,'mip_dual_bound',None),'gap':getattr(r,'mip_gap',None)}
        mask=None
        if r.x is not None:
            # Reject, rather than silently repair, nonintegral or inconsistent output.
            rounded=np.rint(r.x).astype(np.int64)
            if np.max(np.abs(r.x-rounded))>1e-5:raise ArithmeticError('nonintegral output')
            if not np.all((rounded==0)|(rounded==1)):raise ArithmeticError('binary bound violation')
            exact=[]
            for d,l,u in self.rows:
                val=sum(v*int(rounded[i]) for i,v in d.items())
                if val<l or val>u:raise ArithmeticError('integer constraint violation')
            mask=sum(1<<i for i in range(self.M) if rounded[i])
            assert self.minsize<=mask.bit_count()<=self.maxsize
            assert all(sum(mask>>i&1 for i in e)>=2 for e in self.eligibles)
            assert all(not sc.first(mask)[1] for sc in self.scenarios)
        stats['incumbent']=mask;stats['incumbent_size']=None if mask is None else mask.bit_count()
        self.solve_stats.append(stats);self.last_result=stats
        if r.status==0:
            if mask is None:raise ArithmeticError('optimal without incumbent')
            return mask
        if r.status==2:return None
        raise TimeoutError('MILP '+str(r.status)+': '+r.message)
    def close(self):pass
