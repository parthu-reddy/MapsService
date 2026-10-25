#!/usr/bin/env python3
"""Verify configured public startup and affected regressions; preserve attempts."""
from pathlib import Path
import argparse, datetime as dt, hashlib, json, os, subprocess, sys, time
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/dev'))
from owned_process import run as owned_run, install_cancellation
sys.path.insert(0,str(ROOT/'scripts/implementation'))
from fixture_diagnostics import stage_event

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def now(): return dt.datetime.now(dt.timezone.utc).isoformat()
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--shared',action='store_true');a=ap.parse_args()
 rid=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');out=ROOT/'evidence/P13/startup-verification'/rid;out.mkdir(parents=True)
 go=ROOT/'.tools/go/go1.27.2-darwin-arm64/go/bin/go'
 env=dict(os.environ,GOTOOLCHAIN='local',GOTELEMETRY='off',GOFLAGS='-mod=readonly',GOPATH=str(ROOT/'.tools/go-path'),GOCACHE=str(ROOT/'.tools/go-cache'),GOMAXPROCS='2')
 files=[Path(__file__),go,ROOT/'go.mod',ROOT/'go.sum',ROOT/'AGENTS.md',ROOT/'docs/testing/AUTOMATION.md',ROOT/'scripts/dev/owned_process.py',ROOT/'scripts/implementation/fixture_diagnostics.py',ROOT/'scripts/releasecomposition/probe.py',ROOT/'scripts/releasepool/regress.py',ROOT/'tests/map/release.test.mjs',ROOT/'config/public-release.example.json',ROOT/'deploy/Dockerfile.release']
 files += [p for folder in ['internal','cmd','apps/web/src'] for p in (ROOT/folder).rglob('*') if p.is_file() and p.suffix in {'.go','.sql','.ts','.tsx','.css'}]
 inputs={str(p.relative_to(ROOT)):sha(p) for p in files}
 for name in inputs:
  if name.startswith('.tools/'):continue
  p=out/'sources'/(name+'.snapshot');p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((ROOT/name).read_bytes())
 report=dict(status='running',run_id=rid,started_at_utc=now(),inputs_sha256=inputs,commands=[],reports={},errors=[],selection=dict(shared=a.shared,automatic_retries=0,browser_executions=30 if a.shared else 0),scope='Strict configured startup/failure privacy, runtime bootstrap decoding and existing release/pool behavior. Optional two synthetic Chromium helper checks, 28 unconfigured Chromium/Firefox root/subpath foundation cells and current CI/lifecycle/packaging. Native normal-process/live-browser proof is recorded separately. No source/India/device/operator/distributed/production or whole-unit acceptance.',production_ready=False)
 started=time.monotonic();install_cancellation()
 def write(): (out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
 def call(name,argv,timeout=120):
  at=now();clock=time.monotonic();stage_event(out,rid,name,'started',operation='public_startup_verification')
  try:
   p=owned_run([str(x) for x in argv],cwd=ROOT,env=env,timeout=timeout,grace=15);stdout,stderr,code=p.stdout,p.stderr,p.returncode
  except subprocess.TimeoutExpired as exc:
   stdout=exc.stdout.decode(errors='replace') if isinstance(exc.stdout,bytes) else exc.stdout or '';stderr='bounded verification timeout';code=124
  (out/(name+'.stdout')).write_text(stdout);(out/(name+'.stderr')).write_text(stderr)
  report['commands'].append(dict(name=name,argv=[str(x) for x in argv],exit_code=code,started_at_utc=at,elapsed_seconds=round(time.monotonic()-clock,3)))
  stage_event(out,rid,name,'completed',operation='public_startup_verification',exit_code=code,elapsed_seconds=time.monotonic()-clock,error_kind='none' if code==0 else 'deadline_exceeded' if code==124 else 'command_failed');write()
  if code: raise ValueError(name+' failed; first output retained')
  return stdout
 write()
 try:
  call('public-model',['node','--test','tests/map/release.test.mjs'],30)
  call('focused-race',[go,'test','-race','-count=1','-timeout=75s','-v','./internal/releasegraph','./internal/releasepool','./internal/releasestartup','./cmd/maps-release'],120)
  call('integration-compile',[go,'test','-tags','integration','-run','^$','-count=1','-timeout=90s','./internal/releasepool','./internal/releasestartup','./cmd/maps-release'],105)
  call('vet',[go,'vet','-tags','integration','./internal/releasegraph','./internal/releasepool','./internal/releasestartup','./cmd/maps-release'],105)
  for selected,name,argv,timeout in [(a.shared,'synthetic',['python3','scripts/releasepool/browser.py','--workspace','--project','chromium-desktop'],240),(a.shared,'foundation',['python3','scripts/e2e/foundation.py','--project','chromium-desktop','--project','firefox-desktop'],300),(a.shared,'shared',['python3','scripts/releasepool/regress.py','--job','lifecycle','--job','packaging'],600)]:
   if not selected:continue
   raw=call(name,argv,timeout);child=json.loads(raw[raw.rfind('\n{')+1:] if '\n{' in raw else raw)
   if child.get('status')!='passed' and not str(child.get('outcome','')).startswith('passed_'):raise ValueError('unpassed child '+name)
   path=ROOT/child['evidence'];path=path if path.name=='report.json' else path/'report.json';doc=json.loads(path.read_text())
   if any(sha(ROOT/n)!=h for n,h in doc.get('inputs_sha256',{}).items()) or any(sha(path.parent/n)!=h for n,h in doc.get('artifacts_sha256',{}).items()):raise ValueError('child drift '+name)
   report['reports'][name]=str(path.relative_to(ROOT));report.setdefault('reports_sha256',{})[name]=sha(path)
  report['status']='passed'
 except Exception as exc: report['errors'].append(type(exc).__name__+': '+str(exc));report['status']='failed'
 finally:
  if any(sha(ROOT/n)!=h for n,h in inputs.items()):report['errors'].append('input drift');report['status']='failed'
  report.update(finished_at_utc=now(),elapsed_seconds=round(time.monotonic()-started,3),artifacts_sha256={str(p.relative_to(out)):sha(p) for p in out.rglob('*') if p.is_file() and p!=out/'report.json'});write()
 print(json.dumps(dict(status=report['status'],evidence=str((out/'report.json').relative_to(ROOT)),elapsed_seconds=report['elapsed_seconds'],errors=report['errors']),indent=2),flush=True)
 return report['status']!='passed'
if __name__=='__main__':raise SystemExit(main())
