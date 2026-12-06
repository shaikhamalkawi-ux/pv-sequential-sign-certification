#!/usr/bin/env python3
"""Source-free independent reaggregation of the archived EC10 decision ledgers.
Does not authenticate physical measurements or reprove the archived witness inequalities.
"""
import argparse,csv,hashlib,io,itertools,json,sys,zipfile
from collections import defaultdict,Counter
from fractions import Fraction as Q
from pathlib import Path
if hasattr(sys,'set_int_max_str_digits'):sys.set_int_max_str_digits(0)
ROOT=Path(__file__).resolve().parent
CAPS=('R1','G1');INVENTORY=range(4,13);DEADLINES=range(2,15)
def sha(b):return hashlib.sha256(b).hexdigest()
def ck(b,msg):
 if not b:raise ValueError(msg)
def read(z,n):return list(csv.DictReader(io.StringIO(z.read(n).decode('utf-8-sig'))))
def key(r):return r['cap'],int(r.get('mask') or r.get('bank_mask'))
def verify_archives():
 idx=json.loads((ROOT/'archive_index.json').read_text());zs={};n=0
 for name,rec in idx.items():
  p=ROOT/'archives'/name;ck(sha(p.read_bytes())==rec['sha256'],name);z=zipfile.ZipFile(p);ck(z.testzip() is None,name+' CRC');zs[name]=z
  ls=z.read('SHA256SUMS.txt').decode().splitlines();ls=[l for l in ls if l.strip()];ck(len(ls)==rec['manifest_rows'],name+' count')
  for line in ls:
   h,f=line.split(maxsplit=1);f=f.lstrip('*').removeprefix('./');ck(sha(z.read(f))==h,name+'/'+f);n+=1
 return zs,n

def main(out):
 ck(__debug__,'Do not use optimized Python');zs,manifest_n=verify_archives();q={'archive_count':len(zs),'archive_manifest_rows':manifest_n}
 S=zs['FirstStop_Census_Audit.zip'];B=zs['Scientific_Budget_Audit_RETAINED.zip'];O=zs['OperationalDecisionCompanion.zip'];H=zs['Timing_Domain_Audit.zip'];C=zs['Robust_Campaign_Audit.zip'];G=zs['Shared_Gain_Campaign_Audit.zip'];M=zs['Shared_Pair_Mean_Audit.zip']
 cls=read(S,'results/complete_firststop_classification.csv');U={m for m in range(4096) if m.bit_count()>=4};ck(len(cls)==2*len(U)==7594,'classification count')
 safe={};mins={};names={};witness_count=0
 for cap in CAPS:
  rr=[r for r in cls if r['cap']==cap];ck(len(rr)==len(U) and {int(r['bank_mask']) for r in rr}==U,cap+' mask universe');ck(all(r['first_stop_safe']==r['allprefix_safe'] for r in rr),cap+' equality')
  safe[cap]={int(r['bank_mask']) for r in rr if r['first_stop_safe']=='True'}
  old=[r for r in read(B,f'results/{cap}_census.csv') if r['window']=='full'];ck(len(old)==3797 and {int(r['bank_mask']) for r in old if r['allprefix_safe']=='True'}==safe[cap],cap+' prior census')
  mins[cap]=sorted(m for m in safe[cap] if not any(s!=m and s&m==s for s in safe[cap]));ck(all((m in safe[cap])==any(m&s==s for s in mins[cap]) for m in U),cap+' upward closure')
  for r in rr:
   m=int(r['bank_mask']);ck(m.bit_count()==int(r['size'])==len(r['bank'].split('|')),'identity count');names[cap,m]=r['bank']
  ws=json.loads(S.read(f'results/{cap}_witnesses.json'));ck(len(ws)==len(U-safe[cap]) and {x['bank_mask'] for x in ws}==U-safe[cap],cap+' witness coverage')
  for w in ws:
   ck(w['cap']==cap and 0<=Q(w['lambda'])<=1 and Q(w['D'])*Q(w['F'])<0 and abs(Q(w['D']))>Q(w['range']) and not w['tie_only'],'archived witness scalar consistency');witness_count+=1
 ck(safe['G1']<=safe['R1'],'nested safety');q.update(safe_counts={c:len(safe[c]) for c in CAPS},minimal_counts={c:len(mins[c]) for c in CAPS},mask_rows=len(cls),archived_witness_scalar_checks=witness_count)
 # Independently integrate the 13 deadline CDF values by the survival-sum identity.
 rows=read(B,'r11r11/exact_minimal_bank_deadlines.csv');a=defaultdict(dict)
 for r in rows:
  k=key(r);d=int(r['budget']);ck(d not in a[k],'duplicate deadline');v=Q(r['lower_exact']);ck(0<=v==Q(r['upper_exact'])<=1,'deadline equality');a[k][d]=v
 ck(set(a)=={(c,m) for c in CAPS for m in mins[c]},'deadline minima');means={}
 for k,v in a.items():
  ck(set(v)==set(DEADLINES) and all(v[d]<=v[d+1] for d in range(2,14)) and v[14]==1,'CDF');means[k]=sum((1-v[d]) for d in range(2,14))+2
 for r in rows:ck(Q(r['worst_mean_lower_exact'])==means[key(r)]==Q(r['worst_mean_upper_exact']),'mean consistency')
 q['exact_deadline_rows']=len(rows)
 # All independent-pair lookup decisions, not a replay of the original code.
 lookup=read(O,'Exact_Operational_Lookup.csv');ck(len(lookup)==252,'lookup count');ck(O.read('Exact_Operational_Lookup.csv')==S.read('results/Exact_Operational_Lookup.csv'),'lookup identity')
 for r in lookup:
  c,mmax,obj=r['cap'],int(r['inventory_cap']),r['objective'];pool=[m for m in mins[c] if m.bit_count()<=mmax]
  if not pool:ck(r['status']=='NO_CERTIFICATE' and not r['selected_mask'],'lookup infeasible');continue
  primary=lambda m:means[c,m] if obj=='mean' else -a[c,m][int(obj)]
  m=min(pool,key=lambda m:(primary(m),means[c,m],m.bit_count(),m));v=primary(m) if obj=='mean' else -primary(m)
  ck(r['status']=='EXACT_LEXICOGRAPHIC_OPTIMUM' and int(r['selected_mask'])==m and Q(r['objective_exact'])==v and r['selected_bank']==names[c,m] and Q(r['worst_mean_exact'])==means[c,m] and int(r['minimal_primary_ties'])==sum(primary(x)==primary(m) for x in pool),'lookup selection')
 q['operational_requests']=len(lookup)
 # Check campaign and shared-gain equality, all selection records.
 cc={key(r):r for r in read(C,'results/robust_campaign_census.csv')};gg={key(r):r for r in read(G,'results/shared_gain_bounds.csv')};mm={key(r):r for r in read(M,'final/shared_pair_mean_bounds.csv')};hh={key(r):r for r in read(H,'results/final_hull_bounds.csv')}
 ck(set(cc)==set(gg)==set(mm)==set(hh)==set(a),'common minima')
 for k,r in cc.items():
  ck(r['bank']==gg[k]['bank']==mm[k]['bank']==hh[k]['bank']==names[k],'common bank identity');ck(Q(r['pair_mean_exact'])==means[k]==Q(mm[k]['upper_exact']),'mean upper');ck(Q(r['campaign_cells_exact'])==Q(gg[k]['lower_exact'])==Q(gg[k]['upper_exact']),'shared cells equality');ck(2<=Q(mm[k]['nominal_exact'])<=Q(mm[k]['lower_exact'])<=Q(mm[k]['upper_exact'])<=14,'mean bounds');ck(Q(hh[k]['lower_exact'])==Q(hh[k]['upper_exact']) and int(hh[k]['exact_groups'])==264 and int(hh[k]['remaining_gaps'])==0,'hull bounds')
 q['cross_ledger_minimal_banks']=len(cc);q['shared_cell_equalities']=len(gg);q['shared_mean_bounds']=len(mm)
 selections=read(C,'results/robust_campaign_selection.csv');ck(len(selections)==54,'campaign requests')
 for r in selections:
  c,inv,o=r['cap'],int(r['inventory']),r['objective'];pool=[k for k in cc if k[0]==c and k[1].bit_count()<=inv]
  if not pool:ck(r['status']=='NO_SAFE_BANK','campaign infeasible');continue
  v=min(Q(cc[k][o+'_exact']) for k in pool);ties=[k for k in pool if Q(cc[k][o+'_exact'])==v];k=min(ties,key=lambda k:(Q(cc[k]['campaign_cells_exact']),Q(cc[k]['pair_mean_exact']),k[1].bit_count(),k[1]))
  ck(r['status']=='EXACT_MINIMUM' and int(r['mask'])==k[1] and r['bank']==names[k] and Q(r['objective_exact'])==v and set(map(int,r['minimal_bank_ties'].split('|')))=={m for c,m in ties},'campaign selection')
 q['campaign_requests']=len(selections)
 # Verify all EC10 claims by exact lower/upper separation, not display floats.
 mr=read(M,'final/mean_selection_bounds.csv');ck(len(mr)==18,'mean selection count');counts=Counter()
 for r in mr:
  c,inv=r['cap'],int(r['inventory']);pool=[k for k in mm if k[0]==c and k[1].bit_count()<=inv];counts[r['status']]+=1
  if not pool:ck(r['status']=='NO_SAFE_BANK' and not r['recommended_mask'],'mean infeasible');continue
  k=(c,int(r['recommended_mask']));ck(k in pool,'mean membership');u=Q(mm[k]['upper_exact']);l=Q(mm[k]['lower_exact']);L=min(Q(mm[x]['lower_exact']) for x in pool);others=[Q(mm[x]['lower_exact']) for x in pool if x!=k];sep=min(others)-u if others else None;opt=sep is None or sep>0
  ck(u==min(Q(mm[x]['upper_exact']) for x in pool) and Q(r['upper'])==u and Q(r['lower'])==l and Q(r['best_possible_lower'])==L,'mean bounds ledger');ck((r['strict_separation']=='' if sep is None else Q(r['strict_separation'])==sep),'separation');ck(r['status']==('PROVED_OPTIMUM_WITH_SIZE_TIEBREAK' if opt else 'BOUNDED_NOT_SEPARATED') and Q(r['regret_upper'])==(0 if opt else u-L),'mean claim');ck(set(map(int,r['possible_minimal_masks'].split('|')))=={x[1] for x in pool if Q(mm[x]['lower_exact'])<=u},'mean candidates')
 q['shared_mean_requests']=dict(counts);hr=read(H,'results/final_hull_selection.csv')
 for r in hr:
  c,inv=r['cap'],int(r['inventory_limit']);pool=[k for k in hh if k[0]==c and k[1].bit_count()<=inv];v=min(Q(hh[k]['upper_exact']) for k in pool);ties={k[1] for k in pool if Q(hh[k]['upper_exact'])==v};ck(Q(r['upper_exact'])==Q(r['lower_exact'])==v and r['exact_optimum']=='True' and int(r['selected_mask']) in ties and set(map(int,r['remaining_possible_minimal_masks'].split('|')))==ties,'hull selection')
 q['published_hull_requests']=len(hr);q['status']='PASS';q['scope']='Exact source-free reaggregation of archived ledgers; scalar witness consistency only, not raw-source proof replay, source authenticity, rights clearance or human review.'
 out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(q,indent=2)+'\n');print(json.dumps(q,indent=2))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);main(p.parse_args().out)
