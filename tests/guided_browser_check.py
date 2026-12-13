from playwright.sync_api import sync_playwright
from pathlib import Path
import json,hashlib,base64,sys
ROOT=Path(__file__).resolve().parents[1];R=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else ROOT/'guided_test_output';R.mkdir(parents=True,exist_ok=True);O=R;html=ROOT/'docs/index.html';wb=ROOT/'docs/Ghassan_Malkawi_PV_Example.xlsx'
checks=[]
def ok(x,name):
 assert x,name
 checks.append(name)
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);ctx=b.new_context(viewport={'width':1440,'height':1000},accept_downloads=True,offline=True);page=ctx.new_page();errors=[];network=[];page.on('pageerror',lambda e:errors.append(str(e)));page.route('http*://**/*',lambda r:(network.append(r.request.url),r.abort()));page.set_content(html.read_text(),wait_until='load');page.wait_for_selector('#results:not([hidden])');
 ok(page.locator('#resultStatus').inner_text().startswith('Minimum bank: R1, R2'),'default exact minimum'); rep=page.evaluate('report()'); ok(rep['candidate_count']==4 and rep['minimum_bank']==['R1','R2'] and next(r for r in rep['banks'] if r['bank']==['R1','R2','R3'])['first_acceptance_safe']==False,'nonmonotonicity fixture');ok(rep['banks'][0]['all_prefix_safe']==False,'first vs all-prefix distinct');page.screenshot(path=str(O/'Desktop.png'))
 with page.expect_download() as d:page.locator('#saveHTML').click()
 saved=R/'saved_offline.html';d.value.save_as(saved);other=ctx.new_page();other.set_content(saved.read_text(),wait_until='load');ok(other.locator('#resultStatus').inner_text().startswith('Minimum bank: R1, R2'),'saved HTML opens as standalone content');other.close()
 page.locator('#exampleTie').click();rep=page.evaluate('report()');ok(rep['minimum_bank'] is None and rep['banks'][0]['failure_cells']==['{1/2}'],'isolated tie detected exactly');page.locator('#tiePolicy').select_option('strict_opposite');ok(page.locator('#results').is_hidden(),'edit invalidates results');page.locator('#run').click();ok(page.evaluate('report().minimum_bank')==['R1','R2'],'strict-opposite policy exact');page.locator('#tiePolicy').select_option('tie_invalid');page.locator('#lo').fill('0.5');page.locator('#hi').fill('0.5');page.locator('#run').click();ok(page.evaluate('report().banks[0].failure_cells')==['{1/2}'],'single-point query');
 page.locator('#exampleMain').click();with_file=page.evaluate('report()');
 with page.expect_download() as d: page.locator('#xlsxExample').click()
 pth=R/'downloaded_example.xlsx';d.value.save_as(pth);ok(pth.read_bytes()==wb.read_bytes(),'embedded Excel download exact bytes');page.locator('#fileInput').set_input_files(str(pth));page.wait_for_function("document.getElementById('inputStatus').textContent.startsWith('User file:')");ok(page.evaluate('report().banks')==with_file['banks'],'XLSX import exact round trip');
 with page.expect_download() as d:page.locator('#csvExample').click()
 csvp=R/'downloaded_example.csv';d.value.save_as(csvp);page.locator('#fileInput').set_input_files(str(csvp));page.wait_for_function("document.getElementById('inputStatus').textContent.includes('downloaded_example.csv')");ok(page.evaluate('report().banks')==with_file['banks'],'CSV import exact round trip');
 with page.expect_download() as d:page.locator('#saveReport').click()
 q=R/'analysis.json';d.value.save_as(q);ok(json.loads(q.read_text())==page.evaluate('report()'),'JSON export exact');
 with page.expect_download() as d:page.locator('#saveBankCSV').click()
 q=R/'banks.csv';d.value.save_as(q);ok(len(q.read_text().splitlines())==5,'bank CSV export');
 page.locator('#fileInput').set_input_files({'name':'bad.csv','mimeType':'text/csv','buffer':b'condition,weight_A,weight_S,held_A,held_B,ref_R1,ref_R2\nSTC,0.5,0.5,1,1,1,1\nC1,0.6,0.5,2,1,1,1\n'});page.wait_for_function("document.getElementById('inputStatus').className.includes('error')");ok(page.locator('#results').is_hidden() and page.locator('#saveReport').is_disabled(),'invalid file fail closed');
 page.locator('#exampleMain').click();page.locator('#lo').fill('0.9');page.locator('#hi').fill('0.1');page.locator('#run').click();ok(page.locator('#resultStatus').inner_text().startswith('Require') and page.locator('#results').is_hidden(),'invalid window fail closed');
 page.locator('#nav-archived').click();fr=page.frame_locator('#legacyFrame');fr.locator('#startExample').wait_for();fr.locator('#startExample').click();ok(fr.locator('#deadlineValue').inner_text()=='67.435320%','embedded original archive works offline');ok(fr.locator('#reportStatus').inner_text().startswith('Review required'),'original bounded status retained');fr.locator('#infeasibleExample').click();ok(fr.locator('#reportBody').is_hidden(),'original infeasibility gate');
 page.locator('#nav-research').click();ok(page.locator('#mode-research').is_visible(),'research contribution tab');page.locator('#nav-guided').click();page.locator('#exampleMain').click();page.set_viewport_size({'width':390,'height':844});ok(page.evaluate('document.documentElement.scrollWidth<=innerWidth'),'mobile no page overflow');page.screenshot(path=str(O/'Mobile.png'));page.locator('#resultStatus').scroll_into_view_if_needed();page.screenshot(path=str(O/'Mobile_results.png'))
 ok(not errors and not network,'no runtime errors or external network requests');b.close()
qa={'status':'PASS','checks':checks,'count':len(checks),'browser':'Chromium offline, in-memory HTML (file: navigation blocked by environment)','external_requests':network,'runtime_errors':errors,'html_sha256':hashlib.sha256(html.read_bytes()).hexdigest(),'example_sha256':hashlib.sha256(wb.read_bytes()).hexdigest()};(O/'APP_QA.json').write_text(json.dumps(qa,indent=2)+'\n');print(json.dumps(qa,indent=2))
