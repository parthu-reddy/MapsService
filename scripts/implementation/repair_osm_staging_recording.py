#!/usr/bin/env python3
"""Preserve nested canonical artifact bytes during staging evidence continuations."""
from pathlib import Path
import argparse,copy,datetime as dt,difflib,hashlib,json,sys,time
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/testing'));sys.path.insert(0,str(ROOT/'scripts/implementation'))
from audit_prerequisites import ObservedFiles
from review_maps_core import supported,audit_manifest
from fixture_diagnostics import stage_event
SCOPE='Metadata-only correction of nested canonical artifact locators and current owning documentation. Exact historical child-manifest bytes/hashes remain in immutable snapshots; current child proof scope/status and all original runtime commands/outcomes remain unchanged. Regional staging/native/shared results are reused with their exact unchanged inputs; this correction adds no runtime, source, India or production acceptance.'
SOURCE_NAMES=['docs/development/COMMON-PITFALLS.md','phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/implementation.md']

def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def write(p,d):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(d,indent=2)+'\n')
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--baseline',type=Path);ap.add_argument('--prepare',action='store_true');ap.add_argument('--apply',action='store_true');a=ap.parse_args();clock=time.monotonic();rid=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
 if a.prepare:
  out=ROOT/'evidence/P04/osm-staging-nested-baseline'/rid;out.mkdir(parents=True);s=json.load(open(ROOT/'execution/STATE.json'));proofs={};inputs={}
  for g in ['work_packages','scenarios']:
   for row in s[g].values():
    if supported(row):
     name=row['evidence_path'];p=ROOT/name;proofs[name]=sha(p);q=out/'proofs'/(name+'.snapshot');q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(p.read_bytes())
  for name in [*SOURCE_NAMES,'execution/STATE.json','execution/CHECKPOINT.json']:
   p=ROOT/name;inputs[name]=sha(p);q=out/'sources'/(name+'.snapshot');q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(p.read_bytes())
  write(out/'baseline.json',dict(status='passed',run_id=rid,inputs_sha256=inputs,proofs_sha256=proofs));print(out.relative_to(ROOT));return 0
 if a.baseline is None:ap.error('--baseline required')
 base=a.baseline.resolve();before=json.loads((base/'baseline.json').read_text());out=ROOT/'evidence/P04/osm-staging-nested-recording'/rid;out.mkdir(parents=True);files=ObservedFiles(ROOT);(out/'repair.py.snapshot').write_bytes(Path(__file__).read_bytes());report=dict(status='failed',errors=[],scope=SCOPE,command=[sys.executable,*sys.argv],inputs_sha256={str(Path(__file__).relative_to(ROOT)):sha(Path(__file__))},production_ready=False);originals={};published={}
 def rel(p):return str(p.resolve().relative_to(ROOT))
 try:
  state=json.load(open(ROOT/'execution/STATE.json'));cp=json.load(open(ROOT/'execution/CHECKPOINT.json'))
  for name,d in [('execution/STATE.json',state),('execution/CHECKPOINT.json',cp)]:
   if d!=json.loads((base/'sources'/(name+'.snapshot')).read_text()):raise ValueError('concurrent tracking change')
  for n,h in before['proofs_sha256'].items():
   if files.sha(n)!=h:raise ValueError('concurrent proof change '+n)
  reviewed={}
  for name in SOURCE_NAMES:
   old=before['inputs_sha256'][name];snapshot=base/'sources'/(name+'.snapshot')
   if files.sha(rel(snapshot))!=old:raise ValueError('source snapshot mismatch')
   current=files.sha(name);diff=out/'diffs'/(name+'.diff');diff.parent.mkdir(parents=True,exist_ok=True);diff.write_text(''.join(difflib.unified_diff(snapshot.read_text().splitlines(True),(ROOT/name).read_text().splitlines(True),fromfile='before nested repair',tofile='current')))
   reviewed[name]=dict(before=old,after=current,snapshot=rel(snapshot),diff=rel(diff))
  historical=[base,ROOT/'evidence/P04/osm-stage-integrity-baseline/20261025T134516.698472Z',ROOT/'evidence/P04/osm-stage-baseline/20261025T130115.575318Z']
  def old_child(name,want):
   for parent in historical:
    for p in [parent/'proofs'/(name+'.snapshot'),parent/'proofs'/name]:
     if p.is_file() and files.sha(rel(p))==want:return rel(p)
   raise ValueError('exact old canonical artifact unavailable '+name)
  pending=[];relocations=[]
  for group in ['work_packages','scenarios']:
   for wid,row in state[group].items():
    if not supported(row):continue
    path=ROOT/row['evidence_path'];m=json.loads(path.read_text());updated=copy.deepcopy(m);delta={}
    for name,want in m['inputs_sha256'].items():
     current=files.sha(name)
     if current==want:continue
     if name not in reviewed or reviewed[name]['before']!=want or reviewed[name]['after']!=current:raise ValueError('unreviewed input delta '+name)
     delta[name]=reviewed[name];updated['inputs_sha256'][name]=current
    moved=[]
    for artifact in updated['artifacts']:
     name=artifact['path'];want=artifact['sha256']
     if name in before['proofs_sha256']:
      dest=old_child(name,want);artifact['path']=dest;moved.append(dict(previous_path=name,retained_path=dest,sha256=want))
     elif name in delta:
      if delta[name]['before']!=want:raise ValueError('unreviewed old source artifact')
      artifact['path']=delta[name]['snapshot']
    if not delta and not moved:continue
    oldparent=base/'proofs'/(row['evidence_path']+'.snapshot');receipt=out/(wid+'.json');write(receipt,dict(scope=SCOPE,previous_manifest=rel(oldparent),previous_sha256=files.sha(rel(oldparent)),source_changes=delta,artifact_relocations=moved,historical_commands_reexecuted=False))
    updated['inputs_sha256'][str(Path(__file__).relative_to(ROOT))]=sha(Path(__file__));updated['finished_at_utc']=dt.datetime.now(dt.timezone.utc).isoformat();updated['limitations'].append(SCOPE)
    updated['artifacts'].extend([dict(path=rel(oldparent),sha256=files.sha(rel(oldparent))),dict(path=rel(receipt),sha256=files.sha(rel(receipt)))])
    for d in delta.values():updated['artifacts'].append(dict(path=d['snapshot'],sha256=d['before']))
    pending.append((wid,row,path,updated));relocations.extend(moved)
  for index,(wid,_,_,m) in enumerate(pending,1):
   if errors:=audit_manifest(files,m):raise ValueError(wid+': '+str(errors))
   if index%25==0:stage_event(out,rid,'canonical_closures','progress',operation='osm_staging_nested_recording',proofs_checked=index,elapsed_seconds=time.monotonic()-clock)
  if errors:=files.stable_errors():raise ValueError('unstable inputs '+str(errors))
  if a.apply:
   for _,row,p,m in pending:
    originals[p]=p.read_bytes();write(p,m);published[p]=p.read_bytes()
    if 'input_sha256' in row:row['input_sha256']=m['inputs_sha256']
   ref=dict(status='verified',receipt=rel(out/'report.json'),scope=SCOPE)
   state['osm_regional_staging_integrity_repair']=cp['osm_regional_staging_integrity_repair']=ref
   for name,d in [('execution/STATE.json',state),('execution/CHECKPOINT.json',cp)]:
    p=ROOT/name;originals[p]=p.read_bytes();write(p,d);published[p]=p.read_bytes()
  report.update(status='passed' if a.apply else 'prepared_without_writes',continued_proofs=len(pending),relocations=relocations,source_review=reviewed,preserved=dict(original_statuses=True,exact_old_child_hashes=True,unchanged_runtime=True))
 except (Exception,KeyboardInterrupt) as e:
  report['errors'].append(type(e).__name__+': '+str(e))
  for p in reversed(list(published)):
   if p.read_bytes()==published[p]:p.write_bytes(originals[p])
 report.update(elapsed_seconds=time.monotonic()-clock,artifacts_sha256={str(p.relative_to(out)):files.sha(rel(p)) for p in out.rglob('*') if p.is_file()});write(out/'report.json',report);print(json.dumps(dict(status=report['status'],evidence=rel(out/'report.json'),continued_proofs=report.get('continued_proofs'),relocations=len(report.get('relocations',[])),errors=report['errors']),indent=2));return bool(report['errors'])
if __name__=='__main__':raise SystemExit(main())
