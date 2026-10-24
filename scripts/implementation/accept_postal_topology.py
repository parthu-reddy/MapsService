#!/usr/bin/env python3
"""Accept only a complete, current bounded W06 experiment, never real-source coverage."""
from pathlib import Path
import argparse,datetime,hashlib,json,sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from phase0_contracts import evidence_errors
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('report');ap.add_argument('--refresh',action='store_true',help='Preserve previous canonical bytes in history before updating the recorder proof');args=ap.parse_args();path=(ROOT/args.report).resolve();path.relative_to(ROOT/'evidence/P02/postal-topology');proof=json.loads(path.read_text())
 if proof['outcome']!='passed_bounded_topology_geodesy_and_query_measurement' or proof['errors']:raise ValueError('Experiment must pass')
 for name,value in proof['inputs_sha256'].items():
  if sha(ROOT/name)!=value:raise ValueError('Input changed '+name)
 for name,value in proof['artifacts_sha256'].items():
  if sha(path.parent/name)!=value:raise ValueError('Artifact changed '+name)
 if proof['topology_cases']!=19 or proof['directed_classifications']!=38 or not proof['canonical_ewkb_unchanged']:raise ValueError('Required fixture coverage missing')
 if proof['sample_counts']['rows']!=902 or proof['benchmark']['counts']!={'bbox_candidates':25,'exact_matches':25}:raise ValueError('Required measurement counts missing')
 if len(proof['benchmark']['warm_execution_ms'])!=20:raise ValueError('Warm distribution missing')
 trackerpath=ROOT/'docs/implementation-plan/PLAN-TRACKER.json';statepath=ROOT/'execution/STATE.json';tracker=json.loads(trackerpath.read_text());state=json.loads(statepath.read_text());work={r['id']:r for r in tracker['work_packages']}
 for dep in work['P02-W06']['dependencies']:
  if work[dep]['status']!='locally_verified':raise ValueError('Incomplete predecessor '+dep)
 target=ROOT/work['P02-W06']['evidence_target']
 if target.exists() and not args.refresh:raise ValueError('Canonical proof exists; use explicit --refresh to preserve/version before update')
 inputs={**proof['inputs_sha256'],str(path.relative_to(ROOT)):sha(path),str(Path(__file__).relative_to(ROOT)):sha(Path(__file__))}
 manifest={'schema_version':1,'id':'P02-W06','status':'passed','scope':'Engineering experiment: exact synthetic topology, independent WGS84 metric oracle and bounded spatial sample query measurements. No postal product, actual Indian source quality or national capacity acceptance.','command':['.tools/topology-oracle/bin/python','scripts/implementation/probe_postal_topology.py'],'started_at_utc':proof['started_at_utc'],'finished_at_utc':proof['finished_at_utc'],'inputs_sha256':inputs,'artifacts':[{'path':str(p.relative_to(ROOT)),'sha256':sha(p)} for p in path.parent.iterdir() if p.is_file()],'limitations':['Emulated linux/amd64 PostGIS on local arm64; no native production benchmark.','Database shared buffers were reset by process/container restart with a persistent fixture volume; OS/VM cache was not evicted.','Synthetic geometry only. No source admission, complete P02 or application acceptance.']}
 problems=evidence_errors(ROOT,manifest,inputs)
 if problems:raise ValueError(str(problems))
 def preserve(dest):
  if dest.exists():
   history=dest.parent/'history';history.mkdir(exist_ok=True);(history/(sha(dest)+'.json')).write_bytes(dest.read_bytes())
 target.parent.mkdir(parents=True,exist_ok=True);preserve(target);target.write_text(json.dumps(manifest,indent=2)+'\n');work['P02-W06'].update(status='locally_verified',execution_note='19 frozen cases / 38 directed classifications, six independent GeographicLib metric checks and bounded cold-process/warm PostGIS plans verified; emulation/cache/sample scope explicit.');state['work_packages']['P02-W06']={'id':'P02-W06','status':'locally_verified','input_sha256':inputs,'evidence_path':str(target.relative_to(ROOT)),'evidence':[str(target.relative_to(ROOT)),str(path.relative_to(ROOT))],'implementation_completed_at_utc':proof['finished_at_utc']}
 for cid,artifact in [('P02-T014','topology-results.json'),('P02-T015','metric-results.json'),('P02-T016','benchmark.json')]:
  folder=ROOT/'evidence/P02/scenarios'/cid;folder.mkdir(parents=True,exist_ok=True);preserve(folder/'manifest.json');(folder/'manifest.json').write_text(json.dumps({**manifest,'id':cid},indent=2)+'\n');state['scenarios'][cid]={'status':'passed','scope':'engineering_topology_geodesy_measurement','evidence_path':str((folder/'manifest.json').relative_to(ROOT)),'run_id':proof['run_id']}
 state['updated_at_utc']=datetime.datetime.now(datetime.timezone.utc).isoformat();trackerpath.write_text(json.dumps(tracker,indent=2,ensure_ascii=False)+'\n');statepath.write_text(json.dumps(state,indent=2)+'\n');print('P02-W06 and P02-T014/T015/T016 locally verified from current real PostGIS experiment')
if __name__=='__main__':main()
