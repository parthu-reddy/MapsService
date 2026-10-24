#!/usr/bin/env python3
"""Record scoped P06-W03 acceptance only after current full browser/native/CI proof."""
from pathlib import Path
import argparse,datetime as dt,hashlib,json,sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from phase0_contracts import evidence_errors
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):
    d=json.loads(p.read_text())
    if d.get('errors'):raise ValueError('failed report '+str(p))
    for n,h in d['inputs_sha256'].items():
        if sha(ROOT/n)!=h:raise ValueError('stale input '+n)
    for n,h in d['artifacts_sha256'].items():
        if sha(p.parent/n)!=h:raise ValueError('changed artifact '+n)
    return d
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for n in ['root','subpath','ci','baseline','visual']:ap.add_argument('--'+n,type=Path,required=True)
    a=ap.parse_args();paths={n:getattr(a,n).resolve() for n in ['root','subpath','ci','visual']};reports={n:read(p) for n,p in paths.items() if n!='visual'}
    for n,base in [('root','/'),('subpath','/maps-service/')]:
        r=reports[n]
        if r['status']!='passed' or r['selection']['kind']!='fresh_current_inventory' or r['selection']['base']!=base or r['stats']['expected']!=20 or any(r['stats'].get(k) for k in ['unexpected','skipped','flaky']):raise ValueError('incomplete full '+n+' inventory')
        expected={'ReproducibleHashLockedLocalAssetBundle','EveryAssetHTTPSMIMEHashConditionalAndPublicCORS','LockedStyleSchemaAndLocalDependencyAgreement','RenderedStyleScriptsSpriteAndAssetRecovery'}
        if set(r['cases_passed'])!=expected:raise ValueError('incomplete native inventory')
        events=[json.loads(line) for line in (paths[n].parent/'unit-race.stdout').read_text().splitlines() if line.startswith('{')]
        methods={e['Test'] for e in events if e.get('Action')=='pass' and e.get('Test') and '/'not in e['Test']}
        if methods!={'TestAssetSnapshotBindingsAndCorruption','TestAssetHTTPConditionalCORSAndDeniedPaths','TestAssetManifestAndURLGuards','TestAssetDeclaredVendorSourceRejected'}:raise ValueError('native unit inventory')
        if r['package_versions']!={'@playwright/test':'1.64.1','maplibre-gl':'6.15.0'}:raise ValueError('dependency pin mismatch')
    ci=reports['ci']
    if ci.get('passed')is not True or any(c['exit_code'] for c in ci['commands']):raise ValueError('CI failed')
    visual=json.loads(paths['visual'].read_text())
    if visual.get('status')!='passed_fixture_visual_review':raise ValueError('visual review missing')
    for n,h in visual['artifacts_sha256'].items():
        if sha(ROOT/n)!=h:raise ValueError('visual image changed')
    baseline=a.baseline.resolve();hashes=json.loads((baseline/'hashes.json').read_text());old=json.loads((baseline/'execution/STATE.json').read_text())
    for n in ['Self-Hosted Maps Server Prompt.md','maps-deep-research-report.md']:
        if sha(ROOT/n)!=hashes[n]:raise ValueError('original changed')
    statepath=ROOT/'execution/STATE.json';trackerpath=ROOT/'docs/implementation-plan/PLAN-TRACKER.json';cppath=ROOT/'execution/CHECKPOINT.json'
    state=json.loads(statepath.read_text());tracker=json.loads(trackerpath.read_text());cp=json.loads(cppath.read_text());work={w['id']:w for w in tracker['work_packages']}
    if state['scenarios']!=old['scenarios'] or cp['active_release']!=json.loads((baseline/'execution/CHECKPOINT.json').read_text())['active_release']:raise ValueError('scenario/active release drift')
    if work['P06-W03']['status']!='planned' or any(work[n]['status']!='locally_verified' for n in work['P06-W03']['dependencies']):raise ValueError('unexpected work state/dependencies')
    stamp=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');now=dt.datetime.now(dt.timezone.utc).isoformat();audit=ROOT/'evidence/P06/assets-acceptance'/stamp;audit.mkdir(parents=True)
    for p in [statepath,trackerpath,cppath]:(audit/p.name).write_bytes(p.read_bytes())
    inputs={};artifacts={}
    for n,r in reports.items():
        inputs.update(r['inputs_sha256']);artifacts[str(paths[n].relative_to(ROOT))]=sha(paths[n])
        for name,h in r['artifacts_sha256'].items():artifacts[str((paths[n].parent/name).relative_to(ROOT))]=h
    artifacts[str(paths['visual'].relative_to(ROOT))]=sha(paths['visual']);artifacts.update(visual['artifacts_sha256'])
    historical=[]
    for p in sorted((ROOT/'evidence/P06/assets-runs').glob('*/report.json')):
        if p in paths.values():continue
        historical.append(str(p.relative_to(ROOT)));artifacts[str(p.relative_to(ROOT))]=sha(p)
        for n,h in json.loads(p.read_text()).get('artifacts_sha256',{}).items():artifacts[str((p.parent/n).relative_to(ROOT))]=h
    for p in baseline.rglob('*'):
        if p.is_file():artifacts[str(p.relative_to(ROOT))]=sha(p)
    for p in [Path(__file__),ROOT/'docs/development/MAP-ASSETS.md',ROOT/'Self-Hosted Maps Server Prompt.md',ROOT/'maps-deep-research-report.md']:inputs[str(p.relative_to(ROOT))]=sha(p)
    glyph_source=ROOT/'evidence/P02/cartographic-preview/20261019T122436.003801Z';generation=json.loads((glyph_source/'report.json').read_text())
    for start in [0,2304,3072]:
        p=glyph_source/('glyph-'+str(start)+'.bin')
        if sha(p)!=generation['artifacts_sha256'][p.name]:raise ValueError('native glyph provenance changed')
        for n in ['root','subpath']:
            if sha(paths[n].parent/'bundle/glyphs'/f'{start}-{start+255}.pbf')!=sha(p):raise ValueError('served glyph provenance differs')
        inputs[str(p.relative_to(ROOT))]=sha(p)
    inputs[str((glyph_source/'report.json').relative_to(ROOT))]=sha(glyph_source/'report.json')
    limitations=[
        'Local engineering acceptance of two local styles, three pinned unmodified Noto fonts and OFL/provenance, three retained native glyph ranges, original 1x/2x POI sprites and truthful synthetic attribution/capabilities. Only reviewed Hindi/Kannada/Latin fixtures; no all-India/all-script/language-wide shaping or source rights/admission claim.',
        'Forty fresh rendered cells across five pinned browser projects at root and subpath, with actual separate-origin HTTPS MVT/font/glyph/sprite requests and rendered Streets/Dark/Retry controls. Android/iOS are emulated; physical-device acceptance remains open. The localhost TLS exception is a fixture limitation and does not replace W02 trusted TLS or operator deployment approval.',
        'Four native Go methods and the full HTTPS hash/MIME/ETag/304/CORS/denied-route inventories pass. Asset identity binds exact manifest plus operator asset and TileJSON URLs; snapshots and source data remain inactive. No HTTP write, activation, arbitrary proxy or private catalogue exists.',
        'All earlier style-validation, sandbox browser launch, missing worker, label collision, ambiguous summary and hidden evidence-panel failures remain in immutable run directories. No automatic retries. Intermediate selective/full incomplete runs are separate from final complete inventories.',
        'Existing application/identity/database/tile-server source and locks are byte-unchanged. Current CI validates the shared source/build boundary. Prior W01/W02, database/source/native/identity and foundation evidence is reused only in its unchanged scope; no new full integrated scenario or OG08 closeout is claimed.',
        'The independent asset validation page is not the W04 product map shell. Private overlays, feature-specific identity integration, admitted DEM/imagery, national resources, production deployment and whole-unit/production acceptance remain open. No new human action or whole-unit lessons file is due. Existing previews, unrelated resources, uploads, active-release state, originals and failed evidence remain preserved.'
    ]
    proof=dict(schema_version=1,id='P06-W03',status='passed',scope='Local engineering acceptance of bounded versioned streets/dark styles, licensed local fonts/glyphs/sprites, attribution/capabilities and rendered asset recovery on synthetic W01/W02 tiles.',command=[sys.executable,*sys.argv],started_at_utc=reports['root']['started_at_utc'],finished_at_utc=now,inputs_sha256=inputs,artifacts=[dict(path=n,sha256=h) for n,h in sorted(artifacts.items())],limitations=limitations)
    if errors:=evidence_errors(ROOT,proof,inputs):raise ValueError(str(errors))
    target=ROOT/work['P06-W03']['evidence_target'];target.parent.mkdir(parents=True,exist_ok=True)
    if target.exists():raise ValueError('review existing proof before replacing')
    target.write_text(json.dumps(proof,indent=2)+'\n');work['P06-W03'].update(status='locally_verified',execution_note=proof['scope'])
    state['work_packages']['P06-W03']=dict(id='P06-W03',status='locally_verified',input_sha256=inputs,evidence=[str(target.relative_to(ROOT)),*[str(p.relative_to(ROOT)) for p in paths.values()]],evidence_path=str(target.relative_to(ROOT)),implementation_completed_at_utc=now)
    index=next(i for i,c in enumerate(ci['commands']) if '-json'in c['argv']);events=[json.loads(line) for line in (paths['ci'].parent/(str(index)+'.stdout')).read_text().splitlines() if line.startswith('{')];methods=sum(e.get('Action')=='pass' and bool(e.get('Test')) and '/'not in e['Test'] for e in events)
    next_action='P06-W04 / OG09 rendered product map shell, filters, inspector and navigation/scale/coordinate/location controls/capabilities. Reuse verified W01/W02 tiles and W03 local asset/worker helpers. Continue maps first; preserve deferred identity/private overlays, source/operator gates, active previews and inactive releases; no national build or paid provisioning.'
    for obj in [state,cp]:obj.update(updated_at_utc=now,map_assets_evidence={n:str(p.relative_to(ROOT)) for n,p in paths.items()},map_assets_acceptance=str(target.relative_to(ROOT)),foundation_current_ci_evidence=str(paths['ci'].relative_to(ROOT)))
    state.update(active_unit_id='OG09',current_work_package_id='P06-W04',map_assets_browser_cells_passed=40,application_service_tests_executed=methods);cp.update(current_task_id='P06-W04',next_safe_action=next_action)
    for p,obj in [(statepath,state),(trackerpath,tracker),(cppath,cp)]:p.write_text(json.dumps(obj,indent=2)+'\n')
    (audit/'receipt.json').write_text(json.dumps(dict(status='passed',accepted='P06-W03',reports={n:str(p.relative_to(ROOT)) for n,p in paths.items()},historical_runs=historical,ordinary_go_methods=methods,scenario_states_preserved=True,active_release_preserved=cp['active_release'],previous_proofs_unchanged=True,next_safe_action=next_action),indent=2)+'\n')
    print(json.dumps(dict(status='passed',proof=str(target.relative_to(ROOT)),receipt=str((audit/'receipt.json').relative_to(ROOT)),go_methods=methods,next='P06-W04'),indent=2))
if __name__=='__main__':main()
