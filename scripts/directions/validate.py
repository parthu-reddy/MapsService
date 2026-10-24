#!/usr/bin/env python3
"""Run current W05 acceptance inventories sequentially with isolated resource lifetimes."""
from pathlib import Path
import argparse,datetime as dt,hashlib,json,subprocess,sys
ROOT=Path(__file__).resolve().parents[2]
from harness import checked
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 parser=argparse.ArgumentParser();parser.add_argument("--reuse-graph",type=Path);parser.add_argument('--resume',type=Path);args=parser.parse_args()
 run=ROOT/'evidence/P09/directions-validation'/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');run.mkdir(parents=True)
 commands=[];reports={};errors=[];reused={};previous=json.loads(args.resume.read_text()) if args.resume else {};files=[Path(__file__),ROOT/'scripts/directions/harness.py',ROOT/'scripts/directions/probe.py',ROOT/'scripts/directions/browser.py']
 files += [p for folder in ['internal/routing','internal/routinggraph','apps/web/src/map','tests/e2e/directions'] for p in (ROOT/folder).rglob('*') if p.is_file()]
 inputs={str(p.relative_to(ROOT)):sha(p) for p in files}
 sequence=[('model',['node','--test','tests/map/directions.test.mjs'],30),('routes',[sys.executable,'scripts/directions/probe.py'],2600),('maproot',[sys.executable,'scripts/mapexperience/probe.py'],1000),('mapsubpath',[sys.executable,'scripts/mapexperience/probe.py','--base','/maps-service/'],1000),('explorerroot',[sys.executable,'scripts/postalexplorer/probe.py'],1100),('explorersubpath',[sys.executable,'scripts/postalexplorer/probe.py','--base','/maps-service/'],1100),('foundation',[sys.executable,'scripts/e2e/foundation.py'],1000),('regressions',[sys.executable,'scripts/directions/regressions.py'],1800)]
 if args.reuse_graph:sequence[1][1].extend(['--reuse-graph',str(args.reuse_graph)])
 for name,argv,timeout in sequence:
  if name!='model' and name in previous.get('reports',{}):
   path=ROOT/previous['reports'][name];d=json.loads(path.read_text())
   if d.get('status')=='passed':
    value=checked(path);children={}
    for child in value.get('browser_reports',[]):children[child]=checked(ROOT/child).get('capture_only_revalidation',{})
    if child:=value.get('rendered_report'):children[child]=checked(ROOT/child).get('capture_only_revalidation',{})
    reports[name]=str(path.relative_to(ROOT));reused[name]=dict(report=reports[name],sha256=sha(path),capture_only_revalidation=value.get('capture_only_revalidation',{}),children=children)
    print(json.dumps(dict(reused=name,evidence=reports[name],scope='Original passed inventory, all input and artifact hashes checked; only recorded capture timeout delta allowed.')),flush=True);continue
  print(json.dumps(dict(started=name,run=str(run.relative_to(ROOT)))),flush=True);at=dt.datetime.now(dt.timezone.utc).isoformat()
  try:p=subprocess.run(argv,cwd=ROOT,capture_output=True,text=True,timeout=timeout);out,err,code=p.stdout,p.stderr,p.returncode
  except subprocess.TimeoutExpired as e:out=e.stdout or b'';out=out.decode() if isinstance(out,bytes) else out;err='bounded validation timeout';code=124
  (run/(name+'.stdout')).write_text(out);(run/(name+'.stderr')).write_text(err);commands.append(dict(name=name,argv=argv,exit_code=code,started_at_utc=at,finished_at_utc=dt.datetime.now(dt.timezone.utc).isoformat()))
  if name!='model':
   values=[];offset=0
   while offset<len(out):
    i=out.find('{',offset)
    if i<0:break
    try:value,end=json.JSONDecoder().raw_decode(out[i:]);values.append(value);offset=i+end
    except ValueError:offset=i+1
   if values:
    rel=values[-1].get('evidence','');reports[name]=rel if rel.endswith('/report.json') else rel+'/report.json'
   else:errors.append('missing report '+name)
  if code:errors.append(name+' failed; retained attempt');break
  print(json.dumps(dict(completed=name,evidence=reports.get(name))),flush=True)
 if inputs!={str(p.relative_to(ROOT)):sha(p) for p in files}:errors.append('inputs changed during validation')
 report=dict(status='failed' if errors else 'passed',errors=errors,reports=reports,commands=commands,reused_reports=reused,resumed_from=str(args.resume) if args.resume else None,inputs_sha256=inputs,artifacts_sha256={str(p.relative_to(run)):sha(p) for p in run.iterdir() if p.is_file()},scope='Sequential inventories; exact passed inventories may be reused after hash verification with only retained screenshot timeout delta. No automatic retries, no shared application state injection, no original scenario/source/physical device/production acceptance.')
 (run/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(dict(status=report['status'],evidence=str((run/'report.json').relative_to(ROOT)),errors=errors)),flush=True);return bool(errors)
if __name__=='__main__':sys.exit(main())
