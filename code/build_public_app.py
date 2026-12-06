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
(ROOT/'docs/index.html').write_text(template.replace('__LEDGER__',compact(rows)).replace('__DEADLINES__',compact({'fields':fields,'rows':deadlines})),encoding='utf-8')
