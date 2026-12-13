"""Exact Boolean circuit linearization; numerical solver status remains conditional."""
from pathlib import Path
import sys,time,warnings
import numpy as np
from scipy.optimize import milp,Bounds,LinearConstraint
from bisect import bisect_left
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'rd4/benchmarks'),str(ROOT/'rd2')]
from milp_master import MILPMaster
class CompactMaster(MILPMaster):
    def gate(self,op,*args):
        if any(type(a) is bool and a==(op=='or') for a in args):return op=='or'
        args=list(dict.fromkeys(a for a in args if type(a) is not bool))
        if not args:return op=='and'
        if len(args)==1:return args[0]
        t=self.var()
        if op=='or':
            for a in args:self.add({t:1,a:-1},lo=0)
            self.add({t:1,**{a:-1 for a in args}},hi=0)
        else:
            for a in args:self.add({t:1,a:-1},hi=0)
            self.add({t:1,**{a:-1 for a in args}},lo=1-len(args))
        return t
    def neg(self,a):
        if type(a) is bool:return not a
        t=self.var();self.add({t:1,a:1},1,1);return t
    def add_scenario(self,sc):
        p=True
        for th,bad,vals in reversed(sc.rows):
            if th==0:continue
            order=sorted(range(len(vals)),key=lambda i:(vals[i],i));v=[vals[i] for i in order];b=[sc.eligible[i] for i in order];n=len(v)
            suf=[False]*(n+1)
            for i in reversed(range(n)):suf[i]=self.gate('or',b[i],suf[i+1])
            B=self.gate('or',*(self.gate('and',b[i],suf[bisect_left(v,v[i]+th,i+1)]) for i in range(n)))
            p=self.gate('and',B,p) if bad else self.gate('or',self.neg(B),p)
        if p is False:self.add({},1,1)
        elif p is not True:self.add({p:1},1,1)
        self.scenarios.append(sc)
    def next(self):
        ts=time.perf_counter();A,lo,hi=self.matrices();setup=time.perf_counter()-ts
        c=np.zeros(self.n);c[:self.M]=[(1<<self.M)+(1<<i) for i in range(self.M)] if self.lexicographic else 1
        integ=np.zeros(self.n);integ[:self.M]=1
        ts=time.perf_counter()
        with warnings.catch_warnings():
            warnings.simplefilter('ignore',RuntimeWarning)
            r=milp(c,integrality=integ,bounds=Bounds(np.zeros(self.n),np.ones(self.n)),constraints=LinearConstraint(A,lo,hi),options={'time_limit':max(.001,self.timeout_ms/1000-setup),'mip_rel_gap':0.,'presolve':True,'threads':1,'random_seed':0})
        elapsed=time.perf_counter()-ts
        stats={'status':int(r.status),'message':r.message,'matrix_setup_s':setup,'solver_s':elapsed,'variables':self.n,'integer_variables':self.M,'constraints':len(self.rows),'nonzeros':int(A.nnz),'nodes':getattr(r,'mip_node_count',None),'dual_bound':getattr(r,'mip_dual_bound',None),'gap':getattr(r,'mip_gap',None)};mask=None
        if r.x is not None:
            rounded=np.rint(r.x).astype(np.int64)
            if np.max(np.abs(r.x-rounded))>1e-5 or not np.all((rounded==0)|(rounded==1)):raise ArithmeticError('nonintegral gate output')
            for d,l,u in self.rows:
                val=sum(v*int(rounded[i]) for i,v in d.items())
                if not l<=val<=u:raise ArithmeticError('exact integer row violation')
            mask=sum(1<<i for i in range(self.M) if rounded[i]);assert self.minsize<=mask.bit_count()<=self.maxsize
            assert all(sum(mask>>i&1 for i in e)>=2 for e in self.eligibles)
            assert all(not sc.first(mask)[1] for sc in self.scenarios)
        stats.update(incumbent=mask,incumbent_size=None if mask is None else mask.bit_count())
        self.solve_stats.append(stats);self.last_result=stats
        if r.status==0:
            if mask is None:raise ArithmeticError('optimal without checked incumbent')
            return mask
        if r.status==2:return None
        raise TimeoutError('MILP '+str(r.status)+': '+r.message)
