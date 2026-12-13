"""Cold finite-panel comparison under original RD2 contract. Private; no raw exports."""
from pathlib import Path
import sys, json, csv, time, argparse, math, random, hashlib, collections
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'rd2'),str(ROOT/'research'),str(ROOT/'prior_archives/Scientific_Budget_Audit_RETAINED')]
from selector import *
from benchmark import groups_for as inherited_groups_for,LocalCertificate,validate_cuts,positive,intersect,plus,scale
from data_adapter import Panel,CAPS
import locked_source_loader as src
from interval_engine import union,subtract
OUT=ROOT/'rd3/results'; OUT.mkdir(exist_ok=True)
DOM=(Q(0),Q(1),True,True)
def dump(p,x): p.write_text(json.dumps(x,indent=2,sort_keys=True)+'\n')
def member(mask,ns): return [n for i,n in enumerate(ns) if mask>>i&1]
def panels():
    I=ROOT/'source/c05/inputs'; a=argparse.Namespace(power=I/'gate05_replay.py',weights=I/'ESTI24_MEASURED_CLIMATE_WEIGHTS.csv',nrel=I/'CharacterDataForPVModels 9-26-14.xlsx',sandia=I/'Sandia_PV_Module_P-Matrix-and-TempCo-Data_2019.xlsx')
    src.admit(a); ws,E,C,N,n14,miss=src.load(a)
    r={}
    for name,data,nodes in [('ESTI14',E,n14),('ESTI24',E,set(ws)),('CFV14',C,n14),('CFV24',C,set(ws)),('CocoaEugene14',N['Cocoa/Eugene'],n14),('Golden14',N['Golden'],n14)]:
        w,o=src.weights(ws,nodes); assert all(src.STC in oo and set(oo)<=set(nodes) for oo in o)
        r[name]=Panel(tuple(data),tuple(sorted(nodes)),{m:{n:v[n]/v[src.STC] for n in nodes} for m,v in data.items()},tuple(w),tuple(tuple(x) for x in o),src.HASHES.copy(),name)
    return r

def groups_for(panel,delta):
    # All unvisited support nodes, including a historically omitted zero-endpoint
    # node whose interpolated weight can be positive. This is Eq.(2)-(4), not
    # an alteration to the inherited order.
    names=panel.names; gs=[]; by={};terms=[{m:{j:w[j]*panel.z[m][j] for j in panel.nodes} for m in names} for w in panel.w]
    total={m:tuple(sum(t[m].values()) for t in terms) for m in names}
    for o,order in enumerate(panel.orders):
        for part in ((0,1) if delta else (0,)):
            partB=(lambda j:j[0]<600) if part==0 else (lambda j:j[1]>25)
            parts=[]
            for h in range(1,len(order)):
                rem=set(panel.nodes)-set(order[:h+1]); AA={m:tuple(sum((t[m][j] for j in rem if not partB(j)),Q(0)) for t in terms) for m in names};BB={m:tuple(sum((t[m][j] for j in rem if partB(j)),Q(0)) for t in terms) for m in names};parts.append((AA,BB))
            for a,b in combinations(names,2):
                F=plus(total[a],scale(total[b],-1));I=tuple(i for i,m in enumerate(names) if m not in (a,b));D=[];A=[];B=[]
                for AA,BB in parts:
                    D.append(plus(F,plus(neg(plus(AA[a],BB[a])),plus(AA[b],BB[b]))));A.append(tuple(AA[names[i]] for i in I));B.append(tuple(BB[names[i]] for i in I))
                g=Group(f'{panel.label}|{a}|{b}|{o}|{part}',len(names),I,F,tuple(D),tuple(A),tuple(B),Q(1),delta,(Q(0),Q(1)),'tie_invalid');gs.append(g);by[(a,b,o,part)]=g
    # Keep same held-pair/order/partition ordering as RD2.
    gs=[by[a,b,o,part] for a,b in combinations(names,2) for o in (0,1) for part in ((0,1) if delta else (0,))]
    if len(panel.nodes)==14:
        inherited,_=inherited_groups_for(panel,delta);assert gs==inherited
    return gs,by

def neg(v): return scale(v,-1)
class NominalOracle:
    """All acceptance intervals exact; subtract union of prior accepted intervals."""
    def __init__(self,gs):
        self.groups=gs; self.cache={}; self.records=[]
        for ix,g in enumerate(gs):
            rows=[];last=-1
            for h,(d,A,B) in enumerate(zip(g.D,g.A,g.B)):
                ss=[plus(a,b) for a,b in zip(A,B)]; rr=[]
                for sign in (-1,1):
                    G=scale(d,sign);dom=intersect((*g.window,True,True),positive(G));bad=intersect(dom,positive(scale(g.F,-sign),g.policy=='strict_opposite'))
                    if dom is None:continue
                    if bad is not None:last=h
                    cond={(i,j):intersect(positive(plus(G,plus(ss[i],neg(ss[j])))),positive(plus(G,plus(ss[j],neg(ss[i]))))) for i,j in combinations(range(len(ss)),2)}
                    rr.append((dom,bad,cond))
                rows.append(rr)
            if last>=0:self.records.append((ix,rows[:last+1]))
    def test_group(self,ix,rows,mask):
        g=self.groups[ix];I=g.selected(mask);key=(ix,I)
        if key in self.cache:return self.cache[key]
        prev=[]
        for h,rr in enumerate(rows):
            new=[]
            for dom,bad,cond in rr:
                for i,j in combinations(I,2):
                    dom=intersect(dom,cond[i,j]);
                    if dom is None:break
                if dom is None:continue
                if bad is not None:
                    w=intersect(dom,bad); remaining=subtract([w],prev) if w is not None else []
                    if remaining:
                        a,b,ac,bc=remaining[0];l=(a+b)/2;sc=g.scenario(l,1,[1]*len(g.eligible));assert sc.first(mask)==(h,True),(g.name,h,mask,l,remaining)
                        self.cache[key]=sc;return sc
                new.append(dom)
            prev=union(prev+new)
        self.cache[key]=None;return None
    def __call__(self,mask):
        for ix,rows in self.records:
            sc=self.test_group(ix,rows,mask)
            if sc is not None:return 'UNSAFE',sc,{'complete_rational_interval_oracle':True}
        return 'SAFE',None,{'complete_rational_interval_oracle':True}

def direct_raw(p,g,sc,mask):
    # Use original per-node normalized source instead of precomputed coefficient rows.
    _,a,b,o,part=g.name.split('|');o=int(o);part=int(part);lam=Q(sc.lam);x=Q(sc.x);q={p.names[i]:Q(v) for i,v in zip(g.eligible,sc.q)}
    assert 0<=lam<=1 and 1/g.u<=x<=g.u and all(1-g.delta<=v<=1+g.delta for v in q.values())
    w={j:(1-lam)*p.w[0][j]+lam*p.w[1][j] for j in p.nodes};order=p.orders[o];eligible=[m for m in member(mask,p.names) if m not in [a,b]];F=sum(w[j]*(p.z[a][j]-p.z[b][j]) for j in p.nodes)
    isB=(lambda j:j[0]<600) if part==0 else (lambda j:j[1]>25)
    for h in range(1,len(order)):
        D=sum(w[j]*(p.z[a][j]-p.z[b][j]) for j in order[:h+1]);rs=[sum(w[j]*p.z[c][j]*(q[c] if isB(j) else x) for j in set(p.nodes)-set(order[:h+1])) for c in eligible]
        if x*abs(D)>max(rs)-min(rs):return h-1,D*F<=0
    return None,False

def direct_nominal_safe(p,gs,mask):
    # Independent finite root partition with direct integer range replay on selected refs.
    checks=0;group_count=0
    for g in gs:
        I=g.selected(mask);roots={g.window[0],g.window[1]};
        def add(v):
            if v[0]!=v[1]:
                r=v[0]/(v[0]-v[1]);
                if g.window[0]<=r<=g.window[1]:roots.add(r)
        add(g.F);ss=[]
        for d,A,B in zip(g.D,g.A,g.B):
            add(d);s=[plus(A[i],B[i]) for i in I];ss.append(s)
            for a,b in combinations(s,2):
                for sign in (-1,1):add(plus(d,scale(plus(a,neg(b)),sign)))
        cuts=sorted(roots);probes=set(cuts)|{(a+b)/2 for a,b in zip(cuts,cuts[1:])};group_count+=1
        for l in probes:
            f=affine(g.F,l);checks+=1
            for d,s in zip(g.D,ss):
                d=affine(d,l);rr=[affine(r,l) for r in s]
                if abs(d)>max(rr)-min(rr):
                    if d*f<=0:return False,checks,group_count
                    break
    return True,checks,group_count

def independent_cut_audit(p,gs,master,r,cuts):
    by={g.name:g for g in gs};replays=0;comparisons=0;coverage=0
    # Validate every excluded mask vs direct range using RD2 separate integer implementation.
    comparisons=validate_cuts(cuts,master)
    for sc,row in zip(cuts,[t for t in r['trace'] if t['status']=='UNSAFE']):
        assert sc.first(row['mask'])[1];assert direct_raw(p,by[sc.group],sc,row['mask'])==sc.first(row['mask']);replays+=1
        coverage|=sc.bad_bits(master.selection,master.full)
    target=r['solution'];lower=(1<<master.masks.index(target))-1 if target is not None else master.full
    assert coverage&lower==lower or r['status']=='UNKNOWN', (p.label,r['status'],(lower&~coverage).bit_count())
    return {'independent_cut_bank_comparisons':comparisons,'raw_wrong_first_replays':replays,'covered_lower_priority_masks':(coverage&lower).bit_count(),'required_lower_priority_masks':lower.bit_count(),'all_required_covered':coverage&lower==lower}

def run(p,cap,repeats=1):
    delta=Q(0) if cap=='nominal' else CAPS['G1'];print('START',p.label,cap,flush=True);start=time.perf_counter();gs,_=groups_for(p,delta);base=NominalOracle(gs) if cap=='nominal' else LocalCertificate(gs);setup=time.perf_counter()-start
    results=[]
    for trial in range(repeats):
        for meth in (['nogood','scenario'] if trial%2==0 else ['scenario','nogood']):
            t=time.perf_counter();m=ExplicitMaster(len(p.names),gs,4,len(p.names));mt=time.perf_counter()-t
            if cap=='nominal':base.cache={};oracle=base
            else:oracle=base.cold_oracle
            r,cuts=optimize(m,oracle,meth);r.update({'panel':p.label,'cap':cap,'method':meth,'trial':trial,'setup_s':setup,'master_setup_s':mt,'eligible_masks':len(m.masks),'solution_names':None if r['solution'] is None else member(r['solution'],p.names)})
            dump(OUT/f'{p.label}_{cap}_{meth}_{trial}.json',r);print(meth,trial,{k:r[k] for k in ('status','solution','size','oracle_calls','elapsed_s')},flush=True)
            if trial==0 and meth=='scenario':
                a=independent_cut_audit(p,gs,m,r,cuts);sol=r['solution']
                if sol is not None:
                    if cap=='nominal':safe,n,gg=direct_nominal_safe(p,gs,sol);assert safe;a.update({'attainment':'independent exact nominal event sweep','safe':safe,'direct_event_probes':n,'groups':gg})
                    else:
                        safe=base.safe(sol);a.update({'attainment':'exact local all-prefix test' if safe else 'solver-backed first-stop only','safe_local':safe})
                dump(OUT/f'{p.label}_{cap}_audit.json',a);print('audit',a,flush=True)
            results.append({k:v for k,v in r.items() if k!='trace'})
    # compare identical objective/status. Unknown is not proof.
    a,b=results[:2];assert a['status']==b['status'] and a['size']==b['size'] and a['solution']==b['solution'],(a,b)
    dump(OUT/f'{p.label}_{cap}_summary.json',results)
    return results
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--panels',nargs='+',default=['ESTI14','ESTI24','CFV14','CFV24','CocoaEugene14','Golden14']);ap.add_argument('--caps',nargs='+',default=['nominal','G1']);ap.add_argument('--repeats',type=int,default=1);args=ap.parse_args();P=panels()
    for n in args.panels:
        for cap in args.caps:run(P[n],cap,args.repeats)
