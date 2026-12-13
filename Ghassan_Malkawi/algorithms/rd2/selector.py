"""RD2 witness-guided global bank selection. Exact rational fixed-scenario cuts.
Private research implementation. No monotonic first-stop inference.
"""
from fractions import Fraction as Q
from dataclasses import dataclass
from itertools import combinations
from bisect import bisect_left
import time, json, ctypes as ct, ctypes.util, re

def affine(v,l):return v[0]+(v[1]-v[0])*l

def pair(v):return tuple(map(Q,v))

def bits(mask):
    while mask:
        bit=mask&-mask;yield bit.bit_length()-1;mask-=bit

def OR(args):
    args=list(args);return 'false' if not args else args[0] if len(args)==1 else '(or '+' '.join(args)+')'
def AND(args):
    args=list(args);return 'true' if not args else args[0] if len(args)==1 else '(and '+' '.join(args)+')'
def NOT(s):return '(not '+s+')'
def num(x):
    x=Q(x);a=abs(x.numerator);r=str(a) if x.denominator==1 else f'(/ {a} {x.denominator})';return r if x>=0 else '(- '+r+')'
def lin(v,l):
    a,b=v;return num(a) if a==b else f'(+ {num(a)} (* {num(b-a)} {l}))'

class Z3Session:
    """Minimal SMT-LIB transport to system Z3; no floating-point arithmetic."""
    def __init__(self,ms=5000):
        lib=ctypes_library();self.lib=lib
        cfg=lib.Z3_mk_config();self.ctx=lib.Z3_mk_context(cfg);lib.Z3_del_config(cfg)
        self.call(f'(set-option :timeout {int(ms)}) (set-option :produce-models true) (set-option :random-seed 0)')
    def call(self,s):
        r=self.lib.Z3_eval_smtlib2_string(self.ctx,s.encode()).decode().strip()
        if '(error' in r: raise RuntimeError(r[:500])
        return r
    def close(self):
        if self.ctx:self.lib.Z3_del_context(self.ctx);self.ctx=None
    def __enter__(self):return self
    def __exit__(self,*a):self.close()
_LIB=None
def ctypes_library():
    global _LIB
    if _LIB is None:
        l=ct.CDLL(ctypes.util.find_library('z3') or 'libz3.so.4')
        l.Z3_mk_config.restype=ct.c_void_p
        l.Z3_mk_context.argtypes=[ct.c_void_p];l.Z3_mk_context.restype=ct.c_void_p
        l.Z3_del_config.argtypes=[ct.c_void_p];l.Z3_del_context.argtypes=[ct.c_void_p]
        l.Z3_eval_smtlib2_string.argtypes=[ct.c_void_p,ct.c_char_p];l.Z3_eval_smtlib2_string.restype=ct.c_char_p
        l.Z3_get_full_version.restype=ct.c_char_p;_LIB=l
    return _LIB

def parse_sexpr(s):
    toks=iter(re.findall(r'\(|\)|[^\s()]+',s))
    def parse(t):
        if t!='(':return t
        a=[]
        for t in toks:
            if t==')':return a
            a.append(parse(t))
        raise ValueError('incomplete s-expression')
    return parse(next(toks))
def parse_rat(t):
    if isinstance(t,str):return Q(t)
    if t[0]=='/' and len(t)==3:return parse_rat(t[1])/parse_rat(t[2])
    if t[0]=='-' and len(t)==2:return -parse_rat(t[1])
    raise ValueError('nonrational model value')

@dataclass(frozen=True)
class Group:
    name:str; M:int; eligible:tuple; F:tuple; D:tuple; A:tuple; B:tuple; u:Q; delta:Q; window:tuple; policy:str
    @classmethod
    def from_query(cls,p,universe=None,policy='tie_invalid'):
        names=tuple(p['refs'] if universe is None else universe);inds=tuple(names.index(c) for c in p['refs'])
        if len(inds)!=len(set(inds)) or len(inds)<2:raise ValueError('eligible references')
        g=cls(p['name'],len(names),inds,pair(p['F']),tuple(map(pair,p['D'])),tuple(tuple(map(pair,r)) for r in p['A']),tuple(tuple(map(pair,r)) for r in p['B']),Q(p['u']),Q(p['delta']),pair(p['lambda_bounds']),policy)
        if not (g.u>=1 and 0<=g.delta<1 and 0<=g.window[0]<=g.window[1]<=1):raise ValueError('bounds')
        if not(len(g.D)==len(g.A)==len(g.B)) or any(len(r)!=len(inds) for r in (*g.A,*g.B)):raise ValueError('dimensions')
        return g
    def selected(self,mask):return tuple(i for i,j in enumerate(self.eligible) if mask>>j&1)
    def bad(self,d,f):return d!=0 and (d*f<0 or self.policy=='tie_invalid' and f==0)
    def scenario(self,l,x,q):
        l,x=Q(l),Q(x);q=tuple(map(Q,q))
        if len(q)!=len(self.eligible) or not(self.window[0]<=l<=self.window[1] and 1/self.u<=x<=self.u and all(1-self.delta<=v<=1+self.delta for v in q)):raise ValueError('inadmissible witness')
        f=affine(self.F,l);rows=[]
        for d,aa,bb in zip(self.D,self.A,self.B):
            d=affine(d,l);s=tuple(x*affine(a,l)+v*affine(b,l) for a,b,v in zip(aa,bb,q));rows.append((x*abs(d),self.bad(d,f),s))
        return Scenario(self.eligible,tuple(rows),self.name,str(l),str(x),tuple(map(str,q)))
    def extend(self,mask,l,x,qs):
        I=self.selected(mask);assert len(I)==len(qs)>=2
        full=[Q(1)]*len(self.eligible)
        for i,v in zip(I,qs):full[i]=Q(v)
        return self.scenario(l,x,full)

@dataclass(frozen=True)
class Scenario:
    eligible:tuple; rows:tuple; group:str; lam:str; x:str; q:tuple
    def first(self,mask):
        inds=[i for i,j in enumerate(self.eligible) if mask>>j&1];assert len(inds)>=2
        for h,(g,bad,ss) in enumerate(self.rows):
            v=[ss[i] for i in inds]
            if max(v)-min(v)<g:return h,bad
        return None,False
    def blocked_structure(self):
        """Sorted residuals, threshold suffix starts. Includes equality."""
        for g,bad,ss in self.rows:
            if g==0:yield bad,(),();continue
            order=sorted(range(len(ss)),key=lambda i:(ss[i],i));vals=[ss[i] for i in order]
            starts=tuple(bisect_left(vals,v+g,i+1) for i,v in enumerate(vals))
            yield bad,tuple(self.eligible[i] for i in order),starts
    def cut_smt(self,tag):
        """Linear-size Boolean circuit with suffix-sharing, true iff scenario safe."""
        out=[];future='true'
        for h,(bad,order,starts) in reversed(list(enumerate(self.blocked_structure()))):
            if not order:continue
            suffix=['false']*(len(order)+1)
            for i in reversed(range(len(order))):
                s=f'{tag}_s{h}_{i}';out.append(f'(define-fun {s} () Bool {OR([f"b{order[i]}",suffix[i+1]])})');suffix[i]=s
            b=f'{tag}_b{h}';out.append(f'(define-fun {b} () Bool {OR(AND([f"b{j}",suffix[k]]) for j,k in zip(order,starts) if k<len(order))})')
            f=f'{tag}_f{h}';out.append(f'(define-fun {f} () Bool {AND([b,future]) if bad else OR([NOT(b),future])})');future=f
        return '\n'.join(out+[f'(assert {future})'])
    def bad_bits(self,selection,allbits):
        """Bit-parallel evaluation of the same exact cut on an explicit finite pool."""
        reach=allbits;badbanks=0
        for bad,order,starts in self.blocked_structure():
            if not order:continue
            suffix=[0]*(len(order)+1)
            for i in reversed(range(len(order))):suffix[i]=selection[order[i]]|suffix[i+1]
            blocked=0
            for j,k in zip(order,starts):blocked|=selection[j]&suffix[k]
            if bad:badbanks|=reach&~blocked
            reach&=blocked
            if not reach:break
        return badbanks

def point_eligible(g,mask):return len(g.selected(mask))>=2

def restrict_group(g,mask):
    I=g.selected(mask)
    return Group(g.name,g.M,tuple(g.eligible[i] for i in I),g.F,g.D,tuple(tuple(r[i] for i in I) for r in g.A),tuple(tuple(r[i] for i in I) for r in g.B),g.u,g.delta,g.window,g.policy)

# A separate exact implementation of the RD1 compact/lazy encoding through SMT-LIB.
def lazy_oracle(g,mask,timeout_ms=3000):
    start=time.perf_counter();v=restrict_group(g,mask);n=len(v.eligible);assert n>=2
    L,H=v.window;pts={L,H}
    def root(a):
        if a[0]!=a[1]:
            r=a[0]/(a[0]-a[1]);return r if L<=r<=H else None
    candidates=[]
    for h,d in enumerate(v.D):
        p=sorted(pts|{x for x in [root(v.F),root(d)] if x is not None});p=p+[(a+b)/2 for a,b in zip(p,p[1:])]
        for sign in (-1,1):
            if any(sign*affine(d,l)>0 and v.bad(affine(d,l),affine(v.F,l)) for l in p):candidates.append((h,sign))
    calls=refines=0
    if not candidates:return 'SAFE',None,{'calls':0,'refines':0}
    # Constants eliminated when possible; named exact real expressions.
    l=num(L) if L==H else 'lam';x='1' if v.u==1 else 'x';q=['1' if v.delta==0 else f'q{i}' for i in range(n)]
    dec=[];base=[];vars=[]
    for var,lo,hi in [(l,L,H),(x,1/v.u,v.u),*((a,1-v.delta,1+v.delta) for a in q)]:
        if lo!=hi:dec.append(f'(declare-const {var} Real)');vars.append(var);base.extend([f'(>= {var} {num(lo)})',f'(<= {var} {num(hi)})'])
    F=lin(v.F,l);D=[lin(a,l) for a in v.D]
    def signed(d,s):return d if s==1 else f'(- {d})'
    ss=[]
    for h,(aa,bb) in enumerate(zip(v.A,v.B)):
        row=[]
        for i,(a,b) in enumerate(zip(aa,bb)):
            name=f'r{h}_{i}';dec.append(f'(define-fun {name} () Real (+ (* {x} {lin(a,l)}) (* {q[i]} {lin(b,l)})))');row.append(name)
        ss.append(row)
    try:
        with Z3Session(timeout_ms) as s:
            s.call('(set-logic '+('QF_LRA' if L==H or (v.u==1 and v.delta==0) else 'QF_NRA')+')\n'+'\n'.join(dec+[f'(assert {a})' for a in base]))
            for h,sign in candidates:
                s.call('(push)');d=signed(D[h],sign);f=signed(F,sign);target=f'(* {x} {d})';band=f'band{h}_{sign+1}';rel='<' if v.policy=='strict_opposite' else '<='
                s.call(f'(declare-const {band} Real) (assert (> {d} 0)) (assert ({rel} {f} 0))'+'\n'.join(f'(assert (and (>= {r} {band}) (< {r} (+ {band} {target}))))' for r in ss[h]))
                learned=set()
                while True:
                    rem=int(timeout_ms-1000*(time.perf_counter()-start))
                    if rem<=0:return 'UNKNOWN',None,{'calls':calls,'refines':refines,'reason':'budget'}
                    ans=s.call(f'(set-option :timeout {rem}) (check-sat)');calls+=1
                    if ans=='unsat':break
                    if ans!='sat':return 'UNKNOWN',None,{'calls':calls,'refines':refines,'reason':ans}
                    values={} if not vars else dict(parse_sexpr(s.call('(get-value ('+' '.join(vars)+'))')))
                    def val(t):return parse_rat(values[t]) if t in values else parse_rat(parse_sexpr(t))
                    try:lam,xv,qs=val(l),val(x),[val(a) for a in q]
                    except (ValueError,TypeError):return 'UNKNOWN',None,{'calls':calls,'refines':refines,'reason':'non-rational witness not admitted to cut'}
                    scenario=g.extend(mask,lam,xv,qs);first,bad=scenario.first(mask)
                    if bad:return 'UNSAFE',scenario,{'calls':calls,'refines':refines}
                    assert first is not None and first<h and first not in learned
                    j=first;sep=f'sep{h}_{sign+1}_{j}';pos=f'(* {x} {D[j]})';neg=f'(- {pos})'
                    s.call(f'(declare-const {sep} Real) (assert '+AND([OR(f'(and (>= {r} (+ {sep} {pos})) (>= {r} (+ {sep} {neg})))' for r in ss[j]),OR(f'(<= {r} {sep})' for r in ss[j])])+')')
                    learned.add(j);refines+=1
                s.call('(pop)')
        return 'SAFE',None,{'calls':calls,'refines':refines}
    except RuntimeError as e:return 'UNKNOWN',None,{'calls':calls,'refines':refines,'reason':str(e)}

class ExplicitMaster:
    def __init__(self,M,groups,minsize,maxsize):
        self.M=M;self.masks=[m for k in range(minsize,maxsize+1) for m in sorted(sum(1<<i for i in a) for a in combinations(range(M),k)) if all(point_eligible(g,m) for g in groups)]
        self.full=(1<<len(self.masks))-1;self.live=self.full;self.selection=[0]*M
        for j,m in enumerate(self.masks):
            for i in bits(m):self.selection[i]|=1<<j
    def next(self):return None if not self.live else self.masks[(self.live&-self.live).bit_length()-1]
    def exclude(self,mask,scenario=None):
        b=(1<<self.masks.index(mask)) if scenario is None else scenario.bad_bits(self.selection,self.full)
        assert b&(1<<self.masks.index(mask));removed=(b&self.live).bit_count();self.live&=~b;return removed

class SymbolicMaster:
    """Boolean master; no candidate-mask materialization. Min cardinality by SAT."""
    def __init__(self,M,groups,minsize,maxsize,timeout_ms=5000):
        self.M=M;self.k=minsize;self.maxsize=maxsize;self.s=Z3Session(timeout_ms);self.cuts=0
        self.names=[f'b{i}' for i in range(M)];self.s.call('(set-logic QF_FD) '+' '.join(f'(declare-const {b} Bool)' for b in self.names))
        elig=set(g.eligible for g in groups)
        self.s.call(' '.join(f'(assert ((_ at-least 2) {" ".join(self.names[i] for i in I)}))' for I in elig))
        if minsize>0:self.s.call(f'(assert ((_ at-least {minsize}) '+ ' '.join(self.names)+'))')
    def next(self):
        while self.k<=self.maxsize:
            self.s.call(f'(push) (assert ((_ at-most {self.k}) '+ ' '.join(self.names)+'))');ans=self.s.call('(check-sat)')
            if ans=='sat':
                model=dict(parse_sexpr(self.s.call('(get-value ('+' '.join(self.names)+'))')));m=sum(1<<i for i,b in enumerate(self.names) if model[b]=='true');self.s.call('(pop)');return m
            self.s.call('(pop)')
            if ans!='unsat':raise TimeoutError('master '+ans)
            self.k+=1
        return None
    def exclude(self,mask,scenario=None):
        if scenario is None:self.s.call('(assert '+OR(NOT(b) if mask>>i&1 else b for i,b in enumerate(self.names))+')')
        else:
            assert scenario.first(mask)[1];self.s.call(scenario.cut_smt(f'w{self.cuts}'))
        self.cuts+=1
    def close(self):self.s.close()

def optimize(master,oracle,method='scenario',budget=10000):
    t=time.perf_counter();trace=[];cuts=[];status='UNKNOWN';sol=None
    for it in range(budget):
        try:m=master.next()
        except TimeoutError:break
        if m is None:status='INFEASIBLE';break
        st,sc,detail=oracle(m);row={'mask':m,'size':m.bit_count(),'status':st,'oracle':detail}
        if st=='SAFE':status='OPTIMAL';sol=m;trace.append(row);break
        if st!='UNSAFE':trace.append(row);break
        assert sc is not None and sc.first(m)[1]
        removed=master.exclude(m,sc if method=='scenario' else None);row['removed']=removed
        row.update({'group':sc.group,'lambda':sc.lam,'x':sc.x,'q':sc.q,'first':sc.first(m)[0]});trace.append(row)
        cuts.append(sc)
    return {'status':status,'solution':sol,'size':None if sol is None else sol.bit_count(),'oracle_calls':len(trace),'cuts':len(cuts),'elapsed_s':time.perf_counter()-t,'trace':trace},cuts
