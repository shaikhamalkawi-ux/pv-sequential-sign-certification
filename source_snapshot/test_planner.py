#!/usr/bin/env python3
"""Offline browser tests for every EC10 planner row and every missing scope declaration."""
from pathlib import Path
import argparse,csv,io,json,hashlib,sys
from fractions import Fraction as Q
from collections import Counter
from playwright.sync_api import sync_playwright
from build_planner import payload
if hasattr(sys,'set_int_max_str_digits'):sys.set_int_max_str_digits(0)
def main(a):
 d=payload();a.out.mkdir(parents=True,exist_ok=True);states=Counter();gates=['panel','domain','gain','accounting'];n=0;errors=[]
 with sync_playwright() as p:
  browser=p.chromium.launch(executable_path=a.chromium,headless=True,args=['--no-sandbox']);page=browser.new_page(viewport={'width':1280,'height':1050},accept_downloads=True);page.on('pageerror',lambda e:errors.append(str(e)));page.route('**/*',lambda route:route.abort());page.set_content(a.html.read_text(),wait_until='load')
  def setting(c,i,o,g):page.evaluate('([c,i,o,g])=>{document.getElementById("cap").value=c;document.getElementById("inventory").value=i;document.getElementById("objective").value=o;["panel","domain","gain","accounting"].forEach((x,j)=>document.getElementById(x).checked=g[j]);render()}',[c,i,o,g])
  for k,r in d['rows'].items():
   c,i,o=k.split(':');setting(c,i,o,[True]*4);rec=page.evaluate('exportRecord()');states[r['status']]+=1
   if not r['mask']:
    assert rec is None and page.locator('#download').is_disabled() and page.locator('#result').is_hidden()
   else:
    b=d['banks'][c+':'+r['mask']];assert rec['bank_mask']==r['mask'] and rec['bank']==b['bank'] and rec['proof_status']==r['status'] and rec['physical_stop']=='HOLD' and not page.locator('#download').is_disabled();assert rec['gain_cap_exact']==d['caps'][c]
    l,u=(b['shared_lower'],b['shared_upper']) if o=='shared_mean' else (b[o],b[o]);assert Q(rec['selected_objective_lower_exact'])==Q(l) and Q(rec['selected_objective_upper_exact'])==Q(u)
    assert Q(rec['optimal_objective_lower_exact'])==Q(r['global_lower'] if o=='shared_mean' else l);assert Q(rec['regret_upper_exact'])==Q(r['regret'] if o=='shared_mean' else '0');assert Q(b['display']['shared_lower'])<=Q(b['shared_lower'])<=Q(b['shared_upper'])<=Q(b['display']['shared_upper'])
    if r['status']=='BOUNDED_NOT_SEPARATED':assert Q(r['display_regret'])>=Q(r['regret'])>0 and 'optimum unresolved' in page.locator('#status').inner_text()
    for h,v in d['sha256'].items():assert rec[h+'_ledger_sha256']==v
   for j in range(4):
    g=[True]*4;g[j]=False;setting(c,i,o,g);assert page.evaluate('exportRecord()') is None and page.locator('#download').is_disabled() and page.locator('#result').is_hidden();n+=1
  for label,c,i,o in [('bounded','G1','5','shared_mean'),('proved','G1','6','shared_mean'),('exact','R1','4','campaign_cells')]:
   setting(c,i,o,[True]*4);r=page.evaluate('exportRecord()');
   with page.expect_download() as info:page.locator('#download').click()
   down=info.value;dest=a.out/f'example_{label}_certificate.csv';down.save_as(dest);actual=list(csv.DictReader(dest.open(newline='')));assert len(actual)==1 and actual[0]=={k:str(v) for k,v in r.items()}
  setting('G1','5','shared_mean',[True]*4);page.screenshot(path=str(a.out/'planner_desktop.png'),full_page=True);page.set_viewport_size({'width':390,'height':844});page.screenshot(path=str(a.out/'planner_mobile.png'),full_page=True);assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
  assert not errors,errors;browser.close()
 q=dict(status='PASS',requests=sum(states.values()),statuses=dict(states),missing_one_scope_gate_cases=n,actual_csv_downloads=3,rounded_outward_bounds=True,mobile_no_horizontal_page_overflow=True,browser_errors=errors,html_sha256=hashlib.sha256(a.html.read_bytes()).hexdigest(),scope='All archived decision rows and declared gate combinations; does not authenticate user declarations or authorize physical stopping.');(a.out/'PLANNER_QA.json').write_text(json.dumps(q,indent=2)+'\n');print(q)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--html',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--chromium',default='/usr/bin/chromium');main(p.parse_args())
