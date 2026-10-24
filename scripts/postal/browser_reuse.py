#!/usr/bin/env python3
"""Rebuild prior public-map/foundation browser assets and verify exact equality."""
from pathlib import Path
import datetime as dt,hashlib,json,os,subprocess,sys
ROOT=Path(__file__).resolve().parents[2]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 stamp=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');run=ROOT/'evidence/P07/browser-reuse'/stamp;runtime=ROOT/'.tools/P07/browser-reuse'/stamp
 run.mkdir(parents=True);runtime.mkdir(parents=True);errors=[];commands=[];cells=[]
 inputs={str(p.relative_to(ROOT)):sha(p) for p in [Path(__file__),ROOT/'apps/web/vite.config.ts',ROOT/'apps/web/package-lock.json',ROOT/'scripts/dev/maplibre-assets.mjs',*[p for p in (ROOT/'apps/web/src').rglob('*') if p.is_file()]]}
 plans=[('map-root','evidence/P06/map-runs/20261020T081134.594333Z/report.json','web','/'),('map-subpath','evidence/P06/map-runs/20261020T081613.618109Z/report.json','web','/maps-service/'),('foundation-root','evidence/P03/foundation-e2e/20261020T082037.137577Z/report.json','web-0','/'),('foundation-subpath','evidence/P03/foundation-e2e/20261020T082037.137577Z/report.json','web-1','/maps-service/')]
 try:
  for label,reportname,webdir,base in plans:
   path=ROOT/reportname;r=json.loads(path.read_text());inputs[reportname]=sha(path)
   for f,h in r['artifacts_sha256'].items():
    if sha(path.parent/f)!=h:raise ValueError('prior browser artifact drift '+f)
   # Types are erased. All other browser implementation/config/lock inputs
   # must retain exactly the bytes used by the prior rendered inventory.
   changed=[n for n,h in r['inputs_sha256'].items() if n.startswith(('apps/web/','tests/e2e/')) and sha(ROOT/n)!=h]
   if set(changed)-{'apps/web/src/api-schema.d.ts'}:raise ValueError('browser implementation changed '+str(changed))
   expected={n.split('/'+webdir+'/',1)[1]:h for n,h in r['build_sha256'].items() if '/'+webdir+'/' in n}
   if not expected:raise ValueError('missing prior build inventory')
   output=runtime/label;env={k:v for k,v in os.environ.items() if not k.startswith(('MAPS_','VITE_'))};env.update(MAPS_PUBLIC_BASE=base,npm_config_cache=str(ROOT/'.tools/npm-cache'))
   if label.startswith('map-'):env['VITE_PUBLIC_MAP_RELEASE']=r['release_url']
   argv=['node',str(ROOT/'apps/web/node_modules/vite/bin/vite.js'),'build',str(ROOT/'apps/web'),'--config',str(ROOT/'apps/web/vite.config.ts'),'--outDir',str(output)]
   p=subprocess.run(argv,cwd=ROOT,env=env,text=True,capture_output=True,timeout=90);(run/(label+'.stdout')).write_text(p.stdout);(run/(label+'.stderr')).write_text(p.stderr);commands.append(dict(name=label,argv=argv,exit_code=p.returncode))
   if p.returncode:raise ValueError(label+' build failed')
   actual={str(p.relative_to(output)):sha(p) for p in output.rglob('*') if p.is_file()}
   if actual!=expected:raise ValueError(label+' runtime assets differ')
   cells.append(dict(label=label,report=reportname,base=base,files_sha256=actual,exact_runtime_assets_equal=True))
 except Exception as e:errors.append(type(e).__name__+': '+str(e))
 if any(sha(ROOT/n)!=h for n,h in inputs.items()):errors.append('reuse inputs changed during build')
 result=dict(status='failed' if errors else 'passed',errors=errors,commands=commands,cells=cells,scope='Current rebuild and hash reconciliation only. Prior rendered browser results are reused in their original scopes; no fresh browser, device, source, identity or complete-scenario acceptance.',inputs_sha256=inputs,artifacts_sha256={p.name:sha(p) for p in run.iterdir() if p.is_file()})
 (run/'report.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(dict(status=result['status'],evidence=str((run/'report.json').relative_to(ROOT)),errors=errors),indent=2));return bool(errors)
if __name__=='__main__':sys.exit(main())
