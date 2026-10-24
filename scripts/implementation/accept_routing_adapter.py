#!/usr/bin/env python3
"""Record the current Go routing experiment only after its native assertions pass."""
from pathlib import Path
import argparse,hashlib,json,sys
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'tools'))
from phase0_contracts import evidence_errors
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('report');a=ap.parse_args();path=(ROOT/a.report).resolve();path.relative_to(ROOT/'evidence/P02/routing-adapter');proof=json.loads(path.read_text())
 if proof['outcome']!='passed_go_adapter_native_routing_identity_and_ambiguity' or proof['errors'] or not proof['actual']['passed'] or not all(c['passed'] for c in proof['actual']['checks']):raise ValueError('Actual native experiment must pass')
 for name,value in proof['inputs_sha256'].items():
  if sha(ROOT/name)!=value:raise ValueError('Stale input '+name)
 for name,value in proof['artifacts_sha256'].items():
  if sha(path.parent/name)!=value:raise ValueError('Stale raw artifact '+name)
 trackerpath=ROOT/'docs/implementation-plan/PLAN-TRACKER.json';statepath=ROOT/'execution/STATE.json';tracker=json.loads(trackerpath.read_text());state=json.loads(statepath.read_text());work={r['id']:r for r in tracker['work_packages']};wid='P02-W04'
 for dep in work[wid]['dependencies']:
  if work[dep]['status']!='locally_verified':raise ValueError('Unaccepted predecessor '+dep)
 target=ROOT/work[wid]['evidence_target']
 if target.exists():raise ValueError('Preserve/version existing canonical proof explicitly')
 inputs={**proof['inputs_sha256'],str(path.relative_to(ROOT)):sha(path),str(Path(__file__).relative_to(ROOT)):sha(Path(__file__))};manifest={'schema_version':1,'id':wid,'status':'passed','scope':'Native-engine Go candidate: real profile routes/matrix, protobuf ordered directed partial/repeated edges, graph release and conservative parallel/flyover ambiguity. No public product API, actual Indian coverage or production release.','command':['python3','scripts/implementation/probe_routing_adapter.py'],'started_at_utc':proof['started_at_utc'],'finished_at_utc':proof['finished_at_utc'],'inputs_sha256':inputs,'artifacts':[{'path':str(p.relative_to(ROOT)),'sha256':sha(p)} for p in path.parent.rglob('*') if p.is_file()],'limitations':['Native protobuf float32 fractions are preserved, not exact real-world or survey measurements.','Actual fixture graph IDs are small; identifiers above JavaScript safe range are tested with a synthetic protobuf uint64 fixture.','Matching confidence alone never authorises a road binding; exact intent/current grants/production release activation remain later application work.','Native arm64 fixture experiment; no native amd64 production capacity or general national compatibility claim.']}
 if problems:=evidence_errors(ROOT,manifest,inputs):raise ValueError(str(problems))
 target.parent.mkdir(parents=True,exist_ok=True);target.write_text(json.dumps(manifest,indent=2)+'\n');work[wid].update(status='locally_verified',execution_note='Go adapter, native protobuf precision/uint64 transport, partial/repeated directed walk, explicit engine endpoints/units and conservative ambiguity verified on tiny graphs.');state['work_packages'][wid]={'id':wid,'status':'locally_verified','evidence_path':str(target.relative_to(ROOT)),'evidence':[str(target.relative_to(ROOT)),str(path.relative_to(ROOT))],'input_sha256':inputs,'implementation_completed_at_utc':proof['finished_at_utc']}
 for cid in ['P02-T008','P02-T009','P02-T010']:
  dest=ROOT/'evidence/P02/scenarios'/cid/'manifest.json';dest.parent.mkdir(parents=True,exist_ok=True);dest.write_text(json.dumps({**manifest,'id':cid},indent=2)+'\n');state['scenarios'][cid]={'status':'passed','scope':'engineering_routing_candidate','evidence_path':str(dest.relative_to(ROOT)),'run_id':proof['run_id']}
 trackerpath.write_text(json.dumps(tracker,indent=2,ensure_ascii=False)+'\n');statepath.write_text(json.dumps(state,indent=2)+'\n');print('P02-W04 / T008 T009 T010 locally verified; W05 is now eligible')
if __name__=='__main__':main()
