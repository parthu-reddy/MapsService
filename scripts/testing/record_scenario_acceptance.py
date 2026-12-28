#!/usr/bin/env python3
"""Publish explicitly reviewed scenario receipts; never infer acceptance from names."""
from pathlib import Path
import argparse,datetime as dt,hashlib,json,re,sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/lib'))
from files import sha256 as sha
sys.path[:0]=[str(ROOT/'tools'),str(ROOT/'scripts/testing')]
from phase0_contracts import evidence_errors,safe_artifact
from audit_prerequisites import ObservedFiles

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--reviews',type=Path,required=True);ap.add_argument('--apply',action='store_true');a=ap.parse_args();a.reviews=a.reviews.resolve()
 tracker_path=ROOT/'docs/implementation-plan/PLAN-TRACKER.json';state_path=ROOT/'execution/STATE.json';versions={str(tracker_path.relative_to(ROOT)):sha(tracker_path),str(state_path.relative_to(ROOT)):sha(state_path)}
 tracker=json.loads(tracker_path.read_text());state=json.loads(state_path.read_text())
 policy_snapshot=ROOT/'evidence/acceptance/policy-snapshots'/versions[str(tracker_path.relative_to(ROOT))]/'PLAN-TRACKER.json.snapshot'
 policy_snapshot.parent.mkdir(parents=True,exist_ok=True)
 if not policy_snapshot.exists():policy_snapshot.write_bytes(tracker_path.read_bytes())
 if sha(policy_snapshot)!=versions[str(tracker_path.relative_to(ROOT))]:raise ValueError('changed_policy_snapshot')
 cases={};catalogues={}
 for name in tracker['scenario_catalogues']:
  path='docs/implementation-plan/'+name
  for case in json.loads((ROOT/path).read_text())['cases']:cases[case['id']]=case;catalogues[case['id']]=path
 ownership=json.loads((ROOT/tracker['scenario_ownership_path']).read_text());owners={x['scenario_id']:x['primary_unit_id'] for x in ownership['scenario_assignments']};units={u['id']:u for u in tracker['implementation_units']}
 excluded=set(tracker.get('acceptance_scope_overrides',{}).get('excluded_scenarios',{}))|set(tracker.get('identity_gateway_reuse',{}).get('scenario_dispositions',{}))
 files=ObservedFiles(ROOT);pending=[];documents={};seen=set()
 for review_path in sorted(a.reviews.glob('*.json')):
  review=json.loads(review_path.read_text());cid=review['scenario_id'];case=cases[cid]
  if cid in seen or cid in excluded or case['applicability']!='core':raise ValueError('duplicate_or_inactive_scenario:'+cid)
  seen.add(cid)
  if state['scenarios'].get(cid,{}).get('status')=='passed':raise ValueError('already_passed:'+cid)
  digest=hashlib.sha256(json.dumps(case,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
  if review['scenario_definition_sha256']!=digest:raise ValueError('changed_scenario:'+cid)
  for field in ['preconditions','steps','expected']:
   rows=review[field]
   if [r['requirement'] for r in rows]!=case[field] or any(r['verdict']!='demonstrated' or not r['observation'] for r in rows):raise ValueError('incomplete_review:'+cid+':'+field)
  if review.get('reviewed_by')!='Codex' or not review.get('limitations') or not review.get('proofs'):raise ValueError('missing_review_context:'+cid)
  inputs={catalogues[cid]:sha(ROOT/catalogues[cid]),str(review_path.relative_to(ROOT)):sha(review_path),str(Path(__file__).relative_to(ROOT)):sha(Path(__file__)),str(policy_snapshot.relative_to(ROOT)):sha(policy_snapshot),tracker['scenario_ownership_path']:sha(ROOT/tracker['scenario_ownership_path'])};artifacts=[]
  for proof in review['proofs']:
   path=safe_artifact(ROOT,proof['path'])
   if sha(path)!=proof['sha256']:raise ValueError('changed_proof:'+cid)
   data=json.loads(path.read_text())
   if data.get('status')!='passed' or data.get('errors'):raise ValueError('nonpassing_proof:'+cid)
   for name,want in data['inputs_sha256'].items():
    if files.sha(name)!=want:raise ValueError('stale_runtime_input:'+cid+':'+name)
    inputs[name]=want
   artifacts.append({'path':proof['path'],'sha256':proof['sha256']})
   proof_artifacts=data.get('artifacts')
   if proof_artifacts is None:proof_artifacts=[{'path':str(path.parent.relative_to(ROOT)/name),'sha256':want} for name,want in data['artifacts_sha256'].items()]
   for item in proof_artifacts:
    if files.sha(item['path'])!=item['sha256']:raise ValueError('changed_runtime_artifact:'+cid)
    artifacts.append(item)
  # Reviewed observations and extra independent oracles are mandatory artifacts.
  for item in review['observations']:
   if files.sha(item['path'])!=item['sha256']:raise ValueError('changed_observation:'+cid)
   artifacts.append(item)
  artifacts.append({'path':str(review_path.relative_to(ROOT)),'sha256':sha(review_path)})
  artifacts=list({x['path']:x for x in artifacts}.values())
  manifest=dict(schema_version=1,id=cid,status='passed',scope=review['scope'],command=review['command'],started_at_utc=review['started_at_utc'],finished_at_utc=review['finished_at_utc'],inputs_sha256=inputs,artifacts=artifacts,limitations=review['limitations'])
  issues=evidence_errors(ROOT,manifest,inputs,digest_file=lambda p:files.sha(str(p.relative_to(ROOT))))
  if issues:raise ValueError('invalid_evidence:'+cid+':'+str(issues))
  target=ROOT/f'evidence/{case["phase_id"]}/scenarios/{cid}/manifest.json'
  if target.exists():raise ValueError('existing_receipt_requires_preservation:'+cid)
  unit=units[owners[cid]]
  for key in ['checklist_path','validation_path']:
   name=unit[key]
   if name not in documents:versions[name]=sha(ROOT/name);documents[name]=(ROOT/name).read_text()
  name=unit['checklist_path'];pattern=r'(?m)^- \[ \] `'+re.escape(cid)+r'`'
  documents[name],count=re.subn(pattern,'- [x] `'+cid+'`',documents[name])
  if count!=1:raise ValueError('missing_unchecked_owner_row:'+cid)
  name=unit['validation_path'];anchor='<a id="'+cid.lower()+'"></a>';start=documents[name].index(anchor);end=documents[name].find('<a id="',start+len(anchor));end=len(documents[name]) if end<0 else end
  block=documents[name][start:end];block,count=re.subn(r'\*\*Status:\*\* planned / not run\.',f'**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/{case["phase_id"]}/scenarios/{cid}/manifest.json).',block,count=1)
  if count!=1:raise ValueError('unexpected_owner_status:'+cid)
  documents[name]=documents[name][:start]+block+documents[name][end:]
  state['scenarios'][cid]={'status':'passed','scope':review['scope'],'evidence_path':str(target.relative_to(ROOT)),'run_id':review['run_id']}
  pending.append((target,manifest))
 if not pending:raise ValueError('no_reviewed_scenarios')
 if files.stable_errors() or any(sha(ROOT/name)!=want for name,want in versions.items()):raise ValueError('inputs_changed_during_review')
 if a.apply:
  for path,data in pending:path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(data,indent=2)+'\n')
  for name,body in documents.items():(ROOT/name).write_text(body)
  (ROOT/'execution/STATE.json').write_text(json.dumps(state,separators=(',',':'))+'\n')
 print(json.dumps({'status':'passed','applied':a.apply,'scenarios':sorted(seen),'count':len(pending),'hashing':{'unique_files':len(files.cache)},'production_ready':False},indent=2))
if __name__=='__main__':main()
