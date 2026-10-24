#!/usr/bin/env python3
"""Accept scoped W02 native evidence; preserve prior proof versions and gates."""
from pathlib import Path
import argparse
import datetime as dt
import hashlib
import json
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from phase0_contracts import evidence_errors

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(path):
    r=json.loads(path.read_text())
    if r.get('errors'):raise ValueError('failed report '+str(path))
    for n,h in r['inputs_sha256'].items():
        if sha(ROOT/n)!=h:raise ValueError('stale report input '+n)
    for n,h in r['artifacts_sha256'].items():
        if sha(path.parent/n)!=h:raise ValueError('changed artifact '+n)
    return r

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for n in ['native','ci','database','baseline']:ap.add_argument('--'+n,type=Path,required=True)
    a=ap.parse_args();paths={n:getattr(a,n).resolve() for n in ['native','ci','database']};reports={n:read(p) for n,p in paths.items()}
    for p in paths.values():p.relative_to(ROOT/'evidence')
    native=reports['native'];ci=reports['ci'];db=reports['database']
    expected=['ReadOnlyPublicFunctionAndPrivateDenial','PreparedPlanReadsNewCommittedRevision','DynamicArgumentAndFeatureLimits','ExplicitMartinCatalogueAndIndependentPMTilesXYZReader',
        'TrustedTLSVersionedTileJSONSchemaAndConditional','ExactPMTilesRangesAndNegativeConditionalContract','EveryXYZTileDecodedEmptyPolicyAndSingleGzipVariants','PublicOnlyRoutesCORSAndPrivateCanaryDenial','ActualMartinSQLFunctionRevisionAndNoStore','OutageAndCorruptCandidatePreserveVerifiedSnapshot']
    if native.get('status')!='passed' or native['cases_passed']!=expected or not native.get('untrusted_ca_rejected'):raise ValueError('incomplete hosting inventory')
    if ci.get('passed') is not True or any(c['exit_code'] for c in ci['commands']):raise ValueError('CI failed')
    if db.get('outcome')!='passed_database_foundation' or len(db.get('integration_cases_passed',[]))!=6 or not db.get('original_sources_preserved'):raise ValueError('database regression incomplete')
    for c in native['commands']:
        if (c['expected_exit']=='zero')!=(c['exit_code']==0):raise ValueError('native command expectation')
    baseline=a.baseline.resolve();baseline.relative_to(ROOT/'evidence/P06/hosting-baseline');hashes=json.loads((baseline/'hashes.json').read_text());oldstate=json.loads((baseline/'execution/STATE.json').read_text())
    for n in ['Self-Hosted Maps Server Prompt.md','maps-deep-research-report.md']:
        if sha(ROOT/n)!=hashes[n]:raise ValueError('original changed')
    statepath=ROOT/'execution/STATE.json';trackerpath=ROOT/'docs/implementation-plan/PLAN-TRACKER.json';cppath=ROOT/'execution/CHECKPOINT.json'
    state=json.loads(statepath.read_text());tracker=json.loads(trackerpath.read_text());cp=json.loads(cppath.read_text());work={w['id']:w for w in tracker['work_packages']}
    if state['scenarios']!=oldstate['scenarios']:raise ValueError('unexpected scenario changes before recording')
    if any(work[n]['status']!='locally_verified' for n in work['P06-W02']['dependencies']):raise ValueError('unverified predecessor')
    if work['P06-W02']['status']!='planned':raise ValueError('review existing W02 proof before replacing')
    stamp=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');now=dt.datetime.now(dt.timezone.utc).isoformat();audit=ROOT/'evidence/P06/hosting-acceptance'/stamp;audit.mkdir(parents=True)
    for p in [statepath,trackerpath,cppath]:(audit/p.name).write_bytes(p.read_bytes())
    artifacts={};inputs={}
    for n,r in reports.items():
        inputs.update(r['inputs_sha256']);artifacts[str(paths[n].relative_to(ROOT))]=sha(paths[n])
        for name,h in r['artifacts_sha256'].items():artifacts[str((paths[n].parent/name).relative_to(ROOT))]=h
    reuse=('P06-W02 adds a separate bounded Go public-map process, explicit Martin/HTTPS deployment examples and additive migration 0008 with a synthetic public STABLE invoker function. Existing application services, identity/session/private-resource code, browser assets, source pipelines and prior SQL migrations are byte-unchanged. Two existing database-test files change only catalogue counts and the unique cancellation-probe migration ID. Current six-case native database regression proves eight-migration repeat/concurrency/failure/grant behavior; current CI and ten public-hosting inventories cover the changed boundaries. Prior identity/browser/source/engine evidence is reused only for unchanged inputs and its earlier stated scope; no fresh rendered, physical-device, actual-source, whole-scenario or production result is inferred.')
    allowed={'internal/platform/database/database_test.go','internal/platform/database/native_integration_test.go'}
    # Verify the precise pre-existing test changes against the captured original
    # hashes, rather than allowing arbitrary edits under an approved filename.
    for name in allowed:
        text=(ROOT/name).read_text()
        if name.endswith('/database_test.go'):
            text=text.replace('len(migrations) != 8','len(migrations) != 7')
        else:
            text=(text.replace('result.Versions != 8','result.Versions != 7').replace('applied != 8','applied != 7').replace('!= "8"','!= "7"')
                .replace('migration{9, "0009_cancel.sql"','migration{7, "0007_cancel.sql"')
                .replace('migration{9, "0009_injected_failure.sql"','migration{8, "0008_injected_failure.sql"')
                .replace('intentional migration 0009 failed','intentional migration 0008 failed')
                .replace("VALUES(9,'0009_unknown.sql'","VALUES(8,'0008_unknown.sql'").replace('WHERE version=9','WHERE version=8'))
        if hashlib.sha256(text.encode()).hexdigest()!=hashes[name]:raise ValueError('database regression changed beyond catalogue/probe version IDs')
    refreshed=[]
    for group in ['work_packages','scenarios']:
        for identifier,row in state[group].items():
            if row.get('status') not in ['passed','locally_verified'] or not row.get('evidence_path'):continue
            p=ROOT/row['evidence_path'];old=json.loads(p.read_text());drift={n:dict(before=h,after=sha(ROOT/n)) for n,h in old['inputs_sha256'].items() if sha(ROOT/n)!=h}
            if not drift:continue
            if set(drift)-allowed or any(hashes[n]!=v['before'] for n,v in drift.items()):raise ValueError('unexpected prior drift '+identifier)
            for n in allowed:
                if n not in drift:continue
                # Compare the actual small diff retained in the acceptance receipt.
                if n not in hashes:raise ValueError('unrecorded baseline')
            for item in old['artifacts']:
                if sha(ROOT/item['path'])!=item['sha256']:raise ValueError('prior artifact changed')
            receipt=audit/(identifier+'-refresh.json');receipt.write_text(json.dumps(dict(id=identifier,previous_sha256=sha(p),changed_inputs=drift,current_reports={n:str(p.relative_to(ROOT)) for n,p in paths.items()},reuse_scope=reuse),indent=2)+'\n');rel=str(receipt.relative_to(ROOT))
            updated={**old,'finished_at_utc':now,'command':[sys.executable,*sys.argv], 'inputs_sha256':{**old['inputs_sha256'],**{n:v['after'] for n,v in drift.items()},rel:sha(receipt)},
                'artifacts':[*old['artifacts'],dict(path=rel,sha256=sha(receipt)),*[dict(path=str(p.relative_to(ROOT)),sha256=sha(p)) for p in paths.values()]],'limitations':[*old['limitations'],reuse]}
            if errors:=evidence_errors(ROOT,updated,updated['inputs_sha256']):raise ValueError(str(errors))
            refreshed.append((group,identifier,row,p,updated))
    historical=[]
    for p in sorted((ROOT/'evidence/P06/hosting-runs').glob('*/report.json')):
        if p==paths['native']:continue
        historical.append(str(p.relative_to(ROOT)));artifacts[str(p.relative_to(ROOT))]=sha(p)
        for n,h in json.loads(p.read_text()).get('artifacts_sha256',{}).items():artifacts[str((p.parent/n).relative_to(ROOT))]=h
    for folder in ['evidence/P03/database-runs','evidence/P03/ci-runs']:
        for p in sorted((ROOT/folder).glob('*/report.json')):
            if p.parent.name<baseline.name or p in paths.values():continue
            r=json.loads(p.read_text())
            historical.append(str(p.relative_to(ROOT)));artifacts[str(p.relative_to(ROOT))]=sha(p)
            for n,h in r.get('artifacts_sha256',{}).items():artifacts[str((p.parent/n).relative_to(ROOT))]=h
    for p in (ROOT/'evidence/P06/hosting-development').rglob('*'):
        if p.is_file():artifacts[str(p.relative_to(ROOT))]=sha(p)
    for p in baseline.rglob('*'):
        if p.is_file():artifacts[str(p.relative_to(ROOT))]=sha(p)
    for p in [Path(__file__),ROOT/'docs/development/PUBLIC-MAP-HOSTING.md',ROOT/'Self-Hosted Maps Server Prompt.md',ROOT/'maps-deep-research-report.md']:inputs[str(p.relative_to(ROOT))]=sha(p)
    limitations=[reuse,
        'Tiny self-authored synthetic fixture only. The source-engineering PMTiles writer has a single bounded root directory; every PMTiles and MBTiles tile is independently read by pinned Martin and compared with original tile hashes.',
        'Only native z0–14 tiles are served; valid missing native tile is 200 empty. No UI zoom or rendered empty/seam/labels/overzoom/second-origin browser claim. Styles/fonts/glyphs/sprites and map UI follow in W03/W04; private overlays remain deferred.',
        'All source/actual-India/rights/admission, physical-device, national resources, production DNS/TLS/operator and full scenario gates remain open. Trusted local CA, HTTP Origin/preflight and native requests are not independent-browser acceptance.',
        'The server snapshots a bounded verified public release in memory before listening; no HTTP write, activation, catalogue or arbitrary proxy route exists. Dynamic synthetic fixture tiles are an explicit optional STABLE read-only function with no-store caching. No real source publication occurs.',
        'First temporary-directory symlink fixture failure, zero suffix-range defect, Caddy capability startup failure, tmpfs certificate-export failure, database future-version probe collision and reversed-range total-header defect are retained separately. Invalid ranges now reject explicitly; Caddy retains only the pinned binary-required NET_BIND_SERVICE capability. The public certificate is read through exec from tmpfs; no key is exported. The database fault probes now use unique next-version IDs. Original failures were not retried automatically.',
        'No existing application stack, active-release pointer, upload or preview is replaced. Current fixture containers/networks/volume are ownership-labelled and removed; secrets remain outside evidence. No new human action or whole-unit lessons file is due.']
    proof=dict(schema_version=1,id='P06-W02',status='passed',scope='Local engineering acceptance of bounded synthetic public Martin/Go HTTPS hosting, explicit read-only sources, versioned TileJSON, exact PMTiles ranges, tile encoding/CORS/cache and corruption/outage isolation.',
        command=[sys.executable,*sys.argv],started_at_utc=native['started_at_utc'],finished_at_utc=now,inputs_sha256=inputs,artifacts=[dict(path=n,sha256=h) for n,h in sorted(artifacts.items())],limitations=limitations)
    if errors:=evidence_errors(ROOT,proof,inputs):raise ValueError(str(errors))
    def writeproof(p,new):
        p.parent.mkdir(parents=True,exist_ok=True)
        if p.exists():history=p.parent/'history';history.mkdir(exist_ok=True);(history/(stamp+'-'+sha(p)[:12]+'.json')).write_bytes(p.read_bytes())
        p.write_text(json.dumps(new,indent=2)+'\n')
    for group,identifier,row,p,new in refreshed:
        writeproof(p,new)
        if group=='work_packages':row.update(input_sha256=new['inputs_sha256'],last_validated_at_utc=now)
    target=ROOT/work['P06-W02']['evidence_target'];writeproof(target,proof);work['P06-W02'].update(status='locally_verified',execution_note=proof['scope'])
    state['work_packages']['P06-W02']=dict(id='P06-W02',status='locally_verified',input_sha256=inputs,evidence=[str(target.relative_to(ROOT)),*[str(p.relative_to(ROOT)) for p in paths.values()]],evidence_path=str(target.relative_to(ROOT)),implementation_completed_at_utc=now)
    next_action='P06-W03 / OG08 local streets/dark styles, fonts/glyphs/sprites and attribution using verified W01/W02 tiny public release; then P06-W04 / OG09 map shell. Continue maps first; login/session/private-overlay integration remains deferred. Preserve source/operator gates and active resources; no national build or paid provisioning.'
    for obj in [state,cp]:obj.update(updated_at_utc=now,public_hosting_evidence=str(paths['native'].relative_to(ROOT)),public_hosting_acceptance=str(target.relative_to(ROOT)),foundation_current_ci_evidence=str(paths['ci'].relative_to(ROOT)),foundation_database_evidence=str(paths['database'].relative_to(ROOT)))
    state.update(active_unit_id='OG08',current_work_package_id='P06-W03',public_hosting_native_cases_passed=10);cp.update(current_task_id='P06-W03',next_safe_action=next_action)
    index=next(i for i,c in enumerate(ci['commands']) if '-json' in c['argv']);events=[json.loads(line) for line in (paths['ci'].parent/(str(index)+'.stdout')).read_text().splitlines() if line.startswith('{')]
    methods=sum(e.get('Action')=='pass' and bool(e.get('Test')) and '/' not in e['Test'] for e in events);state['application_service_tests_executed']=methods
    for p,obj in [(statepath,state),(trackerpath,tracker),(cppath,cp)]:p.write_text(json.dumps(obj,indent=2)+'\n')
    receipt=dict(status='passed',accepted='P06-W02',cases=expected,current_reports={n:str(p.relative_to(ROOT)) for n,p in paths.items()},refreshed_prior_proofs=[i for _,i,_,_,_ in refreshed],previous_evidence_reuse=reuse,historical_runs=historical,scenario_statuses_preserved=True,active_release_preserved=cp['active_release'],ordinary_go_methods=methods,next_safe_action=next_action)
    (audit/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(dict(status='passed',proof=str(target.relative_to(ROOT)),receipt=str((audit/'receipt.json').relative_to(ROOT)),go_methods=methods,next='P06-W03'),indent=2))
if __name__=='__main__':main()
