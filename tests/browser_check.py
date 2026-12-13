"""Optional real-browser UI check; requires Playwright and Chromium.
Run: python tests/browser_check.py [chromium executable] [QA output directory]
"""
from pathlib import Path
from collections import Counter
import csv,json,sys,hashlib
from playwright.sync_api import sync_playwright
R=Path(__file__).resolve().parents[1];rows=json.loads((R/'data/decision_lookup.json').read_text());gates=['panel','domain','gain','cost'];statuses=Counter();n=0;errors=[];requests=[]
out=Path(sys.argv[2]) if len(sys.argv)>2 else R/'browser_qa';out.mkdir(parents=True,exist_ok=True)
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=sys.argv[1] if len(sys.argv)>1 else '/usr/bin/chromium',args=['--no-sandbox']);page=b.new_page(viewport={'width':1280,'height':1000},accept_downloads=True);page.on('pageerror',lambda e:errors.append(str(e)));page.route('**/*',lambda route:(requests.append(route.request.url),route.abort()));page.set_content((R/'docs/legacy.html').read_text(),wait_until='load')
 def setrow(r,gs):
  page.evaluate('([c,i,o,g])=>{document.getElementById("cap").value=c;document.getElementById("inventory").value=i;document.getElementById("objective").value=o;["panel","domain","gain","cost"].forEach((x,j)=>document.getElementById(x).checked=g[j]);render()}',[r['cap'],str(r['inventory']),r['objective'],gs])
 for r in rows:
  setrow(r,[True]*4);status=r['proof_status'];statuses[status]+=1
  if status=='NO_SAFE_BANK':assert page.locator('#result').is_hidden() and page.locator('#export').is_disabled() and 'NO SAFE BANK' in page.locator('#status').inner_text()
  else:
   assert not page.locator('#export').is_disabled();assert page.locator('#bank').inner_text()==r['bank'].replace('|',' · ');assert page.locator('#size').inner_text()==str(r['bank_size']);assert page.evaluate('active.proof_status')==status
   if status=='BOUNDED_NOT_SEPARATED':assert 'unresolved' in page.locator('#status').inner_text()
  for j in range(4):
   gs=[True]*4;gs[j]=False;setrow(r,gs);assert page.locator('#export').is_disabled() and page.locator('#result').is_hidden() and 'HOLD' in page.locator('#status').inner_text();n+=1
 for c,i,o in [('R1',4,'campaign_cells'),('G1',6,'shared_mean'),('G1',5,'shared_mean')]:
  r=next(x for x in rows if (x['cap'],x['inventory'],x['objective'])==(c,i,o));setrow(r,[True]*4)
  with page.expect_download() as dl:page.locator('#export').click()
  f=out/f'{c}_{i}_{o}.csv';dl.value.save_as(f);record=next(csv.DictReader(f.open()));assert all(record[k]==('' if v is None else str(v)) for k,v in r.items());assert record['physical_stop']=='HOLD'
 page.locator('#narrow').click();assert page.locator('#first').inner_text()=='2' and 'Wrong first acceptance' in page.locator('#teachStatus').inner_text() and page.locator('#full').inner_text()=='-0.333333'
 page.locator('#wide').click();assert page.locator('#first').inner_text()=='3' and 'agrees' in page.locator('#teachStatus').inner_text()
 page.locator('#p31').fill('2');assert page.locator('#first').inner_text()=='3' # equality is not acceptance
 page.locator('#p31').fill('0');assert 'positive' in page.locator('#teachStatus').inner_text() and page.locator('#first').inner_text()=='—'
 page.locator('#narrow').click();page.locator('#example').click();assert 'unresolved' in page.locator('#status').inner_text();page.screenshot(path=str(out/'desktop.png'),full_page=True)
 page.set_viewport_size({'width':390,'height':844});assert page.evaluate('document.documentElement.scrollWidth<=innerWidth');page.screenshot(path=str(out/'mobile.png'),full_page=True);assert not errors,errors;assert not requests,requests;b.close()
q={'status':'PASS','lookup_rows':sum(statuses.values()),'statuses':dict(statuses),'missing_declaration_cases':n,'csv_downloads':3,'teaching_checks':4,'mobile_no_page_overflow':True,'external_requests':0,'browser_errors':errors,'html_sha256':hashlib.sha256((R/'docs/legacy.html').read_bytes()).hexdigest(),'scope':'Rounded archived decision display and synthetic fixed-path examples; not a scientific raw-source replay or physical validation.'};(out/'browser_qa.json').write_text(json.dumps(q,indent=2)+'\n');print(q)
