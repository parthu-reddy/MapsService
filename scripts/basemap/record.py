#!/usr/bin/env python3
"""Accept scoped P06-W01 proof without closing full scenarios or its owner."""
from pathlib import Path
import argparse
import datetime as dt
import hashlib
import json
import shutil
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from phase0_contracts import evidence_errors

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(path,current=True):
    path=path.resolve();path.relative_to(ROOT/'evidence');r=json.loads(path.read_text())
    for n,h in r['artifacts_sha256'].items():
        if sha(path.parent/n)!=h:raise ValueError('artifact drift '+n)
    if current:
        for n,h in r['inputs_sha256'].items():
            if sha(ROOT/n)!=h:raise ValueError('current input drift '+n)
    return r

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--native',type=Path,required=True);ap.add_argument('--ci',type=Path,required=True)
    ap.add_argument('--baseline',type=Path,required=True)
    a=ap.parse_args();nativepath=a.native.resolve();cipath=a.ci.resolve()
    native=read(nativepath);ci=read(cipath)
    expected=['GoAcquiredIdentityAndRejectedInputs','BundleLineageAndClosedArtifactPaths','IsolatedBuildsAndNoClobber',
              'SevenLayerIdentityTypesNamesAndZoomOracle','QuantisedPointPolygonHoleAndBufferedSeam',
              'DenseBoundariesPreservedOrWholeCandidateRejected','InvalidPolygonFailsClosed','OriginalsAndExistingResourcesPreserved']
    if native['status']!='passed' or native['errors'] or native['cases_passed']!=expected:raise ValueError('incomplete native inventory')
    if ci.get('passed') is not True or ci['errors'] or any(c['exit_code'] for c in ci['commands']):raise ValueError('CI not passed')
    for c in native['commands']:
        if (c['expected_exit']=='zero') != (c['exit_code']==0):raise ValueError('unexpected native command result')
    if set(native['builds'])!={'build-a','build-b','dense-127','dense-128','dense-129','invalid-polygon'}:raise ValueError('build inventory')
    builds={k:read(ROOT/p) for k,p in native['builds'].items()}
    for name,r in builds.items():
        ok=name in {'build-a','build-b','dense-127','dense-128'}
        if r['status']!=('passed' if ok else 'failed'):raise ValueError('build status '+name)
        if ok and (r['errors'] or not r['candidate']['active'] is False or not r['candidate']['production_admitted'] is False):raise ValueError('candidate scope '+name)
        if not any(c['name']=='cleanup-worker' and c['exit_code']==0 for c in r['commands']):raise ValueError('cleanup not verified '+name)
    if builds['build-a']['semantic_sha256']!=builds['build-b']['semantic_sha256']:raise ValueError('reproducibility differs')
    baseline=a.baseline.resolve();baseline.relative_to(ROOT/'evidence/P06/baseline')
    baseline_state=json.loads((baseline/'execution/STATE.json').read_text());baseline_hashes=json.loads((baseline/'hashes.json').read_text())
    for name in ['Self-Hosted Maps Server Prompt.md','maps-deep-research-report.md','Makefile']:
        if sha(ROOT/name)!=baseline_hashes[name]:raise ValueError('preserved input changed '+name)
    trackerpath=ROOT/'docs/implementation-plan/PLAN-TRACKER.json';statepath=ROOT/'execution/STATE.json';cppath=ROOT/'execution/CHECKPOINT.json'
    tracker=json.loads(trackerpath.read_text());state=json.loads(statepath.read_text());cp=json.loads(cppath.read_text())
    if state['scenarios']!=baseline_state['scenarios']:raise ValueError('scenario states changed')
    work={r['id']:r for r in tracker['work_packages']}
    for dep in work['P06-W01']['dependencies']:
        if work[dep]['status']!='locally_verified':raise ValueError('unverified prerequisite '+dep)
    if work['P06-W01']['status']!='planned':raise ValueError('existing W01 status; review before replacing proof')
    now=dt.datetime.now(dt.timezone.utc).isoformat();stamp=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    audit=ROOT/'evidence/P06/archive-acceptance'/stamp;audit.mkdir(parents=True)
    for p in [trackerpath,statepath,cppath]:shutil.copyfile(p,audit/p.name)
    inputs={};artifacts={}
    for path,r in [(nativepath,native),(cipath,ci)]:
        inputs.update(r['inputs_sha256']);artifacts[str(path.relative_to(ROOT))]=sha(path)
        for n,h in r['artifacts_sha256'].items():artifacts[str((path.parent/n).relative_to(ROOT))]=h
    for p in [Path(__file__),ROOT/'docs/development/BASEMAP-ARCHIVES.md',ROOT/'Self-Hosted Maps Server Prompt.md',ROOT/'maps-deep-research-report.md']:
        inputs[str(p.relative_to(ROOT))]=sha(p)
    history=[]
    for path in sorted((ROOT/'evidence/P06/archive-runs').glob('*/report.json')):
        if path==nativepath:continue
        r=read(path,current=False);history.append(str(path.relative_to(ROOT)))
        artifacts[str(path.relative_to(ROOT))]=sha(path)
        for n,h in r['artifacts_sha256'].items():artifacts[str((path.parent/n).relative_to(ROOT))]=h
    for p in baseline.rglob('*'):
        if p.is_file():artifacts[str(p.relative_to(ROOT))]=sha(p)
    reuse=('The existing Go ingestion validator/exporter, database schemas, services, client, identity, browser assets and prior P02 profile are unchanged. '
           'The new Go source-preparation command reuses the existing bounded validator/exporter; current ordinary ingestion race tests and real CLI invocations pass. '
           'CI checks current first-party compilation/vet/race, locked client build and HTTP/contracts. Native P04 database/OSM and prior browser/identity/foundation evidence '
           'are reused only in their unchanged scopes; no new rendered map, hosted CI, source-admission or whole-product assertion follows.')
    receipt=dict(status='passed',id='P06-W01',native=str(nativepath.relative_to(ROOT)),ci=str(cipath.relative_to(ROOT)),
                 inventory=expected,builds=native['builds'],historical_runs=history,previous_evidence_reuse=reuse,
                 scenario_states_preserved=True,original_sources_preserved=True,active_release_preserved=cp['active_release'],
                 next_safe_action='P06-W02 / OG08 public Martin/archive hosting, followed by P06-W03 local styles/assets; maps first; identity remains deferred.')
    receiptpath=audit/'receipt.json';receiptpath.write_text(json.dumps(receipt,indent=2)+'\n')
    artifacts[str(receiptpath.relative_to(ROOT))]=sha(receiptpath)
    for p in audit.glob('*.json'):
        if p!=receiptpath:artifacts[str(p.relative_to(ROOT))]=sha(p)
    limitations=[reuse,
      'Tiny synthetic source engineering only: 42 OSM elements, seven explicit layer classes, no actual India coverage, source rights/admission, coastline/context/DEM, national capacity or production acceptance.',
      'MVT display geometry is quantised/generalised; canonical source bytes remain exact. String promoteId=feature_ref is required. Full rendering/seam-label placement, styles/fonts/assets, HTTP/TileJSON/CORS/cache, PMTiles ranges, independent client and full P06 scenarios remain open.',
      'Archive output is MBTiles. Cgroup memory/scratch/time are capped; archive/tile size and feature limits are post-build admission checks. Dense 127/128 pass and 129 rejects the complete candidate. Physical-device and production hardware capacity are unclaimed.',
      'The original profile compile failure and SQLite native-library mapping failure are retained. The compile API call was corrected; SQLite requires an executable capped tmpfs. A fixed local hostname removes logger DNS noise. A superseded eight-case pass is preserved; the current fresh inventory adds exact dense-boundary assertions and specific negative reasons.',
      'Two isolated current builds have identical semantic and raw archive hashes in this fixture. The supported determinism contract requires decoded semantic equality; byte equality is an observation, not a promise for all SQLite archives.',
      'All candidates remain active=false and production_admitted=false. No serving pointer, active release, original document, upload or unrelated preview is replaced; no new human input or whole-unit lessons file is due.'
    ]
    proof=dict(schema_version=1,id='P06-W01',status='passed',scope='Local engineering acceptance of bounded synthetic regional tile schema/profile and reproducible inactive archive builds; no full P06 scenario acceptance.',
               command=[sys.executable,'scripts/basemap/record.py',*sys.argv[1:]],started_at_utc=native['started_at_utc'],finished_at_utc=now,
               inputs_sha256=inputs,artifacts=[dict(path=p,sha256=h) for p,h in sorted(artifacts.items())],limitations=limitations)
    errors=evidence_errors(ROOT,proof,inputs)
    if errors:raise ValueError(str(errors))
    target=ROOT/work['P06-W01']['evidence_target'];target.parent.mkdir(parents=True,exist_ok=True)
    if target.exists():raise ValueError('canonical proof already exists')
    target.write_text(json.dumps(proof,indent=2)+'\n')
    work['P06-W01'].update(status='locally_verified',execution_note=proof['scope'])
    for collection,identifier in [('phases','P06'),('implementation_units','OG08')]:
        next(x for x in tracker[collection] if x['id']==identifier)['status']='in_progress'
    state['work_packages']['P06-W01']=dict(id='P06-W01',status='locally_verified',input_sha256=inputs,
        evidence=[str(target.relative_to(ROOT)),str(nativepath.relative_to(ROOT)),str(cipath.relative_to(ROOT))],evidence_path=str(target.relative_to(ROOT)),implementation_completed_at_utc=now)
    next_action='P06-W02 / OG08 public Martin sources/versioned archive hosting/TileJSON/encoding/CORS/cache, then P06-W03 styles/assets and P06-W04 map UI. Use verified P06-W01 tiny inactive archives; preserve existing releases/previews and source gates. Maps-first policy remains active; identity/private-overlay integration stays deferred. No national build or paid provisioning.'
    state.update(active_unit_id='OG08',current_work_package_id='P06-W02',updated_at_utc=now,
                 basemap_archive_evidence=str(nativepath.relative_to(ROOT)),basemap_archive_acceptance=str(target.relative_to(ROOT)),basemap_archive_native_cases_passed=8,
                 foundation_current_ci_evidence=str(cipath.relative_to(ROOT)))
    cp.update(current_task_id='P06-W02',next_safe_action=next_action,updated_at_utc=now,
              basemap_archive_evidence=str(nativepath.relative_to(ROOT)),basemap_archive_acceptance=str(target.relative_to(ROOT)),foundation_current_ci_evidence=str(cipath.relative_to(ROOT)))
    for p,value in [(trackerpath,tracker),(statepath,state),(cppath,cp)]:p.write_text(json.dumps(value,indent=2)+'\n')
    print(json.dumps(dict(status='passed',proof=str(target.relative_to(ROOT)),receipt=str(receiptpath.relative_to(ROOT)),cases=8,next='P06-W02'),indent=2))

if __name__=='__main__':main()
