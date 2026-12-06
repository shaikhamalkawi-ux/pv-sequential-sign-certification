#!/usr/bin/env python3
"""Independent, hash-gated replay of the F43/F21 cross-source benchmarks.
Not the missing F45 verifier. No raw power matrices or climate weights are exported.
Historical ESTI inputs are admitted by their archived hashes; NREL and Sandia by
recovered-source hashes, not unavailable F45 expected hashes.
"""
import argparse, ast, csv, hashlib, itertools, json
from fractions import Fraction as Q
from pathlib import Path
from openpyxl import load_workbook

STC=(1000,25)
HASHES={
 'power':'498767190666cb2685dcdc82ded74a6a426bcd9f31ea2e8e652ecb2bd3af87ae',
 'weights':'8efb12bd927ba19686b7d460efc41bae6e49e35fd3ce4cbf555024d2144956f8',
 'nrel':'7bda8da9b8fe5cf0aa25c487b9f2df79ecc95a47f7bf98feeb54960a514d4e33',
 'sandia':'9083c1b90616b35e10fcf127e80d386f1bf37722f946476a090ed6ef35526bca'}
EXPECTED_GOLDEN_LEFT='0.167306469611'; EXPECTED_GOLDEN_RIGHT='0.227025074665'
F43_WITNESSES={
 'CFV24':{'first_prefix':3,'F':'+9.489376e-4','D':'-9.748997e-5','range':'3.039820e-6'},
 'Golden14':{'first_prefix':10,'F':'+8.268043e-5','D':'-7.006088e-4','range':'6.562741e-4'}}

def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def admit(args):
 for key,expected in HASHES.items():
  actual=digest(getattr(args,key))
  if actual!=expected: raise ValueError(f'{key}: source SHA-256 mismatch: {actual}')

def load(args):
 with args.weights.open(newline='') as f:
  rows=list(csv.DictReader(f)); ws={(int(r['node_G_Wm2']),int(r['node_T_C'])):r for r in rows}
 assert len(rows)==len(ws)==24 and STC in ws
 vals={}
 for item in ast.parse(args.power.read_text()).body:
  if isinstance(item,ast.Assign) and len(item.targets)==1 and isinstance(item.targets[0],ast.Name) and item.targets[0].id in ('DATA','Gs','Ts'):
   vals[item.targets[0].id]=ast.literal_eval(item.value)
 esti={m:{(g,t):Q(str(mat[i][j])) for i,g in enumerate(vals['Gs']) for j,t in enumerate(vals['Ts']) if (g,t) in ws} for m,mat in vals['DATA'].items()}
 assert len(esti)==12 and all(len(v)==24 and min(v.values())>0 for v in esti.values())
 cfv={}; workbook=load_workbook(args.sandia,data_only=True,read_only=True)
 for sheet in workbook:
  rows=list(sheet.values); assert rows[3][1]=='Performance Matrix' and rows[4][7]=='Pmp [W]'
  cells=rows[5:32]; mat={(int(r[2]),int(r[1])):Q(str(r[7])) for r in cells}
  assert len(mat)==27 and min(mat.values())>0 and set(ws)<=set(mat)
  name=sheet.title.split()[0];assert all(r[0]==name for r in cells);cfv[name]=mat
 workbook.close();assert len(cfv)==9
 nrel={'Cocoa/Eugene':{},'Golden':{}};missing=[];workbook=load_workbook(args.nrel,data_only=True,read_only=True)
 for sheet in workbook:
  rows=list(sheet.values); header=[i for i,r in enumerate(rows) if len(r)>8 and r[8]=='Pm Corrected (W)']
  if not header:missing.append(sheet.title);continue
  assert len(header)==1
  cells=[r for r in rows[header[0]+1:] if len(r)>8 and all(isinstance(r[k],(int,float)) and r[k]>0 for k in (2,3,8))]
  assert all(int(r[2])==r[2] and int(r[3])==r[3] for r in cells)
  mat={(int(r[3]),int(r[2])):Q(str(r[8])) for r in cells}; assert len(cells)==len(mat)==18 and STC in mat
  deployment=str(rows[3][0]);group='Golden' if 'Golden' in deployment else 'Cocoa/Eugene' if all(x in deployment for x in ['Cocoa','Eugene']) else None
  assert group; nrel[group][sheet.title]=mat
 workbook.close();assert set(missing)=={'aSiMicro03036','aSiMicro03038'}
 assert {k:len(v) for k,v in nrel.items()}=={'Cocoa/Eugene':10,'Golden':10}
 supports=[set(v) for group in nrel.values() for v in group.values()];assert all(s==supports[0] for s in supports)
 n14=set(ws)&supports[0];assert len(n14)==14 and STC in n14
 return ws,esti,cfv,nrel,n14,missing

def weights(ws,nodes):
 vectors=[];orders=[]
 for col in ('Albuquerque_pos1_weight','Switzerland_weight'):
  a={n:Q(ws[n][col]) for n in sorted(nodes)}; assert min(a.values())>=0 and sum(a.values())>0
  # Order admission is based on the frozen source weights (positive support).
  orders.append([STC]+sorted([n for n in a if n!=STC and a[n]>Q('1e-14')],key=lambda n:(-a[n],n)))
  vectors.append({n:w/sum(a.values()) for n,w in a.items()})
 assert all(sum(w.values())==1 for w in vectors)
 return vectors,orders

def prepare(ws,panel,nodes):
 names=list(panel);wv,orders=weights(ws,nodes)
 z={m:{n:panel[m][n]/panel[m][STC] for n in nodes} for m in names}
 terms=[{m:{n:w[n]*z[m][n] for n in nodes} for m in names} for w in wv]
 total={m:tuple(sum(t[m].values()) for t in terms) for m in names}
 # Cache all affine prefix components, independent of held pair.
 prefixes=[]
 for oi,order in enumerate(orders):
  for h in range(1,len(order)):
   rem=set(nodes)-set(order[:h+1]); rs={c:tuple(sum(t[c][n] for n in rem) for t in terms) for c in names};prefixes.append((oi,h,rs))
 records=[]
 for m,n in itertools.combinations(names,2):
  F=tuple(total[m][i]-total[n][i] for i in range(2));C=[c for c in names if c not in (m,n)]
  for oi,h,rs in prefixes:
   D=tuple(F[i]-rs[m][i]+rs[n][i] for i in range(2));records.append((m,n,oi,h,F,D,C,rs))
 return records,orders

# Exact interval intersection for a positive or nonnegative affine predicate.
# Interval endpoints carry inclusion flags; all operations use rational arithmetic.
DOMAIN=(Q(0),Q(1),True,True)
def valid(iv):return iv[0]<iv[1] or (iv[0]==iv[1] and iv[2] and iv[3])
def restrict(iv,a,b,weak=False):
 if iv is None:return None
 if a==b:return iv if a>0 or (weak and a==0) else None
 root=-a/(b-a);l,r,lc,rc=iv
 if b>a:
  if root<l:return iv
  if root>r:return None
  out=(root,r,weak and (root!=l or lc),rc)
 else:
  if root>r:return iv
  if root<l:return None
  out=(l,root,lc,weak and (root!=r or rc))
 return out if valid(out) else None

def merge(xs):
 out=[]
 for x in sorted(xs,key=lambda x:(x[0],not x[2],x[1],not x[3])):
  assert valid(x)
  if not out:out.append(x);continue
  l,r,lc,rc=out[-1];a,b,ac,bc=x
  if a<r or (a==r and (ac or rc)):
   out[-1]=(l,max(r,b),lc or (a==l and ac),bc if b>r else rc or (b==r and bc))
  else:out.append(x)
 return out

def fail_intervals(records,k,tie):
 out=[];tests=0;local=0;nonempty=0
 for m,n,oi,h,F,D,C,rs in records:
  assert len(C)>k
  for s in (1,-1):
   iv=restrict(DOMAIN,s*D[0],s*D[1]);iv=restrict(iv,-s*F[0],-s*F[1],weak=tie)
   if iv is None:continue
   local+=1
   for subset in itertools.combinations(C,len(C)-k):
    part=iv
    for a,b in itertools.permutations(subset,2):
     tests+=1;part=restrict(part,s*D[0]-rs[a][0]+rs[b][0],s*D[1]-rs[a][1]+rs[b][1])
     if part is None:break
    if part is not None:out.append(part);nonempty+=1
 return merge(out),{'danger_sign_intervals':local,'directed_affine_inequality_checks':tests,'nonempty_subset_intersections':nonempty}

def lerp(x,t):return x[0]+t*(x[1]-x[0])
def membership(ivs,t):return any((a<t or a==t and ac) and (t<b or t==b and bc) for a,b,ac,bc in ivs)
def direct_failure(records,k,tie,t):
 # Independent sorted-block range oracle at specified exact points.
 for m,n,oi,h,F,D,C,rs in records:
  f,d=lerp(F,t),lerp(D,t)
  if d==0 or not (d*f<0 or (tie and f==0)):continue
  rr=sorted(lerp(rs[c],t) for c in C);q=len(C)-k
  if min(rr[i+q-1]-rr[i] for i in range(k+1))<abs(d):return True
 return False

def validate_regions(records,k,tie,ivs):
 cuts=sorted({Q(0),Q(1)}|{x for iv in ivs for x in iv[:2]}); probes=sorted(set(cuts)|{(a+b)/2 for a,b in zip(cuts,cuts[1:])}|{Q(i,16) for i in range(17)})
 assert all(membership(ivs,p)==direct_failure(records,k,tie,p) for p in probes)
 return len(probes)

def encode(ivs):
 return {'intervals':[{'left_exact':str(a),'right_exact':str(b),'left_decimal':f'{float(a):.12f}','right_decimal':f'{float(b):.12f}','left_closed':ac,'right_closed':bc} for a,b,ac,bc in ivs], 'length_exact':str(sum((b-a for a,b,_,_ in ivs),Q(0))),'length_percent':100*float(sum((b-a for a,b,_,_ in ivs),Q(0)))}

def witness(ws,panel,nodes,bank,held,lam,oi,edit=None):
 wv,orders=weights(ws,nodes);w={n:(1-lam)*wv[0][n]+lam*wv[1][n] for n in nodes};order=orders[oi]
 # Replay directly from the raw powers: STC modification is applied only to the eligible calibrator.
 assert set(held)<=set(panel) and (not edit or edit[0] in set(bank)-set(held))
 z={m:{n:panel[m][n]/(panel[m][STC]*(edit[1] if edit and m==edit[0] else 1)) for n in nodes} for m in set(bank)|set(held)}
 F=sum(w[n]*(z[held[0]][n]-z[held[1]][n]) for n in nodes);cal=sorted(set(bank)-set(held));assert len(cal)>=2
 for h in range(1,len(order)):
  vis=order[:h+1];rem=set(nodes)-set(vis);d=sum(w[n]*(z[held[0]][n]-z[held[1]][n]) for n in vis);rs=[sum(w[n]*z[m][n] for n in rem) for m in cal];spread=max(rs)-min(rs)
  if abs(d)>spread:return {'first_prefix':h,'F':float(F),'D':float(d),'range':float(spread),'wrong_non_tied':d*F<0,'strict_margin':float(abs(d)-spread)}
 return {'first_prefix':None,'F':float(F),'wrong_non_tied':False}

def assert_witness(row,expected):
 assert row['wrong_non_tied'] and row['first_prefix']==expected['first_prefix']
 for k in ('F','D','range'):
  assert f'{row[k]:.6e}'==f'{float(expected[k]):.6e}',(k,row[k],expected[k])

def run(args):
 admit(args);ws,esti,cfv,nrel,n14,missing=load(args);gold=nrel['Golden'];n24=set(ws)
 cfv_w=witness(ws,cfv,n24,['19074-001','19074-002','19074-003','19074-008'],('19074-002','19074-003'),Q('0.279579937521'),1)
 assert_witness(cfv_w,F43_WITNESSES['CFV24'])
 # Keep held identities and modified calibrator fixed when testing the published witness.
 witness_rows=[];held=('HIT05662','aSiTandem90-31');edited='CIGS39013'
 for omit in [None,*gold]:
  if omit in (*held,edited):continue
  bank=[m for m in gold if m!=omit];r=witness(ws,gold,n14,bank,held,Q('0.197165772138'),0,(edited,Q('0.921136295879')))
  witness_rows.append({'omitted':omit,'bank_size':len(bank),**r})
 matches=[r for r in witness_rows if r['wrong_non_tied']];assert len(matches)==1 and matches[0]['omitted']=='xSi11246';assert_witness(matches[0],F43_WITNESSES['Golden14'])
 # Exhaust every one-identity exclusion, independently of the witness identity restrictions.
 census=[];probes=0
 for omit in [None,*gold]:
  pan={m:v for m,v in gold.items() if m!=omit};records,orders=prepare(ws,pan,n14)
  iv,qa=fail_intervals(records,1,True);p=validate_regions(records,1,True,iv);probes+=p
  z=encode(iv);matching=(len(iv)==1 and z['intervals'][0]['left_decimal']==EXPECTED_GOLDEN_LEFT and z['intervals'][0]['right_decimal']==EXPECTED_GOLDEN_RIGHT and iv[0][2] and not iv[0][3]);census.append({'omitted':omit,'bank_size':len(pan),'published_interval_match':matching,**z,**qa,'direct_oracle_probes':p})
 matches2=[r['omitted'] for r in census if r['published_interval_match']];assert matches2==['xSi11246']
 # Independent opposite-sign scoring: same endpoints, left endpoint exempted.
 inferred={m:v for m,v in gold.items() if m!='xSi11246'};records,_=prepare(ws,inferred,n14);strict,qa=fail_intervals(records,1,False);p=validate_regions(records,1,False,strict);probes+=p
 assert len(strict)==1 and not strict[0][2] and not strict[0][3] and f'{float(strict[0][0]):.12f}'==EXPECTED_GOLDEN_LEFT and f'{float(strict[0][1]):.12f}'==EXPECTED_GOLDEN_RIGHT
 # Verify the six published support-dependent full-roster K=4 outcomes.
 six=[]
 for name,pan,nodes,expected in [('ESTI24',esti,n24,0.),('CFV24',cfv,n24,0.),('NREL_Cocoa_Eugene14',nrel['Cocoa/Eugene'],n14,100.),('NREL_Golden14_inferred',inferred,n14,100.),('ESTI14',esti,n14,23.27),('CFV14',cfv,n14,83.90)]:
  records,orders=prepare(ws,pan,nodes);iv,qa=fail_intervals(records,4,True);p=validate_regions(records,4,True,iv);probes+=p
  z=encode(iv); assert abs(z['length_percent']-expected)<0.0051,(name,z['length_percent'],expected)
  if expected==0:assert not iv
  if expected==100:assert iv==[DOMAIN]
  six.append({'panel':name,'modules':len(pan),'nodes':len(nodes),'order_non_stc_lengths':[len(o)-1 for o in orders],'pair_order_prefix_records':len(records),'published_percent':expected,**z,**qa,'direct_oracle_probes':p})
 result={'status':'PASS_INDEPENDENT_CROSS_SOURCE_BENCHMARKS_NOT_F45_LEDGER_REPLAY','source_hashes':HASHES,'hash_scope':'ESTI power/weights historical; NREL and Sandia recovered-source bytes; F45 expected hashes unavailable','source_inventory':{'ESTI':len(esti),'CFV':len(cfv),'NREL_Cocoa_Eugene_complete':len(nrel['Cocoa/Eugene']),'NREL_Golden_complete':len(gold),'missing_corrected_matrix':missing,'matched_support_nodes':len(n14)},'published_witness_2_of_2':{'CFV24':cfv_w,'Golden14':next(r for r in witness_rows if r['omitted']=='xSi11246'),'input_coordinates':'Published decimal approximations replayed exactly as rationals; not original exact witness ledger byte parity'},'golden_first_stop_candidate_replays':witness_rows,'golden_full_and_all_leave_one_out_census':census,'golden_inferred_omitted_identity':'xSi11246','historical_exclusion_reason':'HOLD; cannot infer reason from matching outcomes. R06 had admitted this sheet. Do not use outcome matching as prospective selection criterion.','golden_strict_opposite_interval':encode(strict),'six_full_bank_K4_benchmarks':six,'independent_exact_point_oracle_probes':probes,'official_F45_proof_ledgers_replayed':0,'official_F45_expected_ledgers':11,'official_F45_status':'HOLD_ORIGINAL_EXECUTABLE_AND_EXPECTED_OUTPUTS_MISSING'}
 args.out.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n');print(json.dumps({'status':result['status'],'witnesses':2,'golden_unique_omission':matches2,'six_K4_benchmarks':[{r['panel']:r['length_percent']} for r in six],'oracle_probes':probes},indent=2))
if __name__=='__main__':
 if not __debug__:raise RuntimeError('Do not disable assertions')
 p=argparse.ArgumentParser(description=__doc__)
 for k in HASHES:p.add_argument('--'+k,required=True,type=Path)
 p.add_argument('--out',required=True,type=Path);run(p.parse_args())
