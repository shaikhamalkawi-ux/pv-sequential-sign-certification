"""Independent fixed-scenario and x=1 positive-cap all-prefix audits."""
from multipanel import *

def raw_group(p,g):
    _,a,b,o,pi=g.name.split('|');o=int(o);pi=int(pi);order=p.orders[o];part=(lambda j:j[0]<600) if pi==0 else (lambda j:j[1]>25)
    F=tuple(sum(w[j]*(p.z[a][j]-p.z[b][j]) for j in p.nodes) for w in p.w)
    D=[];A=[];B=[]
    for h in range(1,len(order)):
        V=order[:h+1];R=set(p.nodes)-set(V)
        D.append(tuple(sum(w[j]*(p.z[a][j]-p.z[b][j]) for j in V) for w in p.w))
        A.append(tuple(tuple(sum((w[j]*p.z[p.names[i]][j] for j in R if not part(j)),Q(0)) for w in p.w) for i in g.eligible))
        B.append(tuple(tuple(sum((w[j]*p.z[p.names[i]][j] for j in R if part(j)),Q(0)) for w in p.w) for i in g.eligible))
    assert (F,tuple(D),tuple(A),tuple(B))==(g.F,g.D,g.A,g.B)
    return F,D,A,B

def roots(*vecs):
    r={Q(0),Q(1)}
    for v in vecs:
        if v[0]!=v[1]:
            x=v[0]/(v[0]-v[1]);
            if 0<=x<=1:r.add(x)
    rr=sorted(r);return r|{(a+b)/2 for a,b in zip(rr,rr[1:])}

def independent_positive(p,gs,mask):
    checks=events=groups=0
    for g in gs:
        F,D,A,B=raw_group(p,g);I=g.selected(mask);groups+=1
        for d,aa,bb in zip(D,A,B):
            if not any(g.bad(affine(d,l),affine(F,l)) for l in roots(F,d)):continue
            L=[plus(aa[i],scale(bb[i],1-g.delta)) for i in I];U=[plus(aa[i],scale(bb[i],1+g.delta)) for i in I];events+=1
            v=[F,d];v.extend(plus(scale(d,sgn),plus(neg(a),b)) for sgn in (-1,1) for a in L for b in U)
            for l in roots(*v):
                f=affine(F,l);dd=affine(d,l);checks+=1
                if not g.bad(dd,f):continue
                # Independent exact direct envelope calculation; no SMT or interval intersection.
                low=max(affine(x,l) for x in L);high=min(affine(x,l) for x in U)
                assert max(Q(0),low-high)>=abs(dd),(p.label,g.name,l,mask)
    return {'groups_reconstructed_raw':groups,'dangerous_prefix_records':events,'exact_event_probes':checks,'all_prefix_safe':True}

def compare_cut(p,gs,master,r):
    """Compare review's sufficient B/E_h clause against exact RD2 scenario circuit."""
    by={g.name:g for g in gs};rows=[];total=0
    for w in r['trace']:
        if w['status']!='UNSAFE':continue
        g=by[w['group']];sc=g.scenario(Q(w['lambda']),Q(w['x']),list(map(Q,w['q'])));m=w['mask'];h,bad=sc.first(m);assert bad
        I=g.selected(m);Bset=set()
        for k,(t,danger,vals) in enumerate(sc.rows[:h]):
            if danger or t==0:continue
            # Choose one pair that blocks each earlier correct nonzero prefix in witness bank.
            a,b=next((i,j) for i,j in combinations(I,2) if abs(vals[i]-vals[j])>=t);Bset.update([sc.eligible[a],sc.eligible[b]])
        t,_,vals=sc.rows[h];E=[(sc.eligible[i],sc.eligible[j]) for i,j in combinations(range(len(vals)),2) if abs(vals[i]-vals[j])>=t]
        Bmask=sum(1<<i for i in Bset);old=0;exact=sc.bad_bits(master.selection,master.full);new=exact.bit_count()
        for bank in master.masks:
            forbids=(bank&Bmask)==Bmask and not any((bank>>i&1) and (bank>>j&1) for i,j in E)
            if forbids:
                assert sc.first(bank)[1];old+=1
            total+=1
        assert old<=new and (m&Bmask)==Bmask and not any((m>>i&1) and (m>>j&1) for i,j in E)
        rows.append({'bank_mask':m,'group':g.name,'first_wrong_prefix':h+1,'review_clause_exclusions':old,'exact_circuit_exclusions':new,'strict_improvement':new>old})
    return {'witnesses':len(rows),'checks':total,'strictly_stronger':sum(x['strict_improvement'] for x in rows),'equal':sum(not x['strict_improvement'] for x in rows),'review_exclusions_repeated':sum(x['review_clause_exclusions'] for x in rows),'rd2_exclusions_repeated':sum(x['exact_circuit_exclusions'] for x in rows),'rows':rows}

class WeightedMaster(ExplicitMaster):
    def __init__(self,M,groups,costs):
        self.M=M;self.costs=costs;self.masks=sorted([m for m in range(1<<M) if m.bit_count()>=4 and all(point_eligible(g,m) for g in groups)],key=lambda m:(sum(costs[i] for i in bits(m)),m.bit_count(),m));self.full=(1<<len(self.masks))-1;self.live=self.full;self.selection=[0]*M
        for j,m in enumerate(self.masks):
            for i in bits(m):self.selection[i]|=1<<j

if __name__=='__main__':
    import argparse
    ap=argparse.ArgumentParser();ap.add_argument('--panels',nargs='+',default=['ESTI14','ESTI24','CFV14','CFV24','CocoaEugene14','Golden14']);args=ap.parse_args();P=panels()
    for n in args.panels:
        p=P[n];a={}
        for cap in ('nominal','G1'):
            gs,_=groups_for(p,Q(0) if cap=='nominal' else CAPS['G1']);r=json.load(open(OUT/f'{n}_{cap}_scenario_0.json'));m=ExplicitMaster(len(p.names),gs,4,len(p.names));z=compare_cut(p,gs,m,r)
            # no material changes to the prior formula; dominance audit only.
            a[cap]={'clause_vs_exact':{k:v for k,v in z.items() if k!='rows'}}
            dump(OUT/f'{n}_{cap}_cut_comparison.json',z)
            if cap=='G1' and r['solution'] is not None:a[cap]['independent_attainment']=independent_positive(p,gs,r['solution'])
            print(n,cap,a[cap],flush=True)
        dump(OUT/f'{n}_review_audit.json',a)
        # General additive cost trial (arbitrary integer units, not financial estimates).
        gs,_=groups_for(p,Q(0));nom=NominalOracle(gs);costs=[1+i%3 for i in range(len(p.names))];wrows=[]
        for method in ('nogood','scenario'):
            nom.cache={};m=WeightedMaster(len(p.names),gs,costs);r,cuts=optimize(m,nom,method);s=r['solution'];r.update({'method':method,'panel':n,'costs':costs,'minimum_cost':None if s is None else sum(costs[i] for i in bits(s)),'solution_names':None if s is None else member(s,p.names)});dump(OUT/f'{n}_weighted_{method}.json',r)
            if method=='scenario':
                audit=independent_cut_audit(p,gs,m,r,cuts);assert r['status']!='UNKNOWN'
                if s is not None:ok,q,gr=direct_nominal_safe(p,gs,s);assert ok;audit.update({'direct_event_probes':q,'groups':gr})
                dump(OUT/f'{n}_weighted_audit.json',audit)
            wrows.append(r); print(n,'weighted',method,{k:r[k] for k in ('status','minimum_cost','size','oracle_calls','solution')},flush=True)
        assert wrows[0]['solution']==wrows[1]['solution'] and wrows[0]['status']==wrows[1]['status']
