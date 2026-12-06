#!/usr/bin/env python3
"""Exact continuum first-stop audit, zero gains u=1, delta=0. Internal derived-only."""
import argparse,csv,itertools,json,time,math
from collections import defaultdict,Counter
from fractions import Fraction as Q
from pathlib import Path
import locked_source_loader as src
Z=Q(0); O=Q(1); DOMAIN=(Z,O,True,True)
def valid(x):return x is not None and (x[0]<x[1] or (x[0]==x[1] and x[2] and x[3]))
def inter(a,b):
 if a is None or b is None:return None
 l=max(a[0],b[0]);r=min(a[1],b[1]);c=(a[2] if l==a[0] else True) and (b[2] if l==b[0] else True);d=(a[3] if r==a[1] else True) and (b[3] if r==b[1] else True)
 x=(l,r,c,d);return x if valid(x) else None
def union(xs):
 out=[]
 for x in sorted((x for x in xs if valid(x)),key=lambda x:(x[0],not x[2],x[1],not x[3])):
  if not out:out.append(x);continue
  a,b,c,d=out[-1];l,r,lc,rc=x
  if l<b or (l==b and (d or lc)):out[-1]=(a,max(b,r),c or (a==l and lc),rc if r>b else d if b>r else d or rc)
  else:out.append(x)
 return out
def subtract(xs,ys):
 out=list(xs)
 for y in ys:
  nxt=[]
  for a in out:
   x=inter(a,y)
   if x is None:nxt.append(a);continue
   l,r,lc,rc=x
   for v in [(a[0],l,a[2],not lc),(r,a[1],not rc,a[3])]:
    v=inter(v,a)
    if valid(v):nxt.append(v)
  out=nxt
  if not out:break
 return out
def affine(a,b,weak=False):
 if a==b:return DOMAIN if a>0 or weak and a==0 else None
 r=-a/(b-a)
 if b>a:
  if r<0:return DOMAIN
  if r>1:return None
  x=(r,O,weak,True)
 else:
  if r>1:return DOMAIN
  if r<0:return None
  x=(Z,r,True,weak)
 return x if valid(x) else None
def contains(xs,t):return any((l<t or l==t and lc) and (t<r or t==r and rc) for l,r,lc,rc in xs)
def evalv(x,t):return x[0]+(x[1]-x[0])*t
def length(xs):return sum((b-a for a,b,_,_ in xs),Z)
def serialize(xs):return [[str(a),str(b),c,d] for a,b,c,d in xs]
def accept_pair(D,Ri,Rj,s):return inter(affine(s*D[0]-Ri[0]+Rj[0],s*D[1]-Ri[1]+Rj[1]),affine(s*D[0]+Ri[0]-Rj[0],s*D[1]+Ri[1]-Rj[1]))
def atlas(ws,panel,nodes):
 names=list(panel);M=len(names);records,orders=src.prepare(ws,panel,nodes);index={m:i for i,m in enumerate(names)};groups=defaultdict(list)
 for a,b,o,h,F,D,C,rs in records:groups[(a,b,o)].append((h,F,D,C,rs))
 banks=[b for b in range(1<<M) if b.bit_count()>=4];bad=[defaultdict(list),defaultdict(list)];apbad=[defaultdict(list),defaultdict(list)];witness={};stats=Counter()
 for (a,b,o),rr in groups.items():
  rr.sort();C=rr[0][3];n=len(C);local=[i for i in range(1<<n) if i.bit_count()>=2];bits=[1<<index[x] for x in C];exp={s:sum(bits[i] for i in range(n) if s>>i&1) for s in local};ab=[0,1<<index[a],1<<index[b],(1<<index[a])|(1<<index[b])]
  danger=[h for h,F,D,C,rs in rr if any(inter(affine(D[0]*s,D[1]*s),affine(-F[0]*s,-F[1]*s,True)) is not None for s in (1,-1))]
  if not danger:continue
  stats['held_order_with_danger']+=1;previous={s:[] for s in local};localbad=[defaultdict(list),defaultdict(list)];localap=[defaultdict(list),defaultdict(list)]
  for h,F,D,C,rs in rr:
   if h>max(danger):break
   stats['prefix_processed']+=1
   for sign in (1,-1):
    if affine(sign*D[0],sign*D[1]) is None:continue
    pair={(i,j):accept_pair(D,rs[C[i]],rs[C[j]],sign) for i in range(n) for j in range(i+1,n)};acc={}
    for mask in local:
     i=mask.bit_length()-1;base=mask^(1<<i)
     if base.bit_count()==1:v=pair[(base.bit_length()-1,i)]
     else:
      v=acc[base]
      if v is not None:
       for j in range(i):
        if (base>>j)&1:
         v=inter(v,pair[(j,i)])
         if v is None:break
     acc[mask]=v
    targets=[affine(-sign*F[0],-sign*F[1],weak) for weak in (False,True)]
    for mask,v in acc.items():
     if v is None:continue
     stats['nonempty_acceptance_intervals']+=1
     for k,target in enumerate(targets):
      w=inter(v,target)
      if w is None:continue
      localap[k][mask].append(w);newly=subtract([w],previous[mask]);localbad[k][mask].extend(newly)
      if newly:
       stats['wrong_first_interval_records']+=len(newly)
       for extra in ab:
        bank=exp[mask]|extra
        if bank.bit_count()>=4 and (k,bank) not in witness:
         iv=newly[0];witness[k,bank]=(a,b,o,h,(iv[0]+iv[1])/2,sign)
     previous[mask]=union(previous[mask]+[v])
  for k in range(2):
   for source,dest in [(localbad[k],bad[k]),(localap[k],apbad[k])]:
    for mask,ivs in source.items():
     if not ivs:continue
     uv=union(ivs)
     for extra in ab:
      bank=exp[mask]|extra
      if bank.bit_count()>=4:dest[bank].extend(uv)
 for k in range(2):
  for b in banks:
   bad[k][b]=union(bad[k][b]);apbad[k][b]=union(apbad[k][b]);assert not subtract(bad[k][b],apbad[k][b]);assert bool(bad[k][b])==((k,b) in witness)
 # Independent direct raw-power first-stop replay for each unsafe bank.
 wv,orders=src.weights(ws,nodes);z={m:{j:panel[m][j]/panel[m][src.STC] for j in nodes} for m in names}
 def replay(bank,a,b,o,t):
  w={j:wv[0][j]+(wv[1][j]-wv[0][j])*t for j in nodes};cal=[m for i,m in enumerate(names) if bank>>i&1 and m not in (a,b)];F=sum(w[j]*(z[a][j]-z[b][j]) for j in nodes);vis={src.STC}
  for h,node in enumerate(orders[o][1:],1):
   vis.add(node);D=sum(w[j]*(z[a][j]-z[b][j]) for j in vis);rem=set(nodes)-vis;vals=[sum(w[j]*z[m][j] for j in rem) for m in cal];g=max(vals)-min(vals)
   if abs(D)>g:return h,F,D,g
  return None,F,Z,Z
 witness_out=[]
 for (k,bank),(a,b,o,h,t,s) in witness.items():
  hh,F,D,g=replay(bank,a,b,o,t);assert hh==h and D*s>0 and (D*F<0 or (k==1 and F==0));assert contains(bad[k][bank],t)
  witness_out.append({'tie_invalid':bool(k),'bank_mask':bank,'held_a':a,'held_b':b,'order':o,'lambda':str(t),'first_prefix':h,'reference':str(F),'partial':str(D),'range':str(g)})
 # Independent direct range check for every bank at five fixed rational probes.
 for t in [Z,Q(1,4),Q(1,2),Q(3,4),O]:
  wrong=[set(),set()];allwrong=[set(),set()]
  for (a,b,o),rr in groups.items():
   C=rr[0][3];n=len(C);local=[s for s in range(1<<n) if s.bit_count()>=2];bits=[1<<index[x] for x in C];exp={s:sum(bits[i] for i in range(n) if s>>i&1) for s in local};ab=[0,1<<index[a],1<<index[b],(1<<index[a])|(1<<index[b])];F=evalv(rr[0][1],t);already=set()
   for h,_,D,_,rs in sorted(rr):
    d=evalv(D,t)
    if d==0:continue
    vals=[evalv(rs[c],t) for c in C];den=math.lcm(d.denominator,*(x.denominator for x in vals));d=d.numerator*(den//d.denominator);vals=[x.numerator*(den//x.denominator) for x in vals];low={};high={}
    for s in range(1,1<<n):
     i=s.bit_length()-1;base=s^(1<<i);low[s]=min(low[base],vals[i]) if base else vals[i];high[s]=max(high[base],vals[i]) if base else vals[i]
    ks=[k for k in (0,1) if d*F<0 or (k==1 and F==0)]
    for s in local:
     if abs(d)<=high[s]-low[s]:continue
     if ks:
      for e in ab:
       bmask=exp[s]|e
       if bmask.bit_count()<4:continue
       for k in ks:
        allwrong[k].add(bmask)
        if s not in already:wrong[k].add(bmask)
     already.add(s)
  for k in (0,1):
   assert wrong[k]=={b for b in banks if contains(bad[k][b],t)};assert allwrong[k]=={b for b in banks if contains(apbad[k][b],t)};stats['independent_bank_probe_checks']+=2*len(banks)
 out={'modules':M,'nodes':len(nodes),'bank_count':len(banks),'orders':[[list(j) for j in o] for o in orders],'names':names,'qa':dict(stats),'first_stop_witnesses':len(witness_out),'conventions':[]};rows=[]
 for k in (0,1):
  detail={'tie_invalid':bool(k)}
  for typ,sets in [('first_stop',bad[k]),('all_prefix',apbad[k])]:
   safe={b:subtract([DOMAIN],sets[b]) for b in banks};fixed=[b for b in banks if not sets[b]];cover=union([iv for b in banks for iv in safe[b]]);uncovered=subtract([DOMAIN],cover);sizes={}
   for size in range(4,M+1):
    bs=[b for b in banks if b.bit_count()<=size];cv=union([iv for b in bs for iv in safe[b]]);sizes[str(size)]={'fixed_count':sum(1 for b in bs if not sets[b]),'adaptive_coverage_percent':100*float(length(cv)),'uncovered':serialize(subtract([DOMAIN],cv))}
   detail[typ]={'min_fixed':min((b.bit_count() for b in fixed),default=None),'min_uniform_adaptive':next((int(s) for s,v in sizes.items() if not v['uncovered']),None),'coverage_percent':100*float(length(cover)),'uncovered':serialize(uncovered),'sizes':sizes,'full_bank_bad_percent':100*float(length(sets[(1<<M)-1])),'full_bank_bad_intervals':serialize(sets[(1<<M)-1])}
   for b in banks:rows.append({'tie_invalid':bool(k),'criterion':typ,'bank_mask':b,'size':b.bit_count(),'bank':'|'.join(m for i,m in enumerate(names) if b>>i&1),'bad_intervals':json.dumps(serialize(sets[b]),separators=(',',':')),'bad_length_percent':100*float(length(sets[b]))})
  out['conventions'].append(detail)
 return out,rows,witness_out

def main():
 p=argparse.ArgumentParser();p.add_argument('--power',type=Path,required=True);p.add_argument('--weights',type=Path,required=True);p.add_argument('--nrel',type=Path,required=True);p.add_argument('--sandia',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--panels',nargs='+',default=['CFV14','CFV24','NREL_Cocoa_Eugene14','NREL_Golden14_full']);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);src.admit(a);ws,esti,cfv,nrel,n14,missing=src.load(a);pool={'CFV14':(cfv,n14),'CFV24':(cfv,set(ws)),'NREL_Cocoa_Eugene14':(nrel['Cocoa/Eugene'],n14),'NREL_Golden14_full':(nrel['Golden'],n14),'ESTI14':(esti,n14)};res={}
 for name in a.panels:
  print('START',name,flush=True);t=time.monotonic();r,rows,w=atlas(ws,*pool[name]);res[name]=r
  for suffix,data in [('banks',rows),('witnesses',w)]:
   with (a.out/f'{name}_{suffix}.csv').open('w',newline='') as f:
    if data:wr=csv.DictWriter(f,fieldnames=list(data[0]));wr.writeheader();wr.writerows(data)
  (a.out/'summary.json').write_text(json.dumps(res,indent=2,sort_keys=True)+'\n');print(name,round(time.monotonic()-t,1),[(d['tie_invalid'],[(v,d[v]['min_fixed'],d[v]['min_uniform_adaptive'],d[v]['coverage_percent']) for v in ['first_stop','all_prefix']]) for d in r['conventions']],r['qa'],flush=True)
if __name__=='__main__':main()
