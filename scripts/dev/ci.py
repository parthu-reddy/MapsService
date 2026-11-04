#!/usr/bin/env python3
"""Run the hosted/local CI gates with retained commands and failure evidence."""
from pathlib import Path
import datetime,hashlib,json,os,shutil,subprocess,sys,time
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/dev'))
from owned_process import run as owned_run,install_cancellation
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 install_cancellation()
 run=ROOT/'evidence/P03/ci-runs'/datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');run.mkdir(parents=True);go=shutil.which('go') or str(ROOT/'.tools/go/go1.27.3-darwin-arm64/go/bin/go');env=dict(os.environ,GOTOOLCHAIN='local',GOTELEMETRY='off',GOCACHE=str(ROOT/'.tools/go-cache'),GOPATH=str(ROOT/'.tools/go-path'),GOFLAGS='-mod=readonly',MAPS_HTTP_EVIDENCE=str(run/'http-observations.jsonl'));commands=[];errors=[]
 sequence=[[go,'version'],['node','--version'],['npm','--version'],['python3','scripts/dev/repository_guard.py'],['python3','-m','unittest','discover','-s','tests/foundation','-v'],['node','--test','--test-concurrency=1',*[str(p.relative_to(ROOT)) for p in sorted((ROOT/'tests/map').glob('*.test.mjs'))]],['node','--experimental-strip-types','--test','scripts/testing/browser_scopes.mjs'],[go,'mod','verify'],[go,'vet','./...'],[go,'test','-tags','integration','-run','^$','./...'],[go,'test','-race','-count=1','-json','./...'],['node','scripts/dev/check_http_contract.mjs',str(run/'http-observations.jsonl')],['npm','--prefix','apps/web','run','contract:generate'],['npm','--prefix','apps/web','run','build'],['make','contracts-check']]
 generated=ROOT/'apps/web/src/api-schema.d.ts';original=sha(generated)
 for i,argv in enumerate(sequence):
  started=time.monotonic();timed_out=False
  try:
   p=owned_run(argv,cwd=ROOT,env=env,timeout=120,grace=2);out,err,code=p.stdout,p.stderr,p.returncode
  except subprocess.TimeoutExpired as exc:
   out=exc.stdout.decode() if isinstance(exc.stdout,bytes) else exc.stdout or ''
   err=exc.stderr.decode() if isinstance(exc.stderr,bytes) else exc.stderr or ''
   code=124;timed_out=True
  (run/f'{i}.stdout').write_text(out);(run/f'{i}.stderr').write_text(err);commands.append({'argv':argv,'exit_code':code,'timed_out':timed_out,'elapsed_seconds':time.monotonic()-started})
  if code:errors.append('CI gate failed; logs retained for command '+str(i))
  if i<3:
   expected=['go1.27.3','v24.16.0','11.13.0'][i]
   if expected not in out.strip().split():errors.append('Toolchain version differs: '+str(argv))
  if timed_out:break
 if sha(generated)!=original:errors.append('Generated OpenAPI types drift from source')
 report={'passed':not errors,'commands':commands,'errors':errors,'scope':'Actual local execution of the CI commands. Hosted workflow not dispatched; no source admission, production or full P03 acceptance.','inputs_sha256':{str(p.relative_to(ROOT)):sha(p) for p in [Path(__file__),ROOT/'go.mod',ROOT/'go.sum',ROOT/'scripts/dev/repository_guard.py',ROOT/'scripts/dev/maplibre-assets.mjs',ROOT/'apps/web/vite.config.ts',ROOT/'scripts/dev/owned_process.py',*list((ROOT/'tests/foundation').glob('*.py')),*list((ROOT/'tests/map').glob('*.test.mjs')),ROOT/'scripts/testing/browser_scopes.mjs',ROOT/'scripts/testing/browser_inventory.py',ROOT/'scripts/regional/verify.py',ROOT/'scripts/dev/lifecycle.py',ROOT/'.github/workflows/foundation.yml',ROOT/'contracts/openapi/maps-v1.json',ROOT/'apps/web/package-lock.json',ROOT/'tools/api-types/package-lock.json',ROOT/'scripts/dev/check_http_contract.mjs',ROOT/'scripts/dev/generate_api_types.mjs',*list((ROOT/'cmd').rglob('*.go')),*list((ROOT/'internal').rglob('*.go')),*list((ROOT/'internal').rglob('*.sql')),*list((ROOT/'internal').rglob('*.json')),*[p for p in (ROOT/'apps/web/src').rglob('*') if p.is_file()]]},'artifacts_sha256':{p.name:sha(p) for p in run.iterdir() if p.is_file()}};(run/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'evidence':str(run.relative_to(ROOT)),'passed':not errors,'errors':errors},indent=2));return bool(errors)
if __name__=='__main__':raise SystemExit(main())
