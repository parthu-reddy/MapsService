#!/usr/bin/env python3
"""Run/preserve concrete P03 bootstrap and first-party scaffold acceptance checks."""
from pathlib import Path
import datetime,hashlib,json,os,secrets,shutil,subprocess,sys,tempfile
ROOT=Path(__file__).resolve().parents[2]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 rid=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');run=ROOT/'evidence/P03/foundation-runs'/rid;run.mkdir(parents=True)
 runtime=ROOT/'.tools/P03'/rid;runtime.mkdir(parents=True);env=dict(os.environ,GOTOOLCHAIN='local',GOTELEMETRY='off',GOCACHE=str(ROOT/'.tools/go-cache'),GOPATH=str(ROOT/'.tools/go-path'),GOFLAGS='-mod=readonly')
 go=str(ROOT/'.tools/go/go1.27.2-darwin-arm64/go/bin/go');cmds=[];errors=[];started=datetime.datetime.now(datetime.timezone.utc).isoformat();volume='maps-p03-sentinel-'+secrets.token_hex(5);label='mapsservice.p03.run='+rid;created=False
 report={'run_id':rid,'started_at_utc':started,'scope':'Local first-party HTTP scaffold, typed contract/client/build and idempotent Git bootstrap preservation. No complete map, database lifecycle, source admission, full P03 or production acceptance.','commands':cmds,'errors':errors}
 def command(name,argv,cwd=ROOT,command_env=None,required=True,timeout=90):
  try:p=subprocess.run(argv,cwd=cwd,env=command_env or env,text=True,capture_output=True,timeout=timeout);out,err,code=p.stdout,p.stderr,p.returncode
  except subprocess.TimeoutExpired as exc:out=exc.stdout.decode() if isinstance(exc.stdout,bytes) else exc.stdout or '';err='Timed out';code=124
  (run/(name+'.stdout')).write_text(out);(run/(name+'.stderr')).write_text(err);cmds.append({'name':name,'argv':argv,'cwd':str(cwd),'exit_code':code})
  if code and required:raise RuntimeError(name+' failed; see retained logs')
  return out,code
 try:
  endpoint,_=command('docker-local',['docker','context','inspect','--format','{{.Endpoints.docker.Host}}'])
  if not endpoint.strip().startswith('unix://'):raise ValueError('Only local Docker allowed for sentinel fixture')
  image=json.loads((ROOT/'config/technology/P02-candidates.json').read_text())['images']['valhalla']['platforms']['linux/arm64']
  command('sentinel-volume-create',['docker','volume','create','--label',label,volume]);created=True
  marker=secrets.token_hex(20)
  def sentinel(name,code):return command(name,['docker','run','--rm','--label',label,'--network','none','--memory','128m','--cpus','.5','--read-only','--cap-drop','ALL','--mount','type=volume,src='+volume+',dst=/sentinel',image,'python3','-c',code])
  sentinel('sentinel-write',"from pathlib import Path;Path('/sentinel/value').write_text('"+marker+"')")
  with tempfile.TemporaryDirectory(prefix='maps-p03-bootstrap-') as temp:
   target=Path(temp)
   for name in ['Self-Hosted Maps Server Prompt.md','maps-deep-research-report.md','.gitignore']:shutil.copyfile(ROOT/name,target/name)
   user=target/'unrelated-user-work.txt';user.write_text('preserve this unrelated work\n');before={p.name:sha(p) for p in target.iterdir() if p.is_file()}
   for attempt in range(2):command('isolated-bootstrap-'+str(attempt),[sys.executable,str(ROOT/'scripts/dev/bootstrap.py'),'--root',str(target)])
   after={p.name:sha(p) for p in target.iterdir() if p.is_file()}
   if before!=after:raise ValueError('Bootstrap changed existing bytes')
   untracked,_=command('isolated-untracked-preserved',['git','-C',str(target),'status','--porcelain'])
   if 'unrelated-user-work.txt' not in untracked:raise ValueError('Existing unrelated work not preserved')
   (run/'bootstrap-preservation.json').write_text(json.dumps({'runs':2,'files_before_sha256':before,'files_after_sha256':after,'unrelated_work_preserved':True,'sentinel_volume':volume},indent=2)+'\n')
  observed,_=sentinel('sentinel-read-after',"from pathlib import Path;print(Path('/sentinel/value').read_text())")
  if observed.strip()!=marker:raise ValueError('Independent sentinel volume changed')
  report['sentinel_volume_preserved']=True
  command('workspace-bootstrap',[sys.executable,'scripts/dev/bootstrap.py'])
  staged,_=command('staging-check',['git','diff','--cached','--name-only'])
  if staged.strip():raise ValueError('Foundation must not stage files')
  paths,_=command('source-candidate-files',['git','ls-files','--cached','--others','--exclude-standard'])
  unsafe=[p for p in paths.splitlines() if (ROOT/p).is_file() and ((ROOT/p).stat().st_size>10_000_000 or p.startswith(('data/originals/','.tools/','data/inbox/')) or '/HumanResponsibility/resources/' in p and not p.endswith('/.gitkeep'))]
  if unsafe:raise ValueError('Raw/large artifact eligible for accidental add: '+str(unsafe))
  report['raw_data_git_exclusion_passed']=True
  for name in ['apps/web','tools/api-types']:
   command(name.replace('/','-')+'-locked-install',['npm','--prefix',name,'ci','--ignore-scripts','--no-audit','--no-fund','--cache',str(ROOT/'.tools/npm-cache')],timeout=120)
  generated=ROOT/'apps/web/src/api-schema.d.ts';before=sha(generated);command('generate-types',['npm','--prefix','apps/web','run','contract:generate'])
  if sha(generated)!=before:raise ValueError('Committed/generated API declaration drift')
  command('web-build',['npm','--prefix','apps/web','run','build'])
  httpfile=run/'http-observations.jsonl';httpfile.touch(mode=0o600)
  raw,_=command('go-race-tests',[go,'test','-race','-count=1','-json','./...'],command_env=dict(env,MAPS_HTTP_EVIDENCE=str(httpfile)),timeout=120)
  events=[json.loads(x) for x in raw.splitlines() if x.startswith('{')];report['go_test_pass_events']=sum(e.get('Action')=='pass' and 'Test' in e for e in events);report['go_test_top_level_methods_passed']=sum(e.get('Action')=='pass' and 'Test' in e and '/' not in e['Test'] for e in events)
  command('http-json-schema',['node','scripts/dev/check_http_contract.mjs',str(httpfile)])
  report['actual_http_observations']=len(httpfile.read_text().splitlines())
  command('go-vet',[go,'vet','./...']);formatted,_=command('gofmt',['gofmt','-l','cmd','internal'],command_env=dict(env,PATH=str(Path(go).parent)+os.pathsep+env['PATH']))
  if formatted.strip():raise ValueError('Go formatting differs')
  for kind in ['edge','spatial','routing']:command('compile-'+kind,[go,'build','-trimpath','-buildvcs=false','-o',str(runtime/('maps-'+kind)),'./cmd/maps-'+kind])
  report['binary_sha256']={p.name:sha(p) for p in runtime.iterdir() if p.is_file()}
  report['outcome']='passed_local_foundation'
 except Exception as exc:errors.append(type(exc).__name__+': '+str(exc));report['outcome']='failed'
 finally:
  if created:
   actual,_=command('sentinel-owned-label',['docker','volume','inspect','--format','{{index .Labels "mapsservice.p03.run"}}',volume],required=False)
   if actual.strip()==rid:command('sentinel-remove',['docker','volume','rm',volume],required=False)
   else:errors.append('Sentinel cleanup label mismatch')
  report['finished_at_utc']=datetime.datetime.now(datetime.timezone.utc).isoformat()
  inputs=[Path(__file__),ROOT/'scripts/dev/bootstrap.py',ROOT/'scripts/dev/generate_api_types.mjs',ROOT/'scripts/dev/check_http_contract.mjs',ROOT/'.gitignore',ROOT/'.editorconfig',ROOT/'.gitattributes',ROOT/'config/toolchain/foundation.json',ROOT/'config/technology/P02-candidates.json',ROOT/'go.mod',ROOT/'go.sum',ROOT/'contracts/openapi/maps-v1.json']
  inputs+=list((ROOT/'cmd').rglob('*.go'))+list((ROOT/'internal').rglob('*.go'))+[p for p in (ROOT/'apps/web/src').iterdir() if p.is_file()]+[ROOT/'apps/web'/name for name in ['package.json','package-lock.json','tsconfig.json','vite.config.ts','index.html']]+[ROOT/'tools/api-types'/name for name in ['package.json','package-lock.json']]
  report['inputs_sha256']={str(p.relative_to(ROOT)):sha(p) for p in inputs if p.is_file()};report['artifacts_sha256']={p.name:sha(p) for p in run.iterdir() if p.is_file()};(run/'report.json').write_text(json.dumps(report,indent=2)+'\n')
 print(json.dumps({'evidence':str(run.relative_to(ROOT)),'outcome':report['outcome'],'errors':errors,'http_observations':report.get('actual_http_observations'),'go_top_level_methods':report.get('go_test_top_level_methods_passed')},indent=2));return bool(errors)
if __name__=='__main__':raise SystemExit(main())
