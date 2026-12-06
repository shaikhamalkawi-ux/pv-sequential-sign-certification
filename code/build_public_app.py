"""Rebuild the offline public display, not the private exact-ledger planner."""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
rows=json.loads((ROOT/'data/decision_lookup.json').read_text())
template=(ROOT/'code/app_template.html').read_text()
assert template.count('__LEDGER__')==1
(ROOT/'docs/index.html').write_text(template.replace('__LEDGER__',json.dumps(rows,separators=(',',':'))),encoding='utf-8')
