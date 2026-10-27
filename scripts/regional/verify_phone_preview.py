#!/usr/bin/env python3
"""Exercise the existing regional journey through the actual temporary HTTPS origin."""
from pathlib import Path
import argparse
import datetime as dt,hashlib,json,os,sys,time,urllib.request
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/dev'))
from owned_process import run as owned_run,install_cancellation

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--project',action='append');ap.add_argument('--location',action='store_true',help='Run the bounded-location journey instead of the full regional journey');ap.add_argument('--local',action='store_true',help='Verify the same web build through the local 8810 application; separately label this as loopback proof');args=ap.parse_args();
 install_cancellation();at=time.monotonic();rid=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');out=ROOT/'evidence/P13/phone-preview-checks'/rid;out.mkdir(parents=True)
 if args.local:
  state=json.loads((ROOT/'.tools/regional/functional-map/state.json').read_text());url='http://127.0.0.1:8810/'
 else:
  state=json.loads((ROOT/'.tools/regional/phone-preview/state.json').read_text());url=state['url'];assert url.startswith('https://') and url.endswith('.trycloudflare.com/') and state['status']=='running'
 sources=[*[p for f in ['internal','cmd/maps-release','apps/web/src'] for p in (ROOT/f).rglob('*') if p.is_file() and p.suffix in ['.go','.ts','.tsx','.css','.sql']],Path(__file__),ROOT/'scripts/regional/phone_preview.py',ROOT/'tests/e2e/regional/functional.spec.ts',ROOT/'tests/e2e/regional-preview.config.ts',ROOT/'tests/e2e/releasepool/workspace-fixture.ts',ROOT/'tests/e2e/playwright.config.ts',ROOT/'tests/e2e/package-lock.json',ROOT/'config/toolchain/cloudflared.json',ROOT/'go.mod',ROOT/'go.sum']
 sources += [ROOT/'tests/e2e/regional/location.spec.ts',ROOT/'tests/e2e/regional-location.config.ts']
 sources+=[ROOT/'evidence/P04/actual-region-runs/20261025T184845.955377Z/oracle.json'];inputs={str(p.relative_to(ROOT)):sha(p) for p in sources}
 for p in sources:
  target=out/'sources'/(str(p.relative_to(ROOT))+'.snapshot');target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(p.read_bytes())
 report={'status':'running','scope':'Actual temporary HTTPS regional map and existing rendered journey in two desktop and three emulated device profiles. No physical Safari/GPS/VoiceOver, national/source/private/production acceptance.','url':url,'inputs_sha256':inputs,'commands':[],'errors':[],'production_ready':False,'application_sha256':sha(Path(state['binary'])) if args.local else state['application_sha256'],'cloudflared_sha256':None if args.local else state['cloudflared_sha256']}
 report['hosting']='loopback' if args.local else 'actual_https_tunnel'
 if args.local:
  local=json.loads((ROOT/'.tools/regional/functional-map/state.json').read_text())
  report['application_sha256']=sha(Path(local['binary']))
  report['scope']='Same regional browser build and rendered journey through the local 8810 application. Loopback secure-context browser emulation only; actual HTTPS health is separate. No physical Safari/GPS/VoiceOver, national/source/private/production acceptance.'
 web=ROOT/('.tools/regional/functional-map/web' if args.local else '.tools/regional/phone-preview/web')
 report['web_index_sha256']=sha(web/'index.html')
 report['source_manifest_sha256']=sha(ROOT/'.tools/regional/bengaluru/v1/manifest.json')
 try:
  with urllib.request.urlopen(url+'api/v1/release/v1/context',timeout=20) as response:raw=response.read(1<<20);pin=json.loads(raw);assert response.status==200 and pin['synthetic'] is False;(out/'https-context.json').write_bytes(raw)
  browser=out/'browser';env=dict(os.environ,MAPS_E2E_RUN_DIR=str(browser),MAPS_POOL_BROWSER_ORIGIN=url.rstrip('/'),MAPS_POOL_BASE='/api/v1/release/',MAPS_POOL_UI_BASE='/',MAPS_PHONE_PREVIEW='owned-development',PLAYWRIGHT_BROWSERS_PATH=str(ROOT/'.tools/playwright-browsers'))
  config='regional-location.config.ts' if args.location else 'regional-preview.config.ts'
  report['journey']='bounded_location' if args.location else 'regional_functional'
  argv=['node',str(ROOT/'tests/e2e/node_modules/@playwright/test/cli.js'),'test','--config',str(ROOT/'tests/e2e'/config)]
  if args.project:
   for project in args.project:argv+=['--project',project]
  p=owned_run(argv,cwd=ROOT/'tests/e2e',env=env,timeout=540,grace=15);(out/'browser.stdout').write_text(p.stdout);(out/'browser.stderr').write_text(p.stderr);report['commands'].append({'argv':argv,'exit_code':p.returncode})
  if p.returncode:raise ValueError('https_browser_failed')
  stats=json.loads((browser/'playwright.json').read_text())['stats'];report['stats']=stats
  if stats['expected']!=(len(args.project) if args.project else 5) or any(stats.get(k) for k in ['unexpected','skipped','flaky']):raise ValueError('incomplete_device_inventory')
  report['status']='passed'
 except BaseException as error:report['status']='failed';report['errors'].append(str(error) if isinstance(error,ValueError) else type(error).__name__)
 if any(sha(ROOT/n)!=h for n,h in inputs.items()):report['status']='failed';report['errors'].append('source_drift')
 report['elapsed_seconds']=round(time.monotonic()-at,3);report['artifacts_sha256']={str(p.relative_to(out)):sha(p) for p in out.rglob('*') if p.is_file() and p.name!='report.json'};(out/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'status':report['status'],'evidence':str(out/'report.json'),'errors':report['errors'],'elapsed_seconds':report['elapsed_seconds']},indent=2));return report['status']!='passed'
if __name__=='__main__':raise SystemExit(main())
