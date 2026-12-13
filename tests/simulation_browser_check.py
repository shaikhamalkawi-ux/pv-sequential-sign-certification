"""Browser display-only regression of RC5 aggregate simulation summaries."""
import json,sys,hashlib
from pathlib import Path
from playwright.sync_api import sync_playwright
R=Path(__file__).resolve().parents[1];out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
d=json.loads((R/'data/simulation_summary.json').read_text())
assert len(d['groups'])==39 and len(d['aggregate'])==3 and len(d['fit_free'])==14
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);page=b.new_page(viewport={'width':1440,'height':1050},accept_downloads=True);errors=[];requests=[];page.on('pageerror',lambda e:errors.append(str(e)));page.route('**/*',lambda r:(requests.append(r.request.url),r.abort()));page.set_content((R/'docs/legacy.html').read_text(),wait_until='load')
 keys=['all',*dict.fromkeys(r['scenario']+'|'+r['mode'] for r in d['groups'])];assert len(keys)==14
 for k in keys:
  page.locator('#simGroup').select_option(k); rows=d['aggregate'] if k=='all' else [r for r in d['groups'] if r['scenario']+'|'+r['mode']==k];a=rows[0];assert a['inventory']==4
  assert page.locator('#simExact').inner_text()==str(a['wrong_paths']);assert page.locator('#simAnchor').inner_text()==str(a['anchor_wrong_paths']);assert page.locator('#simHidden').inner_text()==str(a['hidden_wrong_paths'])
  assert page.evaluate('simSelected')==rows
  got=page.locator('#simTable tr').all_inner_texts();assert len(got)==3
  for row,text in zip(rows,got):assert text.split()==[str(row['inventory']),str(row['paths']),str(row['anchor_wrong_paths']),str(row['wrong_paths']),str(row['tie_invalid_paths']),f"{row['mean_conditions']:.3f}"]
  assert page.locator('#simFit tr').count()==(14 if k=='all' else 2)
  # The new evidence viewer must not unlock the original planner.
  assert page.locator('#reportBody').is_hidden() and page.locator('#reportExport').is_disabled()
 page.locator('#simAll').click();assert page.locator('#simExact').inner_text()=='41' and page.locator('#simHidden').inner_text()=='30'
 with page.expect_download() as dl:page.locator('#simExport').click()
 dest=out/'simulation_export.json';dl.value.save_as(dest);e=json.loads(dest.read_text());assert e['summary']==d['aggregate'] and e['physical_stop']=='HOLD' and e['provenance']=='SIMULATED_CEC_FROZEN_DECIMALS'
 page.locator('#simExample').click();assert page.locator('#simGroup').input_value()=='nominal|coherent_all_rows';assert page.locator('#simHidden').inner_text() == str(next(r['hidden_wrong_paths'] for r in d['groups'] if r['scenario']=='nominal' and r['inventory']==4));assert page.locator('#simPlot svg').count()==1
 page.locator('#simulation').scroll_into_view_if_needed();page.screenshot(path=str(out/'simulation_desktop.png'))
 page.set_viewport_size({'width':390,'height':844});assert page.evaluate('document.documentElement.scrollWidth<=innerWidth');page.locator('#simulation').scroll_into_view_if_needed();page.screenshot(path=str(out/'simulation_mobile.png'))
 assert not errors and not requests,(errors,requests);b.close()
q=dict(status='PASS',filter_configurations=len(keys),bank_summary_rows=42,fit_rows=14,download_checks=1,worked_example_checks=1,physical_stop='HOLD',original_report_remains_gated=True,external_requests=0,browser_errors=0,mobile_no_overflow=True,html_sha256=hashlib.sha256((R/'docs/legacy.html').read_bytes()).hexdigest());(out/'simulation_ui_QA.json').write_text(json.dumps(q,indent=2)+'\n');print(q)
