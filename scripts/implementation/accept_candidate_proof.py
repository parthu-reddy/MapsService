#!/usr/bin/env python3
"""Accept only current, passing native candidate evidence with complete prerequisites."""
from pathlib import Path
import argparse,hashlib,json,sys
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'tools'))
from phase0_contracts import evidence_errors
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
DEFINITIONS={
 'P02-W05':('metadata-binding','passed_go_generic_metadata_native_interval_and_path_isolation','probe_metadata_bindings.py',['P02-T011','P02-T012','P02-T013','P02-T021'],'Generic Go experimental metadata persistence, directed fractional section enrichment and immutable selected-path scope; descriptive fields remain inert.'),
 'P02-W08':('routing-controls','passed_typed_native_controls_with_legality_and_current_state_guards','probe_routing_controls.py',['P02-T017','P02-T018','P02-T019','P02-T020','P02-T021'],'Explicit typed native vehicle/polygon/directed-cost controls compiled before pathfinding, with current approval/graph/time/revision gates. No production approval or application ACL claim.')}
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('work',choices=DEFINITIONS);ap.add_argument('report');a=ap.parse_args();folder,outcome,runner,cases,scope=DEFINITIONS[a.work];path=(ROOT/a.report).resolve();path.relative_to(ROOT/'evidence/P02'/folder);proof=json.loads(path.read_text())
 if proof['outcome']!=outcome or proof['errors'] or not proof['actual']['passed'] or not all(c['passed'] for c in proof['actual']['checks']):raise ValueError('Actual native candidate assertions must all pass')
 for name,value in proof['inputs_sha256'].items():
  if sha(ROOT/name)!=value:raise ValueError('Stale input '+name)
 for name,value in proof['artifacts_sha256'].items():
  if sha(path.parent/name)!=value:raise ValueError('Changed raw artifact '+name)
 trackerpath=ROOT/'docs/implementation-plan/PLAN-TRACKER.json';statepath=ROOT/'execution/STATE.json';tracker=json.loads(trackerpath.read_text());state=json.loads(statepath.read_text());work={r['id']:r for r in tracker['work_packages']}
 for dep in work[a.work]['dependencies']:
  if work[dep]['status']!='locally_verified':raise ValueError('Incomplete prerequisite '+dep)
 target=ROOT/work[a.work]['evidence_target']
 if target.exists():raise ValueError('Existing canonical work proof must be explicitly preserved/versioned')
 inputs={**proof['inputs_sha256'],str(path.relative_to(ROOT)):sha(path),str(Path(__file__).relative_to(ROOT)):sha(Path(__file__))};manifest={'schema_version':1,'id':a.work,'status':'passed','scope':scope,'command':['python3','scripts/implementation/'+runner],'started_at_utc':proof['started_at_utc'],'finished_at_utc':proof['finished_at_utc'],'inputs_sha256':inputs,'artifacts':[{'path':str(p.relative_to(ROOT)),'sha256':sha(p)} for p in path.parent.rglob('*') if p.is_file()],'limitations':['Tiny self-authored native-arm64 experiment only; no actual Indian source coverage, public product API or production acceptance.','Metadata persistence is an immutable local engineering store; application DB/revision publication/RBAC remain later owning work.','Fixture review/authorisation context tests contract gates; it does not implement real identity or grant revocation.','Native engine float32 precision is preserved, without claiming survey-exact fractional endpoints.']}
 if problems:=evidence_errors(ROOT,manifest,inputs):raise ValueError(str(problems))
 target.parent.mkdir(parents=True,exist_ok=True);target.write_text(json.dumps(manifest,indent=2)+'\n');work[a.work].update(status='locally_verified',execution_note=scope);state['work_packages'][a.work]={'id':a.work,'status':'locally_verified','evidence_path':str(target.relative_to(ROOT)),'evidence':[str(target.relative_to(ROOT)),str(path.relative_to(ROOT))],'input_sha256':inputs,'implementation_completed_at_utc':proof['finished_at_utc']}
 for cid in cases:
  dest=ROOT/'evidence/P02/scenarios'/cid/'manifest.json';dest.parent.mkdir(parents=True,exist_ok=True)
  if dest.exists():history=dest.parent/'history';history.mkdir(exist_ok=True);(history/(sha(dest)+'.json')).write_bytes(dest.read_bytes())
  dest.write_text(json.dumps({**manifest,'id':cid},indent=2)+'\n');state['scenarios'][cid]={'status':'passed','scope':'engineering_native_candidate','evidence_path':str(dest.relative_to(ROOT)),'run_id':proof['run_id']}
 trackerpath.write_text(json.dumps(tracker,indent=2,ensure_ascii=False)+'\n');statepath.write_text(json.dumps(state,indent=2)+'\n');print(a.work+' locally verified from current native candidate evidence')
if __name__=='__main__':main()
