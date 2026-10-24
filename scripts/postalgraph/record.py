#!/usr/bin/env python3
"""Record current graph proof and refresh only measured affected predecessors."""
from pathlib import Path
import argparse,datetime as dt,hashlib,json,shutil,sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from phase0_contracts import evidence_errors
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def checked(path):
 d=json.loads(path.read_text())
 if not (d.get('status')=='passed' or d.get('passed') is True or d.get('outcome')=='passed_database_foundation') or d.get('errors'):raise ValueError('failed report '+str(path))
 for n,h in d['inputs_sha256'].items():
  if sha(ROOT/n)!=h:raise ValueError('report input drift '+n)
 for n,h in d['artifacts_sha256'].items():
  if sha(path.parent/n)!=h:raise ValueError('report artifact drift '+n)
 return d
def main():
 ap=argparse.ArgumentParser(description=__doc__)
 for n in ['graph','regressions','baseline']:ap.add_argument('--'+n,type=Path,required=True)
 a=ap.parse_args();a.baseline=a.baseline.resolve();paths={n:getattr(a,n).resolve() for n in ['graph','regressions']};reports={n:checked(p) for n,p in paths.items()}
 if len(reports['graph']['cases_passed'])!=8:raise ValueError('incomplete graph inventory')
 for n,p in reports['regressions']['reports'].items():paths[n]=ROOT/p;reports[n]=checked(paths[n])
 if set(reports['regressions']['reports'])!={'postal','database','import','telemetry','lifecycle','hygiene','ci'}:raise ValueError('incomplete regression inventory')
 if len(reports['postal']['cases_passed'])!=9 or len(reports['database']['integration_cases_passed'])!=6 or len(reports['import']['cases_passed'])!=10:raise ValueError('incomplete native regression cases')
 observed=json.loads((paths['graph'].parent/'results/graph.json').read_text())
 if len(observed['measurements'])!=28:raise ValueError('incomplete frozen oracle set')
 tiny=next(c for c in observed['measurements'] if c['id']=='tiny_positive_edge')['actual']
 if tiny['relation']!='EDGE_NEIGHBOUR' or not 0<tiny['shared_border_m']<.005:raise ValueError('tiny edge threshold regression')
 old=json.loads((a.baseline/'execution/STATE.json').read_text());oldcp=json.loads((a.baseline/'execution/CHECKPOINT.json').read_text());basehash=json.loads((a.baseline/'hashes.json').read_text())
 sp=ROOT/'execution/STATE.json';cp=ROOT/'execution/CHECKPOINT.json';tp=ROOT/'docs/implementation-plan/PLAN-TRACKER.json'
 state=json.loads(sp.read_text());checkpoint=json.loads(cp.read_text());tracker=json.loads(tp.read_text());work={w['id']:w for w in tracker['work_packages']}
 for n in ['Self-Hosted Maps Server Prompt.md','maps-deep-research-report.md']:
  if sha(ROOT/n)!=basehash[n]:raise ValueError('original source drift')
 if state['scenarios']!=old['scenarios'] or checkpoint['active_release']!=oldcp['active_release'] or checkpoint['active_resources']!=oldcp['active_resources']:raise ValueError('scenario/release/resource drift')
 if any(work[w]['status']!='locally_verified' for w in ['P07-W01','P02-W06']) or work['P07-W02']['status']!='planned':raise ValueError('unexpected work state')
 now=dt.datetime.now(dt.timezone.utc).isoformat();stamp=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');audit=ROOT/'evidence/P07/graph-acceptance'/stamp;audit.mkdir(parents=True)
 for p in [sp,cp,tp]:shutil.copyfile(p,audit/p.name)
 inputs={};artifacts={}
 for n,d in reports.items():
  inputs.update(d['inputs_sha256']);artifacts[str(paths[n].relative_to(ROOT))]=sha(paths[n])
  artifacts.update({str((paths[n].parent/p).relative_to(ROOT)):h for p,h in d['artifacts_sha256'].items()})
 for p in [Path(__file__),ROOT/'docs/development/POSTAL-GRAPH.md',ROOT/'Self-Hosted Maps Server Prompt.md',ROOT/'maps-deep-research-report.md']:inputs[str(p.relative_to(ROOT))]=sha(p)
 for p in a.baseline.rglob('*'):
  if p.is_file():artifacts[str(p.relative_to(ROOT))]=sha(p)
 for folder in ['graph-runs','graph-record-attempts']:
  for p in (ROOT/'evidence/P07'/folder).rglob('*.json'):artifacts[str(p.relative_to(ROOT))]=sha(p)
 reuse=('P07-W02 adds an operator-only bounded synthetic graph builder, CLI and additive migration 0010. '
        'Only the two existing database test files change: catalogue acceptance is now ten migrations and injected/future migration guards use version eleven. '
        'Eight current graph inventories (28 frozen pair fixtures/56 directions), nine postal HTTPS/API inventories, six database, ten postal import, native telemetry/lifecycle/packaging and current local CI pass. '
        'Existing source/import/engine/identity/browser implementation is unchanged; historical behavior evidence and artifacts are reused in their original scope. '
        'No new rendered journey, original scenario status, actual-source rights/India coverage, active release, national capacity or production acceptance is claimed. '
        'Concurrent test-runtime optimization is separately owned and is not reclassified as this graph work.')
 allowed={'internal/platform/database/database_test.go','internal/platform/database/native_integration_test.go'};prepared=[]
 for group in ['work_packages','scenarios']:
  for key,row in state[group].items():
   accepted=row.get('status') in ['passed','locally_verified'] or row.get('maps_implementation',{}).get('status')=='verified'
   if not accepted or not row.get('evidence_path'):continue
   path=ROOT/row['evidence_path'];prior=json.loads(path.read_text());drift={n:dict(before=h,after=sha(ROOT/n)) for n,h in prior['inputs_sha256'].items() if sha(ROOT/n)!=h}
   if not drift:continue
   if set(drift)-allowed or any(basehash[n]!=v['before'] for n,v in drift.items()):raise ValueError('unexpected predecessor drift '+key+str(list(drift)))
   for artifact in prior['artifacts']:
    if sha(ROOT/artifact['path'])!=artifact['sha256']:raise ValueError('historical artifact changed')
   backup=audit/'previous-proofs'/group/key/'manifest.json';backup.parent.mkdir(parents=True);backup.write_bytes(path.read_bytes())
   context=audit/(key+'-refresh.json');context.write_text(json.dumps(dict(id=key,changed_inputs=drift,previous_manifest=str(backup.relative_to(ROOT)),previous_manifest_sha256=sha(backup),reports={n:str(p.relative_to(ROOT)) for n,p in paths.items()},scope=reuse),indent=2)+'\n');rel=str(context.relative_to(ROOT))
   value={**prior,'finished_at_utc':now,'command':[sys.executable,*sys.argv],'inputs_sha256':{**prior['inputs_sha256'],**{n:v['after'] for n,v in drift.items()},'internal/platform/database/sql/migrations/0010_postal_graph_builds.sql':sha(ROOT/'internal/platform/database/sql/migrations/0010_postal_graph_builds.sql'),rel:sha(context)},'artifacts':[*prior['artifacts'],dict(path=str(backup.relative_to(ROOT)),sha256=sha(backup)),dict(path=rel,sha256=sha(context)),*[dict(path=str(p.relative_to(ROOT)),sha256=sha(p)) for p in paths.values()]],'limitations':[*prior['limitations'],reuse]}
   if errors:=evidence_errors(ROOT,value,value['inputs_sha256']):raise ValueError(str(errors))
   prepared.append((group,key,row,path,value))
 limitations=[reuse,'This builder intentionally refuses all admitted-labelled snapshots until actual source/quality admission is implemented; only synthetic read models can be built. Graph completeness is distinct from source completeness. There is no active pointer or production publication.',
  'First cancelled-context connection loss and high-vertex OR-plan statement timeout remain failed. The passing run includes early cancellation, blocked-lock cancellation and split index-path enumeration. No full original scenario statuses are advanced; current supporting procedures are mapped in OG11 validation.',
  'Hard engineering bounds: 128 codes/boundaries, 20000 vertices, 2048 candidates, 20-second context, 15-second statement and 3-second lock wait. SHARE input/table graph locks are local engineering choices; no national build or serving-load capacity is inferred.',
  'Geography <=3m diagnostics use the pinned engine reported 1e-8m distance; the 3.001m broad-phase candidate margin does not change the inclusive final threshold. Independent GeographicLib expected metrics use a 2e-6m verification tolerance.',
  'No frontend bundle or API schema changes. Prior rendered browser evidence is reused only for unchanged frontend behavior; the other chat owns test-runtime changes. Graph/native dependency checks are not rendered E2E.']
 scope='Locally verified P07-W02 bounded immutable synthetic postal graph generation: exact edges/corners, operator-only quality/proximity findings, independent metric oracles and atomic/concurrent/idempotent build checks.'
 proof=dict(schema_version=1,id='P07-W02',status='passed',scope=scope,command=[sys.executable,*sys.argv],started_at_utc=reports['graph']['started_at_utc'],finished_at_utc=now,inputs_sha256=inputs,artifacts=[dict(path=n,sha256=h) for n,h in sorted(artifacts.items())],limitations=limitations)
 if errors:=evidence_errors(ROOT,proof,inputs):raise ValueError(str(errors))
 target=ROOT/work['P07-W02']['evidence_target']
 if target.exists():raise ValueError('canonical proof exists')
 for group,key,row,path,value in prepared:
  path.write_text(json.dumps(value,indent=2)+'\n')
  if group=='work_packages':row['input_sha256']=value['inputs_sha256'];work[key]['last_validated_at_utc']=now
 target.parent.mkdir(parents=True);target.write_text(json.dumps(proof,indent=2)+'\n')
 state['work_packages']['P07-W02']=dict(id='P07-W02',status='locally_verified',evidence_path=str(target.relative_to(ROOT)),evidence=[str(target.relative_to(ROOT))],input_sha256=inputs,implementation_completed_at_utc=now,scope=scope)
 work['P07-W02'].update(status='locally_verified',implementation_completed_at_utc=now,last_validated_at_utc=now,execution_note=scope+' Actual-source/full original scenarios and production gates remain open.')
 state.update(active_unit_id='OG11',current_work_package_id='P07-W03',updated_at_utc=now)
 next_action='P07-W03 / OG11 implement release-versioned postal cache/fallback, pagination/query bounds and response schemas using the verified P07-W01 read model and P07-W02 exact synthetic graph. Preserve immutable source/graph/failed evidence and active releases. Actual India source admission/rights/coverage stay open; login/sessions remain deferred under maps-first.'
 checkpoint.update(current_task_id='P07-W03',next_safe_action=next_action,updated_at_utc=now)
 for obj in [state,checkpoint]:obj.update(postal_graph_evidence=str(paths['graph'].relative_to(ROOT)),postal_graph_acceptance=str(target.relative_to(ROOT)),postal_graph_regressions=str(paths['regressions'].relative_to(ROOT)),foundation_current_ci_evidence=str(paths['ci'].relative_to(ROOT)))
 state.update(postal_graph_native_cases_passed=8,postal_graph_topology_cases_passed=28)
 for p,d in [(sp,state),(cp,checkpoint),(tp,tracker)]:p.write_text(json.dumps(d,indent=2)+'\n')
 receipt=dict(status='passed',accepted='P07-W02 local synthetic graph engineering',reports={n:str(p.relative_to(ROOT)) for n,p in paths.items()},prior_proofs_refreshed=[key for _,key,_,_,_ in prepared],new_original_scenarios_passed=0,next_safe_action=next_action)
 (audit/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(dict(status='passed',evidence=str(target.relative_to(ROOT)),receipt=str((audit/'receipt.json').relative_to(ROOT))),indent=2))
if __name__=='__main__':main()
