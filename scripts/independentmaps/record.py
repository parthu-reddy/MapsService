#!/usr/bin/env python3
"""Record only the verified public W06 slice; retain original completion gates."""
from pathlib import Path
import argparse,base64,datetime as dt,hashlib,json,shutil,sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from phase0_contracts import evidence_errors
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):
    p.relative_to(ROOT/'evidence');r=json.loads(p.read_text())
    if r.get('status')!='passed' or r.get('errors'):raise ValueError('failed report '+str(p))
    for n,h in r['inputs_sha256'].items():
        if sha(ROOT/n)!=h:raise ValueError('stale report input '+n)
    for n,h in r['artifacts_sha256'].items():
        if sha(p.parent/n)!=h:raise ValueError('changed artifact '+n)
    return r
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for n in ['root','subpath','visual','baseline']:ap.add_argument('--'+n,type=Path,required=True)
    a=ap.parse_args();paths={n:getattr(a,n).resolve() for n in ['root','subpath','visual']};reports={n:read(paths[n]) for n in ['root','subpath']}
    for n,base in [('root','/'),('subpath','/maps-service/')]:
        r=reports[n]
        if r['selection']['kind']!='fresh_current_inventory' or r['selection']['base']!=base or r['stats']['expected']!=40 or any(r['stats'].get(k) for k in ['unexpected','skipped','flaky']):raise ValueError('incomplete '+n+' inventory')
        if r['package_versions']!={'@playwright/test':'1.64.1','maplibre-gl':'6.15.0'}:raise ValueError('dependency pin mismatch')
        if set(r['independent_imports'])!={'maplibre-gl','maplibre-gl/dist/maplibre-gl.css','./style.css'}:raise ValueError('independence boundary')
        if not r['dense_display_derivative']['tile_bytes_preserved'] or r['dense_display_derivative']['old_extent']!=r['dense_display_derivative']['new_extent']:raise ValueError('dense fixture modified geometry/extent')
        credentials=r['credential_observations']
        if credentials['public_requests']<=0 or credentials['public_credential_requests']!=0 or not credentials['client_cookie_canary_observed']:raise ValueError('raw public credential omission unverified')
        methods={e['Test'] for line in (paths[n].parent/'unit-race.stdout').read_text().splitlines() if line.startswith('{') and (e:=json.loads(line)).get('Action')=='pass' and e.get('Test') and '/'not in e['Test']}
        if methods!={'TestAssetSnapshotBindingsAndCorruption','TestAssetHTTPConditionalCORSAndDeniedPaths','TestAssetManifestAndURLGuards','TestAssetDeclaredVendorSourceRejected','TestPublicSnapshotGuards','TestPublicLiveBoundary'}:raise ValueError('native regressions incomplete')
        if not any(x['name']=='empty-tile' and x['status']==200 for x in r['http']):raise ValueError('empty HTTP contract missing')
    visual=json.loads(paths['visual'].read_text())
    if visual['status']!='passed' or len(visual['reviewed_images'])<3:raise ValueError('missing visual review')
    for n,h in visual['artifacts_sha256'].items():
        if sha(ROOT/n)!=h:raise ValueError('reviewed image drift')
    baseline=a.baseline.resolve();old=json.loads((baseline/'execution/STATE.json').read_text());hashes=json.loads((baseline/'hashes.json').read_text())
    for n in ['Self-Hosted Maps Server Prompt.md','maps-deep-research-report.md']:
        if sha(ROOT/n)!=hashes[n]:raise ValueError('original source changed')
    sp=ROOT/'execution/STATE.json';tp=ROOT/'docs/implementation-plan/PLAN-TRACKER.json';cp=ROOT/'execution/CHECKPOINT.json'
    state=json.loads(sp.read_text());tracker=json.loads(tp.read_text());checkpoint=json.loads(cp.read_text());work={w['id']:w for w in tracker['work_packages']}
    if state['scenarios']!=old['scenarios'] or checkpoint['active_release']!=json.loads((baseline/'execution/CHECKPOINT.json').read_text())['active_release']:raise ValueError('scenario/release drift')
    if work['P06-W04'].get('maps_implementation',{}).get('status')!='verified' or tracker['maps_first_execution']['active_stage']!='maps_core':raise ValueError('maps prerequisite unavailable')
    predecessor_path=ROOT/work['P06-W04']['evidence_target'];predecessor=json.loads(predecessor_path.read_text())
    if errors:=evidence_errors(ROOT,predecessor,predecessor['inputs_sha256']):raise ValueError('stale predecessor '+str(errors))
    ci_path=ROOT/'evidence/P03/ci-runs/20261020T081018.956805Z/report.json';ci=json.loads(ci_path.read_text())
    if ci.get('passed')is not True or any(sha(ROOT/n)!=h for n,h in ci['inputs_sha256'].items()):raise ValueError('unchanged CI reuse boundary drifted')
    if any(sha(ci_path.parent/n)!=h for n,h in ci['artifacts_sha256'].items()):raise ValueError('prior CI artifact drift')
    if work['P04-W02']['status']!='locally_verified':raise ValueError('next postal prerequisite unavailable')
    target=ROOT/work['P06-W06']['evidence_target']
    if target.exists():raise ValueError('canonical W06 proof exists; review before replacement')
    now=dt.datetime.now(dt.timezone.utc).isoformat();stamp=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');audit=ROOT/'evidence/P06/independent-acceptance'/stamp;audit.mkdir(parents=True)
    for p in [sp,tp,cp]:shutil.copyfile(p,audit/p.name)
    for name in ['PROGRESS.md','README.md','phased-plan/README.md','docs/implementation-plan/13-MAPS-FIRST-EXECUTION.md']:
        before=audit/'before-documents'/name;before.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/name,before)
    inputs={};artifacts={}
    reuse=audit/'unchanged-evidence-reuse.json';reuse.write_text(json.dumps(dict(status='verified_unchanged_inputs_and_artifacts',ci_report=str(ci_path.relative_to(ROOT)),ci_report_sha256=sha(ci_path),maps_predecessor=str(predecessor_path.relative_to(ROOT)),maps_predecessor_sha256=sha(predecessor_path),scope='Current hash verification only. Prior scoped product CI/W04 behavior reused; no new CI, foundation, identity, database, ingestion or scenario execution claimed.'),indent=2)+'\n');artifacts[str(reuse.relative_to(ROOT))]=sha(reuse)
    for n,r in reports.items():
        inputs.update(r['inputs_sha256']);artifacts[str(paths[n].relative_to(ROOT))]=sha(paths[n])
        for name,h in r['artifacts_sha256'].items():artifacts[str((paths[n].parent/name).relative_to(ROOT))]=h
    telemetry=[]
    def extract(suites,base):
        for suite in suites:
            for spec in suite.get('specs',[]):
                for test in spec['tests']:
                    for result in test['results']:
                        for attachment in result.get('attachments',[]):
                            if attachment['name']=='viewport-measurements':
                                telemetry.append(dict(base=base,project=test['projectName'],measurements=json.loads(base64.b64decode(attachment['body']))))
            extract(suite.get('suites',[]),base)
    for n in ['root','subpath']:extract(json.loads((paths[n].parent/'playwright.json').read_text())['suites'],n)
    if len(telemetry)!=10:raise ValueError('viewport observation matrix incomplete')
    observations=audit/'viewport-observations.json';observations.write_text(json.dumps(dict(status='observed_local_only',physical_performance_accepted=False,notes='Raw requestAnimationFrame scheduling intervals, including initialization samples, are retained. This is not GPU frame time or the adopted physical-device workload. Missing memory APIs remain null; cancelled counts can be zero in a browser cell.',cells=telemetry),indent=2)+'\n');artifacts[str(observations.relative_to(ROOT))]=sha(observations)
    for p in [Path(__file__),ROOT/'docs/development/INDEPENDENT-PUBLIC-CLIENT.md',ROOT/'Self-Hosted Maps Server Prompt.md',ROOT/'maps-deep-research-report.md']:inputs[str(p.relative_to(ROOT))]=sha(p)
    artifacts[str(paths['visual'].relative_to(ROOT))]=sha(paths['visual']);artifacts.update(visual['artifacts_sha256'])
    historical=[]
    for p in sorted((ROOT/'evidence/P06/independent-runs').glob('*/report.json')):
        if p not in paths.values():historical.append(str(p.relative_to(ROOT)));artifacts[str(p.relative_to(ROOT))]=sha(p)
    for p in baseline.rglob('*'):
        if p.is_file():artifacts[str(p.relative_to(ROOT))]=sha(p)
    for p in (audit/'before-documents').rglob('*'):
        if p.is_file():artifacts[str(p.relative_to(ROOT))]=sha(p)
    limitations=[
      'Public maps implementation slice only. Full W06 depends on deferred W05/private actors and complete participating source/release/device assertions. Original scenarios remain unpassed and OG27 stays open; no whole-unit lessons are due.',
      'Root/subpath second-origin local HTTPS uses an explicit fixture certificate exception. No public deployment, production TLS, identity/private overlay, source admission/rights, actual India coverage, national capacity or production readiness is established.',
      'Dense fixture is exactly 128 coincident authored boundary references. Display-only metadata derivative declares six empty schema layers, preserving the original extent and every tile byte. This is not representative urban complexity.',
      'Local viewport execution ceilings bound the automation, not the adopted physical-device workload. Raw frames/p95, queue/cancellation and optional JS heap are observations. Physical mid-tier Android/iPhone p95 <=33 ms, GPU/process-memory and actual mobile/network profiles remain missing.',
      'Existing product/native/identity/ingestion/CI evidence is reused only for unchanged inputs and behavior. This work adds a separate consumer/test harness; no application service, product map, locks or source archive changes. First failed setup/browser runs and selective passes are retained separately.'
    ]
    scope='Verified independent public-client maps slice: separate-origin direct public asset chain, styles/filters, UI z0–22/native overzoom/controls/resize, empty views, exact 128 dense references, bounded viewport observations and graphics/resource recovery. Full work-package/scenario acceptance remains pending.'
    proof=dict(schema_version=1,id='P06-W06',status='passed',scope=scope,command=[sys.executable,*sys.argv],started_at_utc=reports['root']['started_at_utc'],finished_at_utc=now,inputs_sha256=inputs,artifacts=[dict(path=n,sha256=h) for n,h in sorted(artifacts.items())],limitations=limitations)
    if errors:=evidence_errors(ROOT,proof,inputs):raise ValueError(str(errors))
    target.parent.mkdir(parents=True,exist_ok=True);target.write_text(json.dumps(proof,indent=2)+'\n')
    maps_slice=dict(status='verified',scope=scope,evidence_path=str(target.relative_to(ROOT)),verified_at_utc=now)
    work['P06-W06'].update(status='in_progress',maps_implementation=maps_slice,execution_note='Public independent-client slice verified. Full private-overlay, source/release/device acceptance remains pending; no full W06/OG27 scenario pass.')
    next(u for u in tracker['implementation_units'] if u['id']=='OG27')['status']='in_progress'
    state['work_packages']['P06-W06']=dict(id='P06-W06',status='in_progress',maps_implementation=maps_slice,input_sha256=inputs,evidence_path=str(target.relative_to(ROOT)),evidence=[str(target.relative_to(ROOT)),*[str(p.relative_to(ROOT)) for p in paths.values()]])
    next_action='P07-W01 / OG11 postal code/directory/geometry states and country-qualified APIs, using verified P04-W02 domain evidence. Keep actual-source admission/rights/coverage and full W06 private/device/release acceptance open. Login/sessions and W05 stay deferred under maps-first; preserve uploads, previews, inactive releases and failed evidence.'
    for obj in [state,checkpoint]:obj.update(updated_at_utc=now,independent_public_client_evidence={n:str(p.relative_to(ROOT)) for n,p in paths.items()},independent_public_client_maps_slice=str(target.relative_to(ROOT)))
    state.update(active_unit_id='OG11',current_work_package_id='P07-W01',independent_public_client_browser_cells_passed=80);checkpoint.update(current_task_id='P07-W01',next_safe_action=next_action)
    for p,obj in [(sp,state),(tp,tracker),(cp,checkpoint)]:p.write_text(json.dumps(obj,indent=2)+'\n')
    receipt=dict(status='passed',accepted_scope='P06-W06 public independent-client maps slice only',reports={n:str(p.relative_to(ROOT)) for n,p in paths.items()},scenario_statuses_preserved=state['scenarios']==old['scenarios'],whole_unit_accepted=False,full_work_package_accepted=False,historical_runs=historical,next_safe_action=next_action)
    (audit/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(dict(status='passed',proof=str(target.relative_to(ROOT)),receipt=str((audit/'receipt.json').relative_to(ROOT))),indent=2))
if __name__=='__main__':main()
