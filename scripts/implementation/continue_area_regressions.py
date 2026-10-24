#!/usr/bin/env python3
"""Selective continuation of a frozen area regression composition; retain failures."""
from pathlib import Path
import datetime as dt
import hashlib
import json
import subprocess
import sys
import traceback
ROOT=Path(__file__).resolve().parents[2]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 original=ROOT/sys.argv[1];old=json.loads(original.read_text());source=ROOT/old['source_directory']
 run=ROOT/'evidence/P08/regression-continuation'/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');run.mkdir(parents=True)
 report=dict(status='in_progress',commands=[],errors=[],reports=dict(old['reports']),source_directory=old['source_directory'],frozen_source_sha256=old['frozen_source_sha256'],original_failed_report=str(original.relative_to(ROOT)),original_failed_report_sha256=sha(original),scope='Selective lifecycle/packaging retry on the same frozen composition; first functional eight-case lifecycle pass failed its unrelated-container preservation check. Existing passing database/area/full-CI results are reused, not rerun. Current authority regressions execute sequentially before the fresh preservation inventory.')
 try:
  steps=[('permissions','probe_permissions.py',source),('controls','probe_controls.py',source),('lifecycle','probe_lifecycle.py',source),('hygiene','probe_repository_hygiene.py',source)]
  if len(sys.argv)>2:
   reuse_path=ROOT/sys.argv[2];reuse=json.loads(reuse_path.read_text())
   for kind in ['permissions','controls']:
    p=ROOT/reuse['reports'][kind];r=json.loads(p.read_text())
    if r['status']!='passed' or r.get('errors') or len(r['cases_passed'])!=10:raise ValueError('Cannot reuse incomplete authority result')
    report['reports'][kind]=reuse['reports'][kind]
   report['reused_authority_report']=str(reuse_path.relative_to(ROOT))
   steps=[('hygiene','probe_repository_hygiene.py',source),('lifecycle','probe_lifecycle.py',source)]
  for kind,script,cwd in steps:
   argv=['python3','scripts/implementation/'+script];start=dt.datetime.now(dt.timezone.utc).isoformat()
   p=subprocess.run(argv,cwd=cwd,text=True,capture_output=True,timeout=600)
   (run/(kind+'.stdout')).write_text(p.stdout);(run/(kind+'.stderr')).write_text(p.stderr)
   report['commands'].append(dict(name=kind,argv=argv,cwd=str(cwd),exit_code=p.returncode,started_at_utc=start,finished_at_utc=dt.datetime.now(dt.timezone.utc).isoformat()))
   if p.returncode:raise ValueError(kind+' failed; original output retained')
   v=json.loads(p.stdout[p.stdout.find('{'):]);rel=v['evidence'];q=cwd/(rel if rel.endswith('/report.json') else rel+'/report.json');report['reports'][kind]=str(q.relative_to(ROOT));print(json.dumps(dict(completed=kind,evidence=report['reports'][kind])),flush=True)
  # Keep every original report and source file byte intact. Copy reports next
  # to their originals with only input paths remapped to the archived source.
  for kind in ['database','areas','ci','permissions','controls','lifecycle','hygiene']:
   p=ROOT/report['reports'][kind];d=json.loads(p.read_text());d['inputs_sha256']={str((source/n).relative_to(ROOT)):h for n,h in d['inputs_sha256'].items()}
   d['source_relocation']=dict(original_report=str(p.relative_to(ROOT)),original_report_sha256=sha(p),source_directory=old['source_directory'],note='Original report and source bytes preserved; this copy remaps relative input paths to the frozen source only. No rerun or source change is implied.')
   q=p.with_name('area-current-report.json');q.write_text(json.dumps(d,indent=2)+'\n');report['reports'][kind]=str(q.relative_to(ROOT))
  prefixes=('internal/areas/','internal/access/','internal/platform/database/','config/contracts/limits.v1.json','config/contracts/metadata.v1.json')
  report['current_area_database_inputs_match']=all(sha(ROOT/n)==h for n,h in old['frozen_source_sha256'].items() if n.startswith(prefixes))
  report['shared_dependencies_preserved']=all(sha(ROOT/n)==h for n,h in old['shared_dependencies_sha256_before'].items())
  if not report['current_area_database_inputs_match'] or not report['shared_dependencies_preserved']:raise ValueError('Current area source or shared dependency drift')
  report['status']='passed'
 except Exception as exc:
  report['status']='failed';report['errors'].append(str(exc));(run/'failure.txt').write_text(traceback.format_exc())
 finally:
  report['finished_at_utc']=dt.datetime.now(dt.timezone.utc).isoformat();report['artifacts_sha256']={p.name:sha(p) for p in run.iterdir() if p.is_file() and p.name!='report.json'};(run/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(dict(status=report['status'],evidence=str((run/'report.json').relative_to(ROOT)),errors=report['errors']),indent=2),flush=True)
 return report['status']!='passed'
if __name__=='__main__':raise SystemExit(main())
