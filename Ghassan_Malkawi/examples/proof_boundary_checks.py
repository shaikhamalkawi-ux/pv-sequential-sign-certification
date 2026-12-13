from fractions import Fraction as Q
from itertools import product,combinations
import json
# Narrow targeted tests of the clarified hypotheses; no producer inputs.
r={}
# A correlated gain constraint can invalidate unit extension even for a safe alternative bank.
# Held a=(1,13/10,1), b=(1,1,2); equal weights; final reference powers 3,3,18/5.
a=(Q(1),Q(13,10),Q(1));b=(Q(1),Q(1),Q(2)); D=(a[1]-b[1])/3;F=sum(x-y for x,y in zip(a,b))/3
lo,hi=Q(4,5),Q(6,5); B=[Q(1),Q(1),Q(6,5)]
assert D==Q(1,10) and F==-Q(7,30)
assert lo*(B[2]-B[0])>D # affine min on full correlated box, not a sampling claim
assert abs(hi*B[0]-hi*B[1])<D and abs(hi*B[0]-B[2])<D
assert hi!=1
r['correlation_counterexample']={'source':'Previously archived R16A synthetic counterexample; rederived here','D1':str(D),'F':str(F),'true_safe_bank_min_spread':str(lo*(B[2]-B[0])),'inadmissible_extended_spread':'0','result':'PASS: dependence requires a valid full-scenario lift'}
# S37: do not change non-unit observed values. At least one unknown positive weight.
ct=0
for w1,w2 in [(Q(1,3),Q(1,3)),(Q(1,2),Q(1,100)),(Q(0),Q(1,7))]:
 for a1,b1 in product([Q(1,2),Q(5,2),Q(11,3)],repeat=2):
  d=w1*(a1-b1);K=abs(d)/w2+2
  A=(Q(1),a1,1+K);B_=(Q(1),b1,Q(1));C=(Q(1),a1,Q(1));E=(Q(1),b1,1+K)
  assert A[:2]==C[:2] and B_[:2]==E[:2] and min(A+B_+C+E)>0
  assert w1*(A[1]-B_[1])+w2*(A[2]-B_[2])>0
  assert w1*(C[1]-E[1])+w2*(C[2]-E[2])<0
  ct+=1
r['unseen_target_two_world_nonunit_prefix']={'cases':ct,'result':'PASS'}
# Sparse converse: explicitly replace STC to reach an intact positive residual.
ct=0
for n in [2,3,4]:
 for k in range(n):
  for xs in product([Q(1,7),Q(4,5),Q(2),Q(13,3)],repeat=n):
   ids=min(combinations(range(n),n-k),key=lambda T:max(xs[i] for i in T)-min(xs[i] for i in T))
   target=min(xs[i] for i in ids); nominal_stc=Q(7,3)
   new_stc=[nominal_stc if i in ids else nominal_stc*xs[i]/target for i in range(n)]
   newres=[xs[i]*nominal_stc/new_stc[i] for i in range(n)]
   assert min(new_stc)>0 and sum(a!=nominal_stc for a in new_stc)<=k
   assert max(newres)-min(newres)==max(xs[i] for i in ids)-min(xs[i] for i in ids)
   ct+=1
r['sparse_STC_edit_attainment']={'cases':ct,'result':'PASS'}
r['scope']='Source-free synthetic checks extracted from the R23 proof-clarification audit; not a measured PV experiment.'
print(json.dumps(r,indent=2,sort_keys=True))
