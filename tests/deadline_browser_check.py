"""Real-browser regression for all archived deadline requests and scope controls."""
import csv,json,sys,hashlib
from pathlib import Path
from playwright.sync_api import sync_playwright
R=Path(__file__).resolve().parents[1]
out=Path(sys.argv[1]) if len(sys.argv)>1 else R/'deadline_qa';out.mkdir(parents=True,exist_ok=True)
rows=list(csv.DictReader((R/'data/deadline_lookup_rounded.csv').open(newline='')))
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);page=b.new_page(viewport={'width':1280,'height':1000},accept_downloads=True);errors=[];requests=[];page.on('pageerror',lambda e:errors.append(str(e)));page.route('**/*',lambda r:(requests.append(r.request.url),r.abort()));page.set_content((R/'docs/legacy.html').read_text(),wait_until='load')
 results=page.evaluate('''rows=>{let matched=0,missing=0,feasible=0,infeasible=0;for(const r of rows){$('cap').value=r.cap;$('inventory').value=r.inventory_cap;$('deadlineObjective').value=r.objective;gates.forEach(g=>$(g).checked=true);renderDeadline();if(r.status==='NO_CERTIFICATE'){if(deadlineActive!==null||!$('deadlineResult').hidden||!$('deadlineExport').disabled||!$('deadlineStatus').textContent.includes('NO CERTIFICATE'))throw Error('infeasible '+JSON.stringify(r));infeasible++}else{if(JSON.stringify(deadlineActive)!==JSON.stringify(r)||$('deadlineResult').hidden||$('deadlineExport').disabled||$('deadlineBank').textContent!==r.selected_bank.split('|').join(' · ')||$('deadlineSize').textContent!==r.selected_size||$('deadlineMean').textContent!==r.worst_mean_display||$('deadlineValue').textContent!==(r.objective==='mean'?r.objective_display+' conditions':r.by_deadline_percent_display+'%'))throw Error('lookup '+JSON.stringify(r));feasible++}matched++;for(const g of gates){gates.forEach(h=>$(h).checked=h!==g);renderDeadline();if(deadlineActive!==null||!$('deadlineResult').hidden||!$('deadlineExport').disabled||!$('deadlineStatus').textContent.includes('HOLD'))throw Error('scope');missing++}}return {matched,missing,feasible,infeasible}}''',rows)
 assert results=={'matched':252,'missing':1008,'feasible':238,'infeasible':14},results
 page.locator('#deadlineExample').click();assert page.locator('#deadlineValue').inner_text()=='67.435320%'
 r=next(x for x in rows if x['cap']=='G1' and x['inventory_cap']=='5' and x['objective']=='8')
 with page.expect_download() as d:page.locator('#deadlineExport').click()
 f=out/'example_deadline.csv';d.value.save_as(f);actual=next(csv.DictReader(f.open()));assert all(actual[k]==v for k,v in r.items())
 page.locator('#deadline').scroll_into_view_if_needed();page.screenshot(path=str(out/'desktop.png'))
 page.set_viewport_size({'width':390,'height':844});assert page.evaluate('document.documentElement.scrollWidth<=innerWidth');page.locator('#deadline').scroll_into_view_if_needed();page.screenshot(path=str(out/'mobile.png'))
 page.locator('#reset').click();assert page.locator('#deadlineExport').is_disabled();assert not errors and not requests,(errors,requests);b.close()
q={'status':'PASS',**results,'csv_downloads':1,'example_value':'67.435320%','mobile_no_page_overflow':True,'external_requests':len(requests),'browser_errors':errors,'html_sha256':hashlib.sha256((R/'docs/legacy.html').read_bytes()).hexdigest()};(out/'deadline_qa.json').write_text(json.dumps(q,indent=2)+'\n');print(q)
