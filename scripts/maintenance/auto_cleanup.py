#!/usr/bin/env python3
"""Low-space maintenance coordinator; delegate deletion only to verified policies."""
from pathlib import Path
import argparse,datetime as dt,fcntl,hashlib,json,os,shutil,sys,time
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'scripts/maintenance'),str(ROOT/'scripts/dev')]
import cleanup
from owned_process import run as owned_run,install_cancellation

class MaintenanceDeferred(Exception):
 pass

def sha(path):
 with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def proposal(root,receipt):
 if receipt.get('status')!='passed' or receipt.get('apply') is not False:
  raise ValueError('unpassed_audit')
 items=[{'relative_path':r['path']} for r in receipt.get('filesystem',[]) if r.get('action')=='proposed']
 for item in items:
  n=item['relative_path']
  if n not in cleanup.CACHES and not cleanup.SCHEMA.fullmatch(n):raise ValueError('audit_path_not_allowlisted')
 return {'root':str(root),'items':items}

def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--apply',action='store_true');ap.add_argument('--min-free-gib',type=float,default=25);ap.add_argument('--max-clone-files',type=int,default=200);args=ap.parse_args()
 if not 10<=args.min_free_gib<=100 or not 1<=args.max_clone_files<=1000:ap.error('Require 10–100 GiB and 1–1000 clone files')
 install_cancellation();started=time.monotonic();rid=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');out=ROOT/'evidence/maintenance/automatic-cleanup'/rid;out.mkdir(parents=True);before=shutil.disk_usage(ROOT).free
 report={'status':'running','run_id':rid,'apply':args.apply,'free_bytes_before':before,'minimum_free_bytes':int(args.min_free_gib*2**30),'commands':[],'errors':[],'scope':'Project-local cache/successful-scratch cleanup and byte-preserving APFS sharing of exact old duplicate builds/artifacts. Existing ownership/reference/open-file/mount/age guards remain. No original data, failed evidence, toolchains, active services, shared Docker cache or unrelated projects removed.'}
 lock=None
 def step(name,script,flags):
  at=time.monotonic();argv=[sys.executable,str(ROOT/script),*flags];result=owned_run(argv,cwd=ROOT,timeout=900,grace=15);(out/(name+'.stdout')).write_text(result.stdout);(out/(name+'.stderr')).write_text(result.stderr);report['commands'].append({'stage':name,'argv':argv,'exit_code':result.returncode,'elapsed_seconds':round(time.monotonic()-at,3)})
  # Each existing runner ends with its own JSON receipt pointer; build reclamation
  # also writes progress JSON lines before that object.
  raw=result.stdout;value=None
  decoder=json.JSONDecoder()
  for i,ch in enumerate(raw):
   if ch!='{':continue
   try:
    candidate,end=decoder.raw_decode(raw[i:])
    if not raw[i+end:].strip():value=candidate;break
   except json.JSONDecodeError:continue
  if not isinstance(value,dict):raise ValueError(name+'_receipt_unavailable')
  path=Path(value.get('evidence',''))
  if not path.is_absolute():path=ROOT/path
  if path.is_symlink():raise ValueError(name+'_unsafe_receipt')
  path=path.resolve()
  if not path.is_relative_to(ROOT/'evidence/maintenance') or path.is_symlink():raise ValueError(name+'_unsafe_receipt')
  data=json.loads(path.read_text());report.setdefault('receipts',[]).append({'path':str(path.relative_to(ROOT)),'sha256':sha(path),'status':data.get('status')})
  if result.returncode:
   if any(e in ['active_workspace_runner','BlockingIOError','process_visibility_incomplete','open_file_visibility_incomplete'] or 'MapsService build/runner activity' in e or 'Workspace became busy' in e for e in data.get('errors',[])):
    report['deferred_stage']=name
    inspection=any(e in ['process_visibility_incomplete','open_file_visibility_incomplete'] for e in data.get('errors',[]))
    raise MaintenanceDeferred('process_visibility_incomplete' if inspection else 'workspace_became_busy_or_locked')
   raise ValueError(name+'_failed')
  if value.get('status')!='passed':raise ValueError(name+'_receipt_unavailable')
  return path,data
 try:
  lock=(ROOT/'.tools/maintenance-auto.lock').open('a');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
  if before>=report['minimum_free_bytes']:report['status']='not_needed'
  else:
   busy=cleanup.busy_processes(ROOT)
   if busy:report.update(status='deferred_busy',busy_processes=busy)
   else:
    path,audit=step('cache-audit','scripts/maintenance/cleanup.py',['--docker','--completed-scratch']);p=proposal(ROOT,audit);p.update(source_audit=str(path.relative_to(ROOT)),source_sha256=sha(path));approved=out/'approved-cache-paths.json';approved.write_text(json.dumps(p,indent=2)+'\n')
    if not args.apply:report['status']='audited'
    else:
     step('cache-apply','scripts/maintenance/cleanup.py',['--apply','--docker','--completed-scratch','--approved-report',str(approved)])
     if shutil.disk_usage(ROOT).free<report['minimum_free_bytes']:
      path,audit=step('duplicate-audit','scripts/maintenance/audit_builds.py',['--retained-artifacts'])
      if audit.get('groups'):step('duplicate-apply','scripts/maintenance/reclaim_builds.py',['--audit',str(path),'--apply','--max-files',str(args.max_clone_files)])
     if shutil.disk_usage(ROOT).free<report['minimum_free_bytes']:
      path,audit=step('image-audit','scripts/maintenance/cleanup_images.py',[])
      if audit.get('candidates'):step('image-apply','scripts/maintenance/cleanup_images.py',['--apply','--approved-report',str(path)])
     report['status']='passed'
 except BlockingIOError:report['status']='deferred_locked'
 except MaintenanceDeferred as deferred:report['status']='deferred_inspection' if str(deferred)=='process_visibility_incomplete' else 'deferred_busy'
 except BaseException as error:
  report['status']='failed';report['errors'].append(str(error) if isinstance(error,ValueError) else type(error).__name__)
 finally:
  if lock:lock.close()
  report.update(free_bytes_after=shutil.disk_usage(ROOT).free,elapsed_seconds=round(time.monotonic()-started,3));report['observed_free_bytes_change']=report['free_bytes_after']-before;report['below_target']=report['free_bytes_after']<report['minimum_free_bytes'];report['inputs_sha256']={str(p.relative_to(ROOT)):sha(p) for p in [Path(__file__),ROOT/'scripts/maintenance/cleanup.py',ROOT/'scripts/maintenance/reclaim_builds.py',ROOT/'scripts/maintenance/audit_builds.py',ROOT/'scripts/maintenance/cleanup_images.py']};(out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
  state=ROOT/'.tools/maintenance-auto-state.json';temp=state.with_suffix('.tmp');temp.write_text(json.dumps({'last_run':str((out/'report.json').relative_to(ROOT)),'status':report['status'],'free_bytes':report['free_bytes_after'],'checked_at':dt.datetime.now(dt.timezone.utc).isoformat()},indent=2)+'\n');os.replace(temp,state)
  print(json.dumps({'status':report['status'],'evidence':str((out/'report.json').relative_to(ROOT)),'free_gib':round(report['free_bytes_after']/2**30,2),'observed_change_gib':round(report['observed_free_bytes_change']/2**30,2),'errors':report['errors']},indent=2))
 return report['status']=='failed'
if __name__=='__main__':raise SystemExit(main())
