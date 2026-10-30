#!/usr/bin/env python3
"""Bind historical proofs to exact old bytes after regional source continuation.
Never changes scenario/package status, commands, historical hashes or acceptance.
"""
from pathlib import Path
import argparse,copy,datetime as dt,hashlib,json,os,subprocess,sys,time
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'scripts/testing'),str(ROOT/'scripts/implementation')]
from audit_prerequisites import ObservedFiles
from review_maps_core import supported,audit_manifest,record_errors

FILES=ObservedFiles(ROOT)
def sha(p):
 return FILES.sha(str(p.resolve().relative_to(ROOT)))
def write(p,d):
 # Preserve the compact execution-record representation as well as its data.
 raw=json.dumps(d,separators=(',',':')) if p==ROOT/'execution/STATE.json' else json.dumps(d,indent=2)
 q=p.with_name(p.name+'.pending');q.write_text(raw+'\n');os.replace(q,p)
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--baseline',type=Path,required=True);ap.add_argument('--apply',action='store_true');a=ap.parse_args();started=time.monotonic();base=a.baseline.resolve();baseline=json.load(open(base/'baseline.json'));rid=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');out=ROOT/'evidence/P13/regional-history'/rid;out.mkdir(parents=True);state=json.load(open(ROOT/'execution/STATE.json'));rows=[];snapshots={};changes={};errors=[];pending=[]
 def snapshot(n,want):
  if (n,want) in snapshots:return snapshots[(n,want)]
  candidates=[base/'proofs'/(n+'.snapshot'),base/'sources'/(n+'.snapshot')]
  for p in candidates:
   if p.is_file() and sha(p)==want:snapshots[(n,want)]=p;return p
  p=out/'sources'/(n+'.'+want[:12]+'.snapshot');p.parent.mkdir(parents=True,exist_ok=True);result=subprocess.run(['git','show',baseline['git_head']+':'+n],cwd=ROOT,capture_output=True)
  if result.returncode or hashlib.sha256(result.stdout).hexdigest()!=want:
   candidates=[]
   # Append-only owner records can be recovered exactly from an authenticated
   # prefix. The historical digest must match; never guess a truncation.
   if n.endswith('.md') and (ROOT/n).is_file():
    raw=(ROOT/n).read_bytes();digest=hashlib.sha256();length=0
    for line in raw.splitlines(keepends=True):
     digest.update(line);length+=len(line)
     if digest.hexdigest()==want:
      p.write_bytes(raw[:length]);snapshots[(n,want)]=p;return p
    # Current owner checklists/validation prepend a status block after their
    # unchanged title. Recover only a candidate matching the exact old digest.
    lines=raw.splitlines(keepends=True)
    for start in range(2,min(len(lines),200)):
     candidate=b''.join(lines[:2]+lines[start:])
     if hashlib.sha256(candidate).hexdigest()==want:
      p.write_bytes(candidate);snapshots[(n,want)]=p;return p
   for _,_,_,_,manifest,_ in rows:
    candidates += [ROOT/k for k,h in manifest['inputs_sha256'].items() if h==want]
    candidates += [ROOT/x['path'] for x in manifest['artifacts'] if x['sha256']==want]
   inventory=subprocess.run(['rg','--files','-uu','evidence','-g','*'+Path(n).name+'.snapshot'],cwd=ROOT,capture_output=True,text=True)
   candidates += [ROOT/k for k in inventory.stdout.splitlines()]
   for candidate in candidates:
    if candidate.is_file() and sha(candidate)==want:snapshots[(n,want)]=candidate;return candidate
   raise ValueError('exact_historical_bytes_unavailable:'+n)
  p.write_bytes(result.stdout);snapshots[(n,want)]=p;return p
 try:
  for group in ['work_packages','scenarios']:
   for wid,row in state[group].items():
    if not supported(row):continue
    name=row['evidence_path'];p=ROOT/name;m=json.load(open(p));old=sha(p)
    # Every canonical manifest is snapshotted before considering mutations, so
    # parent references cannot start pointing at a rewritten child.
    oldpath=out/'proofs'/(name+'.snapshot');oldpath.parent.mkdir(parents=True,exist_ok=True);oldpath.write_bytes(p.read_bytes());snapshots[(name,old)]=oldpath;rows.append((group,wid,row,name,m,oldpath))
  canonical={n for _,_,_,n,_,_ in rows}
  for group,wid,row,name,m,oldpath in rows:
   original=copy.deepcopy(m);moved=[]
   for n,h in list(m['inputs_sha256'].items()):
    if not (ROOT/n).is_file() or sha(ROOT/n)!=h:
     replacement=str(snapshot(n,h).relative_to(ROOT));del m['inputs_sha256'][n];m['inputs_sha256'][replacement]=h;moved.append(dict(path=n,sha256=h,snapshot=replacement))
   for item in m['artifacts']:
    n,h=item['path'],item['sha256']
    if n in canonical or not (ROOT/n).is_file() or sha(ROOT/n)!=h:
     replacement=str(snapshot(n,h).relative_to(ROOT));item['path']=replacement;moved.append(dict(path=n,sha256=h,snapshot=replacement))
   if moved:
    note='Historical source/artifact paths now resolve exact retained bytes after the independent regional development continuation. Historical commands/results/statuses are unchanged and not rerun or promoted by this metadata maintenance.'
    m['limitations'].append(note);receipt=out/(wid+'.json');write(receipt,dict(scope=note,previous_manifest=str(oldpath.relative_to(ROOT)),moves=moved,historical_commands_reexecuted=False));m['artifacts'] += [dict(path=str(oldpath.relative_to(ROOT)),sha256=sha(oldpath)),dict(path=str(receipt.relative_to(ROOT)),sha256=sha(receipt))]
    # Work-package mirrors are required. Scenario mirrors are optional legacy
    # summaries: preserve an existing one, but do not duplicate full closures
    # into every scenario record while retaining all hashes in its manifest.
    if group=='work_packages' or 'input_sha256' in row:row['input_sha256']=m['inputs_sha256']
    pending.append((ROOT/name,m));changes[wid]=moved
  files=FILES
  for group,wid,row,name,m,oldpath in rows:
   issues=audit_manifest(files,m)+record_errors(group,row,m)
   if issues:errors.extend(wid+': '+e for e in issues)
  if files.stable_errors():raise ValueError('files_changed_during_audit')
  if errors:raise ValueError('prospective_historical_closure_failed')
  if a.apply:
   for p,m in pending:write(p,m)
   write(ROOT/'execution/STATE.json',state)
  result=dict(status='passed',applied=a.apply,canonical_proofs=len(rows),changed_proofs=len(changes),changes=changes,errors=[],original_documents_preserved=all(sha(ROOT/n)==h for n,h in baseline['original_documents_sha256'].items()),scope='Historical exact-byte preservation only. Current regional native/browser proof is separate; no original acceptance promotion.')
 except Exception as e:result=dict(status='failed',errors=errors+[str(e)],applied=False)
 result['elapsed_seconds']=time.monotonic()-started;result['unique_hashed_files']=len(FILES.observed);write(out/'report.json',result);print(json.dumps(dict(status=result['status'],report=str(out/'report.json'),changed_proofs=result.get('changed_proofs'),errors=result['errors'])),flush=True);return result['status']!='passed'
if __name__=='__main__':raise SystemExit(main())
