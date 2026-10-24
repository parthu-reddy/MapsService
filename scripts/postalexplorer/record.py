#!/usr/bin/env python3
"""Accept current synthetic explorer engineering; preserve original scenario gates."""
from pathlib import Path
import argparse,datetime as dt,hashlib,json,shutil,sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from phase0_contracts import evidence_errors

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def checked(p,incidental_ui=False):
 d=json.loads(p.read_text())
 if not (d.get('status')=='passed' or d.get('passed') is True or d.get('outcome') in ['passed_foundation_browser_e2e','passed_database_foundation']) or d.get('errors'):raise ValueError('failed report '+str(p))
 drift={n:dict(before=h,after=sha(ROOT/n)) for n,h in d['inputs_sha256'].items() if sha(ROOT/n)!=h}
 if drift:
  if not incidental_ui or set(drift)-{'apps/web/src/map/PostalExplorer.tsx','apps/web/src/map/Workspace.tsx'}:raise ValueError('input drift '+str(drift))
  d={**d,'inputs_sha256':{**d['inputs_sha256'],**{n:v['after'] for n,v in drift.items()}},'incidental_ui_revalidation':drift}
 for n,h in d['artifacts_sha256'].items():
  if sha(p.parent/n)!=h:raise ValueError('artifact drift '+n)
 return d

def main():
 ap=argparse.ArgumentParser(description=__doc__)
 for n in ['root','subpath','maproot','mapsubpath','foundation','cache','regressions','ci','visual','baseline']:ap.add_argument('--'+n,type=Path,required=True)
 a=ap.parse_args();names=['root','subpath','maproot','mapsubpath','foundation','cache','regressions','ci','visual'];paths={n:getattr(a,n).resolve() for n in names};reports={n:checked(p) for n,p in paths.items() if n!='visual'}
 for n,base in [('root','/'),('subpath','/maps-service/')]:
  fixture=reports[n];paths[n+'-browser']=ROOT/fixture['rendered_report'];reports[n+'-browser']=checked(paths[n+'-browser']);r=reports[n+'-browser']
  if r['selection']['kind']!='fresh_current_inventory' or r['selection']['base']!=base or r['stats']['expected']!=40 or any(r['stats'].get(k) for k in ['unexpected','skipped','flaky']) or not r['postal_fixture']:raise ValueError('incomplete explorer '+n)
 for n,base in [('maproot','/'),('mapsubpath','/maps-service/')]:
  r=reports[n]
  if r['selection']['kind']!='fresh_current_inventory' or r['selection']['base']!=base or r['stats']['expected']!=60 or any(r['stats'].get(k) for k in ['unexpected','skipped','flaky']):raise ValueError('incomplete map regression '+n)
 f=reports['foundation']
 if f['stats']['expected']!=70 or f['selection']['kind']!='full_foundation_inventory' or any(f['stats'].get(k) for k in ['unexpected','skipped','flaky']):raise ValueError('incomplete foundation')
 if len(reports['cache']['cases_passed'])!=7:raise ValueError('incomplete cache')
 for n,p in reports['regressions']['reports'].items():
  if n=='ci':continue
  paths[n]=ROOT/p;reports[n]=checked(paths[n],incidental_ui=n=='lifecycle')
 if not {'graph','postal','database','import','telemetry','lifecycle','hygiene','ci'}<=set(reports):raise ValueError('incomplete native regressions')
 visual=json.loads(paths['visual'].read_text())
 if visual['status']!='passed' or len(visual['reviewed_images'])<3:raise ValueError('missing visual review')
 for n,h in visual['artifacts_sha256'].items():
  if sha(ROOT/n)!=h:raise ValueError('visual artifact drift')
 baseline=a.baseline.resolve();old=json.loads((baseline/'execution/STATE.json').read_text());oldcp=json.loads((baseline/'execution/CHECKPOINT.json').read_text());originals=json.loads((baseline/'report.json').read_text())['inputs_sha256']
 for n in ['Self-Hosted Maps Server Prompt.md','maps-deep-research-report.md']:
  if sha(ROOT/n)!=originals[n]:raise ValueError('original source changed')
 sp=ROOT/'execution/STATE.json';cp=ROOT/'execution/CHECKPOINT.json';tp=ROOT/'docs/implementation-plan/PLAN-TRACKER.json'
 state=json.loads(sp.read_text());checkpoint=json.loads(cp.read_text());tracker=json.loads(tp.read_text());work={w['id']:w for w in tracker['work_packages']}
 if state['scenarios']!=old['scenarios'] or checkpoint['active_release']!=oldcp['active_release'] or checkpoint['active_resources']!=oldcp['active_resources']:raise ValueError('scenario/release/resource changed')
 if work['P07-W04']['status']!='planned' or tracker['maps_first_execution']['active_stage']!='maps_core':raise ValueError('unexpected execution state')
 now=dt.datetime.now(dt.timezone.utc).isoformat();stamp=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');audit=ROOT/'evidence/P07/explorer-acceptance'/stamp;audit.mkdir(parents=True)
 for p in [sp,cp,tp]:shutil.copyfile(p,audit/p.name)
 ui_reuse={n:dict(report=str(paths[n].relative_to(ROOT)),changed_inputs=d['incidental_ui_revalidation'],scope='Native lifecycle behavior/inputs are unchanged; only two incidental UI sources changed after this retained passing native run. Current full rendered map/explorer/foundation inventories and fresh CI revalidate the new UI and bundle. This is scoped historical lifecycle reuse, not a new native invocation.') for n,d in reports.items() if d.get('incidental_ui_revalidation')}
 context=audit/'incidental-ui-reuse.json';context.write_text(json.dumps(ui_reuse,indent=2)+chr(10))
 inputs={};artifacts={str(context.relative_to(ROOT)):sha(context)}
 for n,r in reports.items():
  inputs.update(r['inputs_sha256']);artifacts[str(paths[n].relative_to(ROOT))]=sha(paths[n]);artifacts.update({str((paths[n].parent/p).relative_to(ROOT)):h for p,h in r['artifacts_sha256'].items()})
 for p in [*list((ROOT/'scripts/postalexplorer').glob('*.py')),ROOT/'docs/development/POSTAL-EXPLORER.md',*list((ROOT/'tests/map').glob('*.mjs')),ROOT/'scripts/testing/run.py',ROOT/'Self-Hosted Maps Server Prompt.md',ROOT/'maps-deep-research-report.md']:inputs[str(p.relative_to(ROOT))]=sha(p)
 artifacts[str(paths['visual'].relative_to(ROOT))]=sha(paths['visual']);artifacts.update(visual['artifacts_sha256'])
 for directory in [baseline,ROOT/'evidence/P07/explorer-development']:
  for p in directory.rglob('*'):
   if p.is_file():artifacts[str(p.relative_to(ROOT))]=sha(p)
 for family in ['explorer-runs','explorer-fixture-runs','explorer-validation']:
  for p in (ROOT/'evidence/P07'/family).glob('*/report.json'):
   artifacts[str(p.relative_to(ROOT))]=sha(p)
   for name,h in json.loads(p.read_text()).get('artifacts_sha256',{}).items():
    if sha(p.parent/name)!=h:raise ValueError('historical artifact drift')
    artifacts[str((p.parent/name).relative_to(ROOT))]=h
 reuse=('W04 adds a public postal explorer to the existing map workspace and an opt-in native test fixture hook, plus reusable browser/model tooling. Production Go postal handlers/stores, graph builder, schemas, identity and ingestion behavior are unchanged. '
        'Fresh root/subpath explorer matrices (80 cells), public map matrices (120 cells), foundation (70 cells), current cache/API/graph/native regressions and full CI cover the affected runtime/build/test setup. '
        'Historical proofs retain their original scope, artifacts and scenario statuses; only explicitly changed incidental inputs are refreshed with this current evidence. Independent-client/editor/identity/source behavior outside these changes remains historical evidence; no new pass or broader acceptance is inferred.')
 allowed={'Makefile','internal/postal/native_integration_test.go','apps/web/src/map/Workspace.tsx','apps/web/src/map/workspace.css','scripts/mapexperience/probe.py','tests/e2e/serve-workspace.mjs','scripts/testing/run.py'}
 prepared=[]
 for group in ['work_packages','scenarios']:
  for key,row in state[group].items():
   accepted=row.get('status') in ['passed','locally_verified'] or row.get('maps_implementation',{}).get('status')=='verified'
   if not accepted or not row.get('evidence_path'):continue
   path=ROOT/row['evidence_path'];prior=json.loads(path.read_text());drift={n:dict(before=h,after=sha(ROOT/n)) for n,h in prior['inputs_sha256'].items() if sha(ROOT/n)!=h}
   if not drift:continue
   if set(drift)-allowed:raise ValueError('unexpected predecessor drift '+key+str(list(drift)))
   for artifact in prior['artifacts']:
    if sha(ROOT/artifact['path'])!=artifact['sha256']:raise ValueError('predecessor artifact drift '+artifact['path'])
   backup=audit/'previous-proofs'/group/key/'manifest.json';backup.parent.mkdir(parents=True);backup.write_bytes(path.read_bytes())
   context=audit/(key+'-refresh.json');context.write_text(json.dumps(dict(id=key,changed_inputs=drift,previous_manifest=str(backup.relative_to(ROOT)),reports={n:str(p.relative_to(ROOT)) for n,p in paths.items()},scope=reuse),indent=2)+'\n');rel=str(context.relative_to(ROOT))
   value={**prior,'finished_at_utc':now,'command':[sys.executable,*sys.argv],'inputs_sha256':{**prior['inputs_sha256'],**{n:v['after'] for n,v in drift.items()},rel:sha(context)},'artifacts':[*prior['artifacts'],dict(path=str(backup.relative_to(ROOT)),sha256=sha(backup)),dict(path=rel,sha256=sha(context)),*[dict(path=str(p.relative_to(ROOT)),sha256=sha(p)) for p in paths.values()]],'limitations':[*prior['limitations'],reuse]}
   if errors:=evidence_errors(ROOT,value,value['inputs_sha256']):raise ValueError(str(errors))
   prepared.append((group,key,row,path,value))
 scope='Locally verified P07-W04 public postal explorer: PIN search/map selection, canonical release-pinned paged highlights, exact edge/corner lists, keyboard controls, explicit coverage/failure states and stale-response protection on tiny authored fixtures.'
 limitations=[reuse,'No actual India source admission, coverage, rights, physical-device touch, full original scenario or production acceptance. W05 actual-source review remains blocked by P04-W06/G-POSTAL-SOURCE; source follow-up stays deferred by the user. Whole OG11 is unfinished and has no lessons file.',
 'Browser fixtures use actual Go postal HTTP/PostGIS with an authored read graph, separately from the native W02 graph-builder proof. The corner/edge pixel assertions verify rendered colours; manual visual review supplements them. Point ambiguity is an explicitly injected response for candidate-control coverage; the real point journey preserves incomplete coverage for both known interior and hole, and distinguishes unsupported coverage.',
 'The local HTTPS certificate exception is fixture-only. All public postal requests omit an HTTP-only account-cookie canary. List/map neighbour membership covers the loaded page set; the UI states loaded and total counts and exposes Load more. Pages cannot mix geometry/graph/releases or silently substitute simplified geometry.',
 'First fixture launch used an internal Docker network that did not expose its loopback published port; retained failure, then isolated owned bridge with only the fixture port published. First sandboxed Chromium launch failed before tests; authorised elevated runner passed. First new real-point test assumed complete-empty despite the fixture containing an incomplete code; corrected to the actual incomplete API contract, and the UI now preserves this state before auto-selecting. Initial type errors and the solid-under-dashed corner outline finding are retained. Review also found coordinate picking could forward a postal polygon click; the final UI makes coordinate mode take priority and its combined-mode regression passes. WebKit exposed a missed initial style-load subscription: the sidebar loaded while the map stayed at its original view. Source installation now also runs on load/idle and applies pending fit/highlights. Earlier seven-case smoke evidence is superseded by the final eight-case matrices. Concurrent lifecycle attempts correctly rejected changed UI input hashes; a fresh sequential regression run passed. The final picker-only UI correction leaves native inputs unchanged; lifecycle evidence is reused in that scope with explicit changed-input context and fresh UI matrices/CI. Concurrent fixture cleanup also invalidated resource-preservation observations despite successful browser cases. Original failed reports remain intact; the serial acceptance runner revalidates the complete inventories with no overlapping fixture lifetimes.']
 proof=dict(schema_version=1,id='P07-W04',status='passed',scope=scope,command=[sys.executable,*sys.argv],started_at_utc=reports['root']['started_at_utc'],finished_at_utc=now,inputs_sha256=inputs,artifacts=[dict(path=n,sha256=h) for n,h in sorted(artifacts.items())],limitations=limitations)
 if errors:=evidence_errors(ROOT,proof,inputs):raise ValueError(str(errors))
 target=ROOT/work['P07-W04']['evidence_target']
 if target.exists():raise ValueError('canonical proof already exists')
 for group,key,row,path,value in prepared:
  path.write_text(json.dumps(value,indent=2)+'\n')
  if group=='work_packages':row['input_sha256']=value['inputs_sha256'];work[key]['last_validated_at_utc']=now
 target.parent.mkdir(parents=True);target.write_text(json.dumps(proof,indent=2)+'\n')
 maps=dict(status='verified',scope=scope+' Full work-package acceptance waits for the original P06-W04 dependency and every original acceptance gate.',evidence_path=str(target.relative_to(ROOT)),verified_at_utc=now)
 state['work_packages']['P07-W04']=dict(id='P07-W04',status='in_progress',maps_implementation=maps,evidence_path=str(target.relative_to(ROOT)),evidence=[str(target.relative_to(ROOT))],input_sha256=inputs)
 work['P07-W04'].update(status='in_progress',maps_implementation=maps,last_validated_at_utc=now,execution_note=scope+' Full P06-W04 dependency, original scenarios, actual-source/W05 and production gates stay open.')
 next_action='P07-W06 / OG12: inspect the owning plan/checklist/validation and implement the bounded spatial relation maps/domain slice using verified postal graph/page contracts. Preserve private/authentication restrictions; identity/session product integration stays deferred. P07-W05 actual India review waits on P04-W06/source admission; source follow-up remains parked. Continue independent maps work if the relation slice is blocked.'
 state.update(active_unit_id='OG12',current_work_package_id='P07-W06',updated_at_utc=now)
 checkpoint.update(current_task_id='P07-W06',next_safe_action=next_action,updated_at_utc=now)
 for obj in [state,checkpoint]:obj.update(postal_explorer_acceptance=str(target.relative_to(ROOT)),postal_explorer_evidence={n:str(p.relative_to(ROOT)) for n,p in paths.items()},foundation_current_ci_evidence=str(paths['ci'].relative_to(ROOT)))
 state['postal_explorer_browser_cells_passed']=80
 for p,d in [(sp,state),(cp,checkpoint),(tp,tracker)]:p.write_text(json.dumps(d,indent=2)+'\n')
 receipt=dict(status='passed',accepted='P07-W04 verified public maps implementation slice',reports={n:str(p.relative_to(ROOT)) for n,p in paths.items()},prior_proofs_refreshed=[key for _,key,_,_,_ in prepared],new_original_scenarios_passed=0,scenario_statuses_preserved=state['scenarios']==old['scenarios'],next_safe_action=next_action)
 (audit/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(dict(status='passed',evidence=str(target.relative_to(ROOT)),receipt=str((audit/'receipt.json').relative_to(ROOT))),indent=2))
if __name__=='__main__':main()
