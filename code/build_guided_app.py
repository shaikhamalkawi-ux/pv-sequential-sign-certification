"""Assemble both standalone V5 entry points from the frozen V4 app and local Excel example."""
from pathlib import Path
import base64
ROOT=Path(__file__).resolve().parents[1]
def build_guided():
    s=(ROOT/'code/guided_template.html').read_text(encoding='utf-8')
    parts={'__LEGACY__':base64.b64encode((ROOT/'docs/legacy.html').read_bytes()).decode('ascii'), '__XLSX__':base64.b64encode((ROOT/'docs/Ghassan_Malkawi_PV_Example.xlsx').read_bytes()).decode('ascii'), '__GUIDED_JS__':(ROOT/'code/guided.js').read_text(encoding='utf-8')}
    for k,v in parts.items():
        assert s.count(k)==1,k
        s=s.replace(k,v)
    for p in [ROOT/'docs/index.html',ROOT/'docs/Ghassan_Malkawi/index.html']:
        p.parent.mkdir(parents=True,exist_ok=True);p.write_text(s,encoding='utf-8')
if __name__=='__main__':build_guided()
