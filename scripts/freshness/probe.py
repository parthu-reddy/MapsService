#!/usr/bin/env python3
"""Render source clocks from actual retained owned worker success/failure checkpoints."""
from pathlib import Path
import argparse,datetime as dt,hashlib,json,os,signal,socket,subprocess,sys,time,urllib.request
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'scripts/dev'),str(ROOT/'scripts/testing')]
from owned_process import run as owned_run,install_cancellation
from go_closure import project_inputs

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--roads-report',type=Path,required=True);ap.add_argument('--output',type=Path,required=True);a=ap.parse_args();out=a.output.resolve();out.relative_to(ROOT/'evidence');out.mkdir(parents=True,exist_ok=False);install_cancellation();started=time.monotonic();commands=[];errors=[];children=[]
 go=ROOT/'.tools/go/go1.27.5-darwin-arm64/go/bin/go';env=dict(os.environ,GOTOOLCHAIN='local',GOTELEMETRY='off',GOMAXPROCS='2',GOFLAGS='-mod=readonly -p=2',GOPATH=str(ROOT/'.tools/go-path'),GOCACHE=str(ROOT/'.tools/go-cache'),PLAYWRIGHT_BROWSERS_PATH=str(ROOT/'.tools/playwright-browsers'),MAPS_E2E_RUN_DIR=str(out/'browser'))
 sources=[Path(__file__),ROOT/'tests/e2e/freshness.config.ts',ROOT/'tests/e2e/work-dashboard/freshness.spec.ts',ROOT/'tests/e2e/package-lock.json',ROOT/'tests/e2e/package.json',ROOT/'tests/e2e/playwright.config.ts',*project_inputs(ROOT,str(go),env,['./cmd/maps-work-dashboard'])];inputs={str(p.relative_to(ROOT)):sha(p) for p in sources};artifacts=[]
 def ref(p):return dict(path=str(p.relative_to(ROOT)),sha256=sha(p))
 def call(name,argv,timeout=60):
  at=time.monotonic();r=owned_run([str(x) for x in argv],cwd=ROOT,env=env,timeout=timeout);(out/(name+'.stdout')).write_text(r.stdout);(out/(name+'.stderr')).write_text(r.stderr);commands.append(dict(argv=[str(x) for x in argv],exit_code=r.returncode,duration_seconds=time.monotonic()-at));
  if r.returncode:raise ValueError(name+'_failed')
 try:
  parent=a.roads_report.resolve();parent.relative_to(ROOT/'evidence/P10/road-runs');d=json.loads(parent.read_text());assert d['outcome']=='passed_road_bindings' and not d['errors']
  drift=[]
  for n,h in d['inputs_sha256'].items():
   if sha(ROOT/n)!=h:
    snapshot=parent.parent/'inputs'/(n+'.snapshot')
    assert n.endswith('_test.go') and not n.startswith('internal/roads/') and snapshot.is_file() and sha(snapshot)==h,n
    drift.append(n);artifacts.append(ref(snapshot))
  if drift:
   current=out/'roads.test';cross=dict(env,CGO_ENABLED='0',GOOS='linux',GOARCH='arm64');old=env;env=cross
   call('current-native-identity',[go,'test','-tags','integration','-c','-o',current,'./internal/roads'],120);env=old
   assert sha(current)==d['binary_sha256']['roads.test'],'actual_compiled_roads_changed'
   artifacts.append(ref(current));(out/'exact-binary-reuse.json').write_text(json.dumps(dict(status='passed',changed_external_test_sources=drift,current_linux_test_sha256=sha(current),retained_native_test_sha256=d['binary_sha256']['roads.test'],scope='Non-owning test-only inventory drift; fresh compiled binary matches the executed native binary exactly. Every historical source hash/snapshot remains retained.'),indent=2)+'\n')
  for n,h in d['artifacts_sha256'].items():assert sha(parent.parent/n)==h,n
  evidence=parent.parent/'results/freshness-report.json';seed=json.loads(evidence.read_text());assert seed['status']=='passed' and seed['after']['last_success_at']==seed['before']['last_success_at'] and seed['after']['latest_attempt_status']=='failed'
  jobs=parent.parent/'results/freshness-owned/jobs';state={str(p.relative_to(ROOT)):sha(p) for p in jobs.rglob('*') if p.is_file()};artifacts += [ref(parent),ref(evidence)] + [ref(ROOT/n) for n in state]
  config=out/'config.json';config.write_text(json.dumps(dict(clocks=seed['clocks'],workspace=str(jobs),owner=seed['owner']))+'\n');artifacts.append(ref(config))
  call('race',[go,'test','-race','-count=1','./internal/freshness','./internal/jobs','./internal/workdashboard','./cmd/maps-work-dashboard'],90)
  binary=out/'maps-work-dashboard';call('build',[go,'build','-trimpath','-buildvcs=false','-o',binary,'./cmd/maps-work-dashboard']);artifacts.append(ref(binary))
  with socket.socket() as sock:sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
  origin='http://127.0.0.1:'+str(port);log=(out/'server.log').open('w');p=subprocess.Popen([str(binary),'--root',str(ROOT),'--port',str(port),'--freshness',str(config)],cwd=ROOT,env=env,stdout=log,stderr=log,start_new_session=True);children.append((p,log))
  for _ in range(60):
   if p.poll() is not None:raise ValueError('server_exit')
   try:
    with urllib.request.urlopen(origin+'/api/freshness',timeout=1) as response:body=json.load(response)
    break
   except OSError:time.sleep(.1)
  else:raise ValueError('readiness_timeout')
  assert body['last_success_at']==seed['after']['last_success_at'] and body['latest_attempt_status']=='failed'
  env['MAPS_WORK_DASHBOARD_ORIGIN']=origin;call('browser',['node','tests/e2e/node_modules/@playwright/test/cli.js','test','--config','tests/e2e/freshness.config.ts'],90)
  report=json.loads((out/'browser/playwright.json').read_text());assert report['stats']['expected']==1 and all(report['stats'][k]==0 for k in ['unexpected','flaky','skipped'])
  for n,h in {**inputs,**state}.items():assert sha(ROOT/n)==h,n
 except Exception as e:errors.append(str(e) if isinstance(e,(ValueError,AssertionError)) else type(e).__name__)
 finally:
  for p,log in reversed(children):
   try:os.killpg(p.pid,signal.SIGTERM)
   except ProcessLookupError:pass
   try:p.wait(timeout=5)
   except subprocess.TimeoutExpired:os.killpg(p.pid,signal.SIGKILL);p.wait()
   log.close()
 report=dict(status='failed' if errors else 'passed',operation='freshness_probe',stage='complete',run_id=out.name,inputs_sha256=inputs,artifacts=list({p['path']:p for p in [*artifacts,*[ref(p) for p in out.rglob('*') if p.is_file()]]}.values()),commands=commands,errors=errors,duration_seconds=time.monotonic()-started,production_ready=False,scope='Current read-only dashboard and actual durable worker success/failure projection; prior owned native invocation/restart provenance remains separate. No source admission, Java or production activation.')
 (out/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(dict(status=report['status'],evidence=str((out/'report.json').relative_to(ROOT)),errors=errors)));return bool(errors)
if __name__=='__main__':raise SystemExit(main())
