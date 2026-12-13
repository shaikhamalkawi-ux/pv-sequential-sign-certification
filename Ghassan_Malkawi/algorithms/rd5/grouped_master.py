"""Exact post-primary simplification of compact scenario gate hulls."""
from compact_master import CompactMaster
from bisect import bisect_left
class GroupedMaster(CompactMaster):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs);self.gates={}
    def gate(self,op,*args):
        if any(type(a) is bool and a==(op=='or') for a in args):return op=='or'
        args=tuple(sorted(set(a for a in args if type(a) is not bool)))
        key=(op,args)
        if key not in self.gates:self.gates[key]=super().gate(op,*args)
        return self.gates[key]
    def neg(self,a):
        if type(a) is bool:return not a
        key=('not',(a,))
        if key not in self.gates:self.gates[key]=super().neg(a)
        return self.gates[key]
    def add_scenario(self,sc):
        p=True
        for th,bad,vals in reversed(sc.rows):
            if th==0 or (not bad and p is True) or (bad and p is False):continue
            order=sorted(range(len(vals)),key=lambda i:(vals[i],i));v=[vals[i] for i in order];b=[sc.eligible[i] for i in order];n=len(v)
            groups={}
            for i in range(n):
                k=bisect_left(v,v[i]+th,i+1)
                if k<n:groups.setdefault(k,[]).append(b[i])
            suffix=False;end=n;terms=[]
            for k in sorted(groups,reverse=True):
                suffix=self.gate('or',suffix,*b[k:end]);end=k
                terms.append(self.gate('and',self.gate('or',*groups[k]),suffix))
            B=self.gate('or',*terms)
            p=self.gate('and',B,p) if bad else self.gate('or',self.neg(B),p)
        if p is False:self.add({},1,1)
        elif p is not True:self.add({p:1},1,1)
        self.scenarios.append(sc)
