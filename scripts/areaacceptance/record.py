#!/usr/bin/env python3
"""Record W06 scoped evidence and version affected earlier canonical proofs."""
from pathlib import Path
import argparse,datetime as dt,hashlib,json,shutil,sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from phase0_contracts import evidence_errors

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,d):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(d,indent=2)+'\n')
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--verification',required=True,type=Path);ap.add_argument('--baseline',required=True,type=Path);ap.add_argument('--visual',required=True,type=Path);a=ap.parse_args()
 a.verification=a.verification.resolve();a.baseline=a.baseline.resolve();a.visual=a.visual.resolve()
 run=ROOT/'evidence/P08/area-acceptance-seal'/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');run.mkdir(parents=True)
 reports={};inputs={};artifacts={};queue=[a.verification]
 while queue:
  p=queue.pop(0).resolve();key=str(p.relative_to(ROOT))
  if key in reports:continue
  d=json.loads(p.read_text())
  if not(d.get('status')=='passed' or d.get('passed') is True or str(d.get('outcome','')).startswith('passed_')) or d.get('errors'):raise ValueError('Failed report '+key)
  for n,h in d['inputs_sha256'].items():
   if sha(ROOT/n)!=h:raise ValueError('Input drift '+key+' '+n)
   if n in inputs and inputs[n]!=h:raise ValueError('Composition skew '+n)
   inputs[n]=h
  reports[key]=d;artifacts[key]=sha(p)
  for n,h in d['artifacts_sha256'].items():
   if Path(n).name=='.DS_Store':continue
   target=(p.parent/n).resolve()
   if sha(target)!=h:raise ValueError('Artifact drift '+str(target))
   artifacts[str(target.relative_to(ROOT))]=h
  nested=d.get('reports',{});nested=nested if isinstance(nested,dict) else {}
  for rel in [d.get('browser_report'),d.get('routing_report'),d.get('rendered_report'),*d.get('browser_reports',[]),*d.get('regression_browser_reports',[]),*nested.values()]:
   if rel:queue.append(ROOT/(rel if rel.endswith('/report.json') else rel+'/report.json'))
 browsers=[(n,d) for n,d in reports.items() if 'stats'in d and 'selection'in d]
 for n,d in browsers:
  if any(d['stats'].get(k) for k in ['unexpected','skipped','flaky']):raise ValueError('Incomplete browser '+n)
 for name,expected in [('saved-root',60),('saved-subpath',60),('editor-root',50),('editor-subpath',50),('map-root',60),('map-subpath',60),('postal-root',40),('postal-subpath',40)]:
  parent=reports[json.loads(a.verification.read_text())['reports'][name]];child=parent.get('browser_report') or parent.get('rendered_report');d=reports[child] if child else parent
  if d.get('stats',{}).get('expected')!=expected:raise ValueError('Missing complete '+name)
 if not any(d.get('stats',{}).get('expected')==70 and d.get('selection',{}).get('kind')=='full_foundation_inventory' for d in reports.values()):raise ValueError('Foundation missing')
 for prefix in ['evidence/P09/directions-browser/','evidence/P11/search-browser/']:
  found=[d for n,d in browsers if n.startswith(prefix)]
  if len(found)!=2 or any(d['stats']['expected']!=40 for d in found):raise ValueError('Missing search/directions matrix')
 if not any(d.get('outcome')=='passed_area_revisions' and len(d.get('revision_cases_passed',[]))==12 and d.get('restart_recovery_passed') for d in reports.values()):raise ValueError('Native revision restart missing')
 for d in reports.values():
  if d.get('outcome')=='passed_saved_maps' and (len(d.get('integration_cases_passed',[]))!=1 or not d.get('https_responses_checked')):raise ValueError('Saved native/HTTP missing')
 visual=json.loads(a.visual.read_text())
 if visual['status']!='passed' or len(visual['reviewed_images'])<3:raise ValueError('Visual review missing')
 artifacts[str(a.visual.relative_to(ROOT))]=sha(a.visual)
 for n,h in visual['artifacts_sha256'].items():
  if sha(ROOT/n)!=h:raise ValueError('Visual artifact drift')
  artifacts[n]=h
 state=json.loads((ROOT/'execution/STATE.json').read_text());cp=json.loads((ROOT/'execution/CHECKPOINT.json').read_text());tracker=json.loads((ROOT/'docs/implementation-plan/PLAN-TRACKER.json').read_text());base=json.loads((a.baseline/'receipt.json').read_text());old=json.loads((a.baseline/'execution/STATE.json').read_text());oldcp=json.loads((a.baseline/'execution/CHECKPOINT.json').read_text())
 if state['scenarios']!=old['scenarios'] or cp['active_release']!=oldcp['active_release'] or cp['active_resources']!=oldcp['active_resources']:raise ValueError('Original acceptance/release/resource drift')
 for n in ['Self-Hosted Maps Server Prompt.md','maps-deep-research-report.md']:
  if sha(ROOT/n)!=base['inputs_sha256'][n]:raise ValueError('Original source drift')
  inputs[n]=sha(ROOT/n)
 now=dt.datetime.now(dt.timezone.utc).isoformat();refresh=[]
 context='W06 adds HTTP/rendered tests, the saved-only expected inventory count (9 to 12), and explicit modal focus-boundary wrapping after Firefox trapped Tab on the last map attribution summary. Current full saved/editor/public matrices, native geometry/revision recovery, CI and required regressions verify the composition. Earlier proof versions remain retained; no new authenticated/source/device/production acceptance is inferred.'
 browser_closure=[str(p.relative_to(ROOT)) for p in (ROOT/'apps/web/src/areas').glob('*') if p.is_file()];native_closure=[str(p.relative_to(ROOT)) for p in (ROOT/'internal/areas').glob('*.go')]
 for group in ['work_packages','scenarios']:
  for wid,row in state[group].items():
   if not(row.get('status')in ['passed','locally_verified','implementation_complete','staging_accepted'] or row.get('maps_implementation',{}).get('status')=='verified') or not row.get('evidence_path'):continue
   path=ROOT/row['evidence_path'];m=json.loads(path.read_text());drift={n:dict(before=h,after=sha(ROOT/n)) for n,h in m['inputs_sha256'].items() if sha(ROOT/n)!=h};additions={}
   if 'apps/web/src/map/Workspace.tsx'in m['inputs_sha256']:additions.update({n:sha(ROOT/n) for n in browser_closure if n not in m['inputs_sha256']})
   if any(n.startswith('internal/areas/') for n in m['inputs_sha256']):additions.update({n:sha(ROOT/n) for n in native_closure if n not in m['inputs_sha256']})
   if not drift and not additions:continue
   if set(drift)-set(base['previous_sources']) or any(inputs.get(n)!=v['after'] for n,v in drift.items()) or any(inputs.get(n)!=h for n,h in additions.items()):raise ValueError('Unverified historical change '+wid)
   previous={}
   for n,v in drift.items():
    before=ROOT/base['previous_sources'][n]
    if sha(before)!=v['before']:raise ValueError('Missing original bytes '+n)
    previous[n]=str(before.relative_to(ROOT));artifacts[str(before.relative_to(ROOT))]=sha(before)
   historical=[]
   for item in m['artifacts']:
    target=ROOT/item['path']
    if sha(target)!=item['sha256']:
     if item['path'] not in base['previous_sources']:raise ValueError('Historical artifact drift '+item['path'])
     retained=ROOT/base['previous_sources'][item['path']]
     if sha(retained)!=item['sha256']:raise ValueError('Missing historical artifact bytes')
     item=dict(path=str(retained.relative_to(ROOT)),sha256=item['sha256'])
    historical.append(item)
   backup=run/'previous-proofs'/group/wid/'manifest.json';backup.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(path,backup);receipt=run/(wid+'-refresh.json');write(receipt,dict(previous_manifest=str(backup.relative_to(ROOT)),changed_inputs=drift,added_dependency_closure=additions,exact_previous_sources=previous,scope=context,reports=list(reports)))
   updated={**m,'finished_at_utc':now,'inputs_sha256':{**m['inputs_sha256'],**{n:v['after'] for n,v in drift.items()},**additions},'artifacts':[*historical,*[dict(path=str(p.relative_to(ROOT)),sha256=sha(p)) for p in [backup,receipt]]],'limitations':[*m['limitations'],context]}
   if errors:=evidence_errors(ROOT,updated,updated['inputs_sha256']):raise ValueError(wid+str(errors))
   refresh.append((row,path,updated))
 for n,h in inputs.items():
  target=run/'source'/(n+'.snapshot' if n.endswith('.go') else n);target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/n,target);artifacts[str(target.relative_to(ROOT))]=h
 # Keep first failures, cancellation and exact input bytes without rewriting them.
 for folder in [a.baseline,ROOT/'evidence/P08/saved-runs',ROOT/'evidence/P08/area-acceptance-runs']:
  for p in folder.rglob('*'):
   if p.is_file() and p.name!='.DS_Store':artifacts[str(p.relative_to(ROOT))]=sha(p)
 note='Verified P08-W06 maps-only acceptance slice: keyboard-only import/correction/validation/save/export/modal exit and explicit focus-boundary wrapping, 551-position two-part/one-hole workflow, and injected-401 exact draft/retry preservation. All 120 current saved and 530 affected browser cells pass. Real HTTP abuse refuses malformed/oversized/overcomplex input before native work; native geometry/revision/restart, CI and required regressions pass. Actual session expiry, authenticated/private integration, physical-device/source/India/original/production acceptance remain open.'
 proof=dict(schema_version=1,id='P08-W06',status='passed',scope=note,command=[sys.executable,*sys.argv],started_at_utc=min(d.get('started_at_utc',now) for d in reports.values()),finished_at_utc=now,inputs_sha256=inputs,artifacts=[dict(path=n,sha256=h) for n,h in sorted(artifacts.items())],limitations=[note,context,'The injected 401 is transport behavior only, not actual session expiry or reauthentication. Keyboard automation does not replace assistive-technology review. The 551-position run measures emulation observations, not physical-device performance. Original scenario/unit acceptance remains open; no early lessons or new human resource.'])
 if errors:=evidence_errors(ROOT,proof,inputs):raise ValueError(str(errors))
 for row,path,m in refresh:write(path,m);row['input_sha256']=m['inputs_sha256'];row['last_validated_at_utc']=now
 target=ROOT/'evidence/P08/P08-W06/manifest.json';write(target,proof);maps=dict(status='verified',scope=note,evidence_path=str(target.relative_to(ROOT)),verified_at_utc=now)
 state['work_packages']['P08-W06']=dict(id='P08-W06',status='in_progress',scope=note,evidence_path=str(target.relative_to(ROOT)),evidence=[str(target.relative_to(ROOT))],input_sha256=inputs,maps_implementation=maps)
 row=next(w for w in tracker['work_packages'] if w['id']=='P08-W06');row.update(status='in_progress',execution_note=note,maps_implementation=maps,last_validated_at_utc=now)
 state.update(active_unit_id='OG13',current_work_package_id='P08-W06',updated_at_utc=now,area_acceptance_evidence=dict(verification=str(a.verification.relative_to(ROOT)),acceptance=str(target.relative_to(ROOT))))
 cp.update(current_task_id='P08-W06',updated_at_utc=now,next_safe_action='Continue P10-W01 / OG19 generic metadata and optional-template maps/domain contracts under the maps-first P03-W04 prerequisite override. Read its owning plan/checklist/validation and actual prerequisite observations first. Identity/private/session and source/language follow-up remain deferred or parked.')
 write(ROOT/'execution/STATE.json',state);write(ROOT/'execution/CHECKPOINT.json',cp);write(ROOT/'docs/implementation-plan/PLAN-TRACKER.json',tracker);write(run/'receipt.json',dict(status='passed',manifest=str(target.relative_to(ROOT)),refreshed=len(refresh),reports=list(reports),note=note));print(json.dumps(dict(status='passed',receipt=str((run/'receipt.json').relative_to(ROOT)),refreshed=len(refresh)),indent=2))
if __name__=='__main__':main()
