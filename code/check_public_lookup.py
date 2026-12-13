"""Validate the public display ledger's structure and fidelity to the embedded app.
Not a proof of raw-source correctness or a full replay of private exact ledgers.
"""
import csv,json,re,collections
from pathlib import Path
from decimal import Decimal
R=Path(__file__).resolve().parents[1]
rows=json.loads((R/'data/decision_lookup.json').read_text()); lookup={(r['cap'],r['inventory'],r['objective']):r for r in rows}; assert len(rows)==len(lookup)==72
assert set(lookup)=={(c,i,o) for c in ['R1','G1'] for i in range(4,13) for o in ['pair_mean','campaign_cells','all_pairs_depth','shared_mean']}
assert collections.Counter(r['proof_status'] for r in rows)=={'EXACT_MINIMUM':51,'PROVED_OPTIMUM_WITH_SIZE_TIEBREAK':16,'BOUNDED_NOT_SEPARATED':1,'NO_SAFE_BANK':4}
for r in rows:
 assert r['physical_stop']=='HOLD'
 if r['proof_status']=='NO_SAFE_BANK':assert r['cap']=='G1' and r['inventory']==4 and not r['mask'];continue
 assert int(r['mask']).bit_count()==r['bank_size']==len(r['bank'].split('|'))<=r['inventory']
 if r['objective']=='shared_mean':assert Decimal(r['lower_display'])<=Decimal(r['upper_display'])
assert lookup['G1',5,'shared_mean']['proof_status']=='BOUNDED_NOT_SEPARATED'
assert Decimal(lookup['G1',5,'shared_mean']['regret_upper_display'])==Decimal('0.002436832')
with (R/'data/decision_lookup.csv').open(newline='') as f:csv_rows=list(csv.DictReader(f))
assert csv_rows==[{k:'' if v is None else str(v) for k,v in r.items()} for r in rows]
html=(R/'docs/legacy.html').read_text();embedded=json.loads(re.search(r'<script id="ledger" type="application/json">(.*?)</script>',html,re.S)[1]);assert embedded==rows
print('PASS: 72 rows, status and identity checks, CSV/JSON/application parity; physical STOP HOLD.')

with (R/'data/deadline_lookup_rounded.csv').open(newline='') as f:
 reader=csv.reader(f);fields=next(reader);deadlines=list(reader)
embedded_deadline=json.loads(re.search(r'<script id="deadlineLedger" type="application/json">(.*?)</script>',html,re.S)[1]);assert embedded_deadline=={'fields':fields,'rows':deadlines}
deadline_rows=[dict(zip(fields,r)) for r in deadlines]
assert len(deadline_rows)==252 and {(r['cap'],r['inventory_cap'],r['objective']) for r in deadline_rows}=={(c,str(i),o) for c in ['R1','G1'] for i in range(4,13) for o in ['mean',*map(str,range(2,15))]}
assert collections.Counter(r['status'] for r in deadline_rows)=={'EXACT_LEXICOGRAPHIC_OPTIMUM':238,'NO_CERTIFICATE':14}
assert all(r['physical_stop']=='HOLD' for r in deadline_rows)
print('PASS: 252 deadline rows, exact embedded CSV parity, status and coverage checks.')

# Validate the evidence panel against the retained compact summaries.
evidence=json.loads(re.search(r'<script id="evidenceLedger" type="application/json">(.*?)</script>',html,re.S)[1])
for key,filename in [('s22','s22_record_compatibility_summary.csv'),('s23','s23_measured_curve_summary.csv')]:
 with (R/'data'/filename).open(newline='') as f:assert evidence[key]==list(csv.DictReader(f))
assert [(int(r['eligible']),int(r['affected'])) for r in evidence['s22']]==[(90,6),(64,6),(45,2),(28,2)]
assert [(int(r['correct']),int(r['residual_premise'])) for r in evidence['s23']]==[(120,80),(120,120),(120,120),(120,120)]
print('PASS: eight archived diagnostic summary records embedded unchanged.')

# Simulation evidence is a separate display ledger, not a new planner.
sim=json.loads((R/'data/simulation_summary.json').read_text())
assert json.loads(re.search(r'<script id="simulationLedger" type="application/json">(.*?)</script>',html,re.S)[1])==sim
assert sim['physical_stop']=='HOLD' and sim['provenance']=='SIMULATED_CEC_FROZEN_DECIMALS'
assert len(sim['groups'])==39 and len(sim['fit_free'])==14 and len(sim['aggregate'])==3
assert all(r['paths']==132 and r['wrong_paths']>=r['anchor_wrong_paths'] and r['hidden_wrong_paths']==r['wrong_paths']-r['anchor_wrong_paths'] for r in sim['groups'])
for row in sim['aggregate']:
 q=[r for r in sim['groups'] if r['inventory']==row['inventory']]
 assert len(q)==13
 for k in ('paths','wrong_paths','tie_invalid_paths','anchor_wrong_paths','hidden_wrong_paths'):assert sum(r[k] for r in q)==row[k]
 assert abs(sum(r['mean_conditions'] for r in q)/13-row['mean_conditions'])<2e-6
assert [(r['inventory'],r['wrong_paths'],r['anchor_wrong_paths'],r['hidden_wrong_paths']) for r in sim['aggregate']]==[(4,41,11,30),(6,0,0,0),(12,0,0,0)]
assert all(not sim['example']['left_approx']<t<sim['example']['right_approx'] for t in sim['example']['anchors'])
print('PASS: separate 39 simulation-group summaries, 14 fit summaries and aggregate identities.')
