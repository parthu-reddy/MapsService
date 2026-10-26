#!/usr/bin/env python3
"""One batch: durable search jobs plus measured larger routing/tile/search builds."""
from pathlib import Path
import argparse,datetime as dt,hashlib,json,subprocess,sys,time
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/implementation'))
from fixture_diagnostics import stage_event
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def current(p):
 d=json.loads(p.read_text())
 return d['status']=='passed' and not d['errors'] and all(sha(ROOT/n)==h for n,h in d['inputs_sha256'].items()) and all(sha(p.parent/n)==h for n,h in d['artifacts_sha256'].items())
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--resume',type=Path);ap.add_argument('--tile-tiny',type=Path);a=ap.parse_args();rid=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');out=ROOT/'evidence/P04/search-scale-runs'/rid;out.mkdir(parents=True)
 previous=json.loads(a.resume.read_text()).get('reports',{}) if a.resume else {}
 if a.tile_tiny:previous['tile_tiny']=str(a.tile_tiny.resolve().relative_to(ROOT))
 report=dict(status='running',errors=[],reports={},commands=[],inputs_sha256={str(Path(__file__).relative_to(ROOT)):sha(Path(__file__))},production_ready=False,scope='Combined four-item batch: durable inactive Nominatim jobs and larger owned synthetic routing/tile/search workloads, exact-current shared compiled prerequisites and isolated mutable attempts. Source/actual regional/national/operator/publication/India/device/production/full original/whole-unit acceptance remains open.')
 def save():
  report['artifacts_sha256']={p.name:sha(p) for p in out.iterdir() if p.is_file() and p.name!='report.json'};(out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
 started=time.monotonic();save()
 try:
  for name in ['tile_tiny','search_tiny','routing_tiny','routing_large','tile_large','search_large']:
   if name in previous and current(ROOT/previous[name]):report['reports'][name]=previous[name];report['commands'].append(dict(name=name,kind='reused_exact_current_inputs_and_artifacts',report=previous[name]));save();continue
   compiled=report['reports'].get('tile_tiny')
   if name=='tile_tiny':argv=['python3','scripts/implementation/probe_engine_jobs.py','--workload','tiles']
   elif name.startswith('search_'):argv=['python3','scripts/implementation/probe_search_jobs.py','--compiled',compiled,'--places','2' if name=='search_tiny' else '12100']
   else:argv=['python3','scripts/implementation/probe_engine_jobs.py','--reuse-focused',compiled,'--workload',{'routing_tiny':'tiny','routing_large':'regional','tile_large':'tiles-large'}[name]]+(['--grid-side','300'] if name=='routing_large' else [])
   clock=time.monotonic();stage_event(out,rid,name,'started',operation='combined_build_batch')
   with (out/(name+'.stdout')).open('w') as stdout,(out/(name+'.stderr')).open('w') as stderr:
    p=subprocess.run(argv,cwd=ROOT,text=True,stdout=stdout,stderr=stderr,timeout=1500)
   report['commands'].append(dict(name=name,argv=argv,exit_code=p.returncode,elapsed_seconds=time.monotonic()-clock));raw=(out/(name+'.stdout')).read_text();result=json.loads(raw);report['reports'][name]=result['evidence'];save();stage_event(out,rid,name,'completed',operation='combined_build_batch',exit_code=p.returncode,elapsed_seconds=time.monotonic()-clock,error_kind='none' if not p.returncode else 'child_failed')
   if p.returncode or not current(ROOT/result['evidence']):raise ValueError(name+' failed; first evidence retained')
  for name,p in report['reports'].items():
   d=json.loads((ROOT/p).read_text())
   for n,h in d['inputs_sha256'].items():
    if n in report['inputs_sha256'] and report['inputs_sha256'][n]!=h:raise ValueError('mixed source closure '+n)
    report['inputs_sha256'][n]=h
  report['batch_items_passed']=['durable_search_jobs','larger_routing_build','larger_tile_build','larger_search_build']
 except Exception as e:report['errors'].append(type(e).__name__+': '+str(e))
 report.update(status='failed' if report['errors'] else 'passed',elapsed_seconds=time.monotonic()-started);save();print(json.dumps(dict(status=report['status'],evidence=str((out/'report.json').relative_to(ROOT)),errors=report['errors']),indent=2));return bool(report['errors'])
if __name__=='__main__':raise SystemExit(main())
