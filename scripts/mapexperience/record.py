#!/usr/bin/env python3
"""Record a current maps-only W04 slice; keep full W04/scenario acceptance open."""
from pathlib import Path
import argparse,datetime as dt,hashlib,json,shutil,sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from phase0_contracts import evidence_errors
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):
    p.relative_to(ROOT/'evidence');r=json.loads(p.read_text())
    if r.get('errors'):raise ValueError('failed report '+str(p))
    for n,h in r['inputs_sha256'].items():
        if sha(ROOT/n)!=h:raise ValueError('stale report input '+n)
    for n,h in r['artifacts_sha256'].items():
        if sha(p.parent/n)!=h:raise ValueError('changed artifact '+n)
    return r
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for n in ['root','subpath','ci','foundation','visual','baseline']:ap.add_argument('--'+n,type=Path,required=True)
    a=ap.parse_args();paths={n:getattr(a,n).resolve() for n in ['root','subpath','ci','foundation','visual']}
    reports={n:read(p) for n,p in paths.items() if n!='visual'}
    for n,base in [('root','/'),('subpath','/maps-service/')]:
        r=reports[n]
        if r['status']!='passed' or r['selection']['kind']!='fresh_current_inventory' or r['selection']['base']!=base or r['stats']['expected']!=60 or any(r['stats'].get(k) for k in ['unexpected','skipped','flaky']):raise ValueError('incomplete current '+n+' inventory')
        if r['package_versions']!={'@playwright/test':'1.64.1','maplibre-gl':'6.15.0'}:raise ValueError('dependency pins differ')
        events=[json.loads(line) for line in (paths[n].parent/'unit-race.stdout').read_text().splitlines() if line.startswith('{')]
        methods={e['Test'] for e in events if e.get('Action')=='pass' and e.get('Test') and '/'not in e['Test']}
        if methods!={'TestAssetSnapshotBindingsAndCorruption','TestAssetHTTPConditionalCORSAndDeniedPaths','TestAssetManifestAndURLGuards','TestAssetDeclaredVendorSourceRejected','TestPublicSnapshotGuards','TestPublicLiveBoundary'}:raise ValueError('incomplete native regression inventory')
        denied=[h for h in r['http'] if h['name'].startswith('public-filter-denied-')]
        if len(denied)!=4 or any(h['status']!=404 for h in denied):raise ValueError('missing immutable public query denial')
        if not any(c['name']=='public-model' and c['exit_code']==0 for c in r['commands']):raise ValueError('missing public model tests')
    ci=reports['ci'];foundation=reports['foundation']
    if ci.get('passed')is not True or any(c['exit_code'] for c in ci['commands']):raise ValueError('CI failed')
    if foundation['outcome']!='passed_foundation_browser_e2e' or foundation['selection']['kind']!='full_foundation_inventory' or foundation['stats']['expected']!=70 or any(foundation['stats'].get(k) for k in ['unexpected','skipped','flaky']):raise ValueError('incomplete foundation regression')
    visual=json.loads(paths['visual'].read_text())
    if visual['status']!='passed' or len(visual['reviewed_images'])<3:raise ValueError('missing desktop/mobile visual review')
    for n,h in visual.get('inputs_sha256',{}).items():
        if sha(ROOT/n)!=h:raise ValueError('visual input drift')
    for n,h in visual['artifacts_sha256'].items():
        if sha(ROOT/n)!=h:raise ValueError('reviewed image drift')
    baseline=a.baseline.resolve();old=json.loads((baseline/'execution/STATE.json').read_text());hashes=json.loads((baseline/'hashes.json').read_text())
    for n in ['Self-Hosted Maps Server Prompt.md','maps-deep-research-report.md']:
        if sha(ROOT/n)!=hashes[n]:raise ValueError('original source changed')
    statepath=ROOT/'execution/STATE.json';trackerpath=ROOT/'docs/implementation-plan/PLAN-TRACKER.json';cppath=ROOT/'execution/CHECKPOINT.json'
    state=json.loads(statepath.read_text());tracker=json.loads(trackerpath.read_text());cp=json.loads(cppath.read_text());work={w['id']:w for w in tracker['work_packages']}
    if state['scenarios']!=old['scenarios'] or cp['active_release']!=json.loads((baseline/'execution/CHECKPOINT.json').read_text())['active_release']:raise ValueError('scenario or release state drift')
    if any(work[n]['status']!='locally_verified' for n in work['P06-W04']['dependencies']):raise ValueError('W04 dependency incomplete')
    target=ROOT/work['P06-W04']['evidence_target']
    if target.exists():raise ValueError('canonical W04 proof already exists; review before replacing')
    now=dt.datetime.now(dt.timezone.utc).isoformat();stamp=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');audit=ROOT/'evidence/P06/map-acceptance'/stamp;audit.mkdir(parents=True)
    for p in [statepath,trackerpath,cppath]:shutil.copyfile(p,audit/p.name)
    inputs={};artifacts={}
    for n,r in reports.items():
        inputs.update(r['inputs_sha256']);artifacts[str(paths[n].relative_to(ROOT))]=sha(paths[n])
        for name,h in r['artifacts_sha256'].items():artifacts[str((paths[n].parent/name).relative_to(ROOT))]=h
    inputs.update(visual.get('inputs_sha256',{}))
    artifacts[str(paths['visual'].relative_to(ROOT))]=sha(paths['visual']);artifacts.update(visual['artifacts_sha256'])
    historical=[]
    for p in sorted((ROOT/'evidence/P06/map-runs').glob('*/report.json')):
        if p in paths.values():continue
        historical.append(str(p.relative_to(ROOT)));artifacts[str(p.relative_to(ROOT))]=sha(p)
    for p in (ROOT/'evidence/P06/map-build-failures').rglob('*'):
        if p.is_file():artifacts[str(p.relative_to(ROOT))]=sha(p)
    for p in baseline.rglob('*'):
        if p.is_file():artifacts[str(p.relative_to(ROOT))]=sha(p)
    for p in [Path(__file__),ROOT/'docs/development/MAP-EXPERIENCE.md',ROOT/'Self-Hosted Maps Server Prompt.md',ROOT/'maps-deep-research-report.md']:inputs[str(p.relative_to(ROOT))]=sha(p)
    reuse=('Only the optional configured public map branch, its renderer worker packaging, GeoJSON ambient types and recursive CI input hashing change the existing shared inputs. '
           'Current CI and seventy fresh root/subpath foundation cells revalidate the shared app/build boundary. The real public workspace has 120 fresh cells, native asset/public-hosting regressions and pure public-state tests. '
           'Existing Go services, schemas, identity/session/permission/delivery controls, source ingestion and fixtures, locks, earlier independent asset page and engines are unchanged; reuse their exact prior scoped evidence. '
           'This is not a rerun or new pass of historical native identity/data/hosting/infrastructure/scenario acceptance.')
    allowed={'apps/web/src/main.tsx','apps/web/src/vite-env.d.ts','apps/web/vite.config.ts','scripts/dev/ci.py'}
    prepared=[]
    # Preserve and refresh only the explicitly affected incidental shared inputs.
    # Every other old input and every old artifact must still match its digest.
    for group in ['work_packages','scenarios']:
        for identifier,row in state[group].items():
            if row.get('status')not in ['passed','locally_verified'] or not row.get('evidence_path'):continue
            path=ROOT/row['evidence_path'];prior=json.loads(path.read_text());drift={n:dict(before=h,after=sha(ROOT/n)) for n,h in prior['inputs_sha256'].items() if sha(ROOT/n)!=h}
            if not drift:continue
            if set(drift)-allowed:raise ValueError('unexpected predecessor drift '+identifier+str(drift))
            for f in prior['artifacts']:
                if sha(ROOT/f['path'])!=f['sha256']:raise ValueError('historical artifact changed')
            context=audit/(identifier+'-refresh.json');context.write_text(json.dumps(dict(id=identifier,previous_manifest_sha256=sha(path),changed_inputs=drift,current_reports={n:str(p.relative_to(ROOT)) for n,p in paths.items()},scope=reuse),indent=2)+'\n');rel=str(context.relative_to(ROOT))
            value={**prior,'finished_at_utc':now,'command':[sys.executable,*sys.argv],'inputs_sha256':{**prior['inputs_sha256'],**{n:d['after'] for n,d in drift.items()},rel:sha(context)},'artifacts':[*prior['artifacts'],dict(path=rel,sha256=sha(context)),*[dict(path=str(p.relative_to(ROOT)),sha256=sha(p)) for p in paths.values()]],'limitations':[*prior['limitations'],reuse]}
            if errors:=evidence_errors(ROOT,value,value['inputs_sha256']):raise ValueError(str(errors))
            prepared.append((group,row,path,value))
    limitations=[reuse,
      'Maps-only engineering slice on tiny owned synthetic W01/W02/W03 releases. No source rights/admission, real India coverage, national resources, production release, deployment or physical-device acceptance. Local HTTPS fixture certificate exception is explicit.',
      'Public filters are presentation only; immutable public tiles reject query/role/filter injection. Private actor ACLs, private selections/overlays and authenticated map integration remain deferred. Full W04 acceptance and all nine full OG09 scenarios remain open.',
      'State and postal filters lack admitted stable-ID data and are explicitly unavailable. Custom areas, canonical detail lookup/deletion states, POI discovery/search, routing, terrain and imagery belong to their future owners. Current inspection is of loaded public display features with unknown fields, not canonical detail or deletion proof.',
      'Native max zoom is 14; UI z15–22 overzooms. At requested z0, Mercator viewport constraints can raise effective zoom; the displayed view uses actual renderer values. Coordinate input retains precision; viewport display and poles follow the renderer limit.',
      'Location requires a rendered action; granted coordinates are tab-only, with sharing paused. Denied, timeout, unavailable, silent API, unsupported and simulated insecure cases are distinct platform fault fixtures. Current-generation camera selection, cancelled resource success/failure and recovery checks do not replace full private-overlay/release/viewport race scenarios.',
      'No whole-unit closeout or lessons file is created. First failed builds, browser sandbox launch, stale selection, compass locator and too-short timeout assertions are retained separately; selective passes and incomplete inventories are not counted as fresh full inventories.'
    ]
    proof=dict(schema_version=1,id='P06-W04',status='passed',scope='Verified public maps implementation slice: actual configured product workspace, presentation filters, display-feature inspection, controls/coordinates, location consent/faults, safe public view links and current-generation recovery. Full work-package/scenario acceptance remains pending.',command=[sys.executable,*sys.argv],started_at_utc=reports['root']['started_at_utc'],finished_at_utc=now,inputs_sha256=inputs,artifacts=[dict(path=n,sha256=h) for n,h in sorted(artifacts.items())],limitations=limitations)
    if errors:=evidence_errors(ROOT,proof,inputs):raise ValueError(str(errors))
    for group,row,path,value in prepared:
        history=path.parent/'history';history.mkdir(exist_ok=True);shutil.copyfile(path,history/(stamp+'-'+sha(path)[:12]+'.json'));path.write_text(json.dumps(value,indent=2)+'\n')
        if group=='work_packages':row.update(input_sha256=value['inputs_sha256'],last_validated_at_utc=now)
    target.parent.mkdir(parents=True,exist_ok=True);target.write_text(json.dumps(proof,indent=2)+'\n')
    slice=dict(status='verified',scope=proof['scope'],evidence_path=str(target.relative_to(ROOT)),verified_at_utc=now)
    work['P06-W04'].update(status='in_progress',maps_implementation=slice,execution_note='Public maps slice verified. Full ACL/private-overlay/canonical-detail/stable-ID source assertions remain pending; no full W04 or OG09 scenario pass.')
    next(u for u in tracker['implementation_units'] if u['id']=='OG09')['status']='in_progress'
    state['work_packages']['P06-W04']=dict(id='P06-W04',status='in_progress',maps_implementation=slice,input_sha256=inputs,evidence=[str(target.relative_to(ROOT)),*[str(p.relative_to(ROOT)) for p in paths.values()]],evidence_path=str(target.relative_to(ROOT)))
    next_action='P06-W06 / OG27 independent public client integration, using the verified P06-W04 public maps slice under maps_first_execution. W04 full acceptance remains in progress for deferred private ACL/overlays, stable administrative/postal IDs and canonical detail assertions. P06-W05 and login/session work stay deferred. Preserve sources/uploads/previews/inactive releases; no national build or paid provisioning.'
    for obj in [state,cp]:obj.update(updated_at_utc=now,map_experience_evidence={n:str(p.relative_to(ROOT)) for n,p in paths.items()},map_experience_maps_slice=str(target.relative_to(ROOT)),foundation_current_ci_evidence=str(paths['ci'].relative_to(ROOT)),foundation_browser_evidence=str(paths['foundation'].relative_to(ROOT)))
    state.update(active_unit_id='OG27',current_work_package_id='P06-W06',map_experience_browser_cells_passed=120);cp.update(current_task_id='P06-W06',next_safe_action=next_action)
    for p,obj in [(statepath,state),(trackerpath,tracker),(cppath,cp)]:p.write_text(json.dumps(obj,indent=2)+'\n')
    receipt=dict(status='passed',accepted_scope='P06-W04 public maps implementation slice only',reports={n:str(p.relative_to(ROOT)) for n,p in paths.items()},prior_proofs_refreshed=len(prepared),scenario_statuses_preserved=state['scenarios']==old['scenarios'],whole_unit_accepted=False,full_work_package_accepted=False,historical_runs=historical,next_safe_action=next_action)
    (audit/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(dict(status='passed',proof=str(target.relative_to(ROOT)),receipt=str((audit/'receipt.json').relative_to(ROOT)),refreshed=len(prepared)),indent=2))
if __name__=='__main__':main()
