"""Rebuild the standalone HTML display from archived public ledgers (not the private solver)."""
import csv, json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
rows=json.loads((ROOT/'data/decision_lookup.json').read_text())
with (ROOT/'data/deadline_lookup_rounded.csv').open(newline='') as f:
    reader=csv.reader(f); fields=next(reader); deadlines=list(reader)
template=(ROOT/'code/app_template.html').read_text()
assert template.count('__LEDGER__')==template.count('__DEADLINES__')==1
compact=lambda x:json.dumps(x,separators=(',',':'))
evidence={}
for key,name in [('s22','s22_record_compatibility_summary.csv'),('s23','s23_measured_curve_summary.csv')]:
    with (ROOT/'data'/name).open(newline='') as f:evidence[key]=list(csv.DictReader(f))
assert template.count('__EVIDENCE__')==template.count('__SIMULATION__')==1
sim=json.loads((ROOT/'data/simulation_summary.json').read_text())
(ROOT/'docs/legacy.html').write_text(template.replace('__LEDGER__',compact(rows)).replace('__DEADLINES__',compact({'fields':fields,'rows':deadlines})).replace('__EVIDENCE__',compact(evidence)).replace('__SIMULATION__',compact(sim)),encoding='utf-8')

from build_guided_app import build_guided
build_guided()
